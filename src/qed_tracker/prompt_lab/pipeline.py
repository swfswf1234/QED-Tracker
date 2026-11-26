"""prompt_lab 管线（QED-043）：领域与课程知识探索编排器。

领域管线（v8 两步，2026-09-03 用户裁决：path@v5 并入 courses@v8，输出即标准答案同构）：
domain（领域校验与探索）→ courses（核心课程 + stage 层级 + prerequisites 先修）。
课程管线（QED-084 五步链）：nominations（模型提名）→ 核验（provider 证真，确定性）→
三问（形状判定，确定性）→ 补提名（不足时一轮）→ tutorials（模型只在核验集内取舍并写中文说明）。
nominations@v4 按教程成组提名（教材 1~3 册 + 可选习题侧；教材册可声明 exercises_included；
补提名轮 1~6 套），tutorials@v5 承接整理步：模型只输出 line_id 引用，书目字段由代码回填；
nominations@v2/v3 与 tutorials@v3/v4 为历史版本。
每步独立模板（templates.py 注册表）+ ExploreAdvisorBase 结构化调用骨架
（严格 JSON + 坏 JSON 一次修复重试 + 预算 + 审计）；领域先验知识经 priors.py 注入；
跨步一致性校验在管线内完成；graph TD 由服务端按 stage 分组 + prerequisites 推导渲染。
模型只生成报告，不写库不改共享表。
"""

from __future__ import annotations

import secrets
import time
from copy import deepcopy
from typing import Any

from qed_tracker.application.tutorial_pool import (
    PoolResult,
    assess_shape,
    build_pool,
    default_providers,
    nudge_from,
    pool_view,
)
from qed_tracker.prompt_lab import templates as templates_mod
from qed_tracker.prompt_lab.priors import get_prior_for_step, legal_names, resolve_prior_key
from qed_tracker.prompt_lab.templates import _DEFAULT_SCOPE, STAGES
from qed_tracker.providers.definition_retrieval import (
    MAX_REFERENCE_CHARS,
    DefinitionRetrievalError,
    RetrievalSnapshot,
)
from qed_tracker.providers.explore_advisor import REF_TEXT_LIMIT, ExploreAdvisorBase, _read_reference


class PipelineError(RuntimeError):
    """管线失败（LLM/校验/跨步一致性）；code 面向 run.error。"""

    def __init__(self, message: str, *, code: str = "LLM_UNAVAILABLE"):
        super().__init__(message)
        self.code = code


class NameConfirmationRequired(PipelineError):
    """领域名称需要人工确认（P12：正式流程进入待确认态，前端弹窗后继续）。"""

    def __init__(self, name_check: dict[str, Any]):
        super().__init__("领域名称需要人工确认", code="CONFIRMATION_REQUIRED")
        self.name_check = name_check


def _cross_check(step_template, value, context):
    """模板 validate + 跨步一致性校验（管线内闭包，失败走一次修复重试）。"""
    result = step_template.validate(value)
    _apply_cross(step_template.step, context, result)
    return result


def _apply_cross(step: str, context: dict[str, Any], value: Any) -> None:
    if step == "courses":
        track_names = context.get("track_names")
        if track_names is None:
            return
        for course in value["courses"]:
            if course["track"] and course["track"] not in track_names:
                raise ValueError(
                    f"{course['course_id']}.track 不在 classic_tracks 内：{course['track']}"
                )


class DomainPipeline(ExploreAdvisorBase):
    """领域知识探索：domain → courses 两步管线（v8：stage/prerequisites 并入 courses 输出）。"""

    contract_version = "prompt-optimize-v3"

    def __init__(self, *, retrieval_client_factory=None, **kwargs: Any) -> None:
        # D1 缓解：合并后 courses 单次输出变长（12~16 门课完整 JSON），领域管线强制 max_tokens ≥16384。
        # （API/CLI 经 _advisor_kwargs 显式传 settings.llm_max_tokens=4096 会覆盖 setdefault，
        #   故用 max 下限而非 setdefault；8192 对 deepseek 长 JSON 仍会截断，故提到 16384。）
        kwargs["max_tokens"] = max(int(kwargs.get("max_tokens", 16384)), 16384)
        super().__init__(**kwargs)
        self._retrieval_client_factory = retrieval_client_factory
        self._retrieval_snapshot: dict[str, Any] | None = None
        self.last_retrieval: dict[str, Any] = {"status": "disabled", "sources": [], "reasons": []}
        self.step_calls: list[dict[str, Any]] = []
        """每步一次调用明细（step/template_id/duration_ms，含修复重试耗时）。"""

    def metadata(self) -> dict[str, Any]:
        value = super().metadata()
        value["retrieval"] = self.last_retrieval
        return value

    def export_retrieval_snapshot(self) -> dict[str, Any] | None:
        """导出可写入 domains.json 的最小快照；courses 任务只消费该快照。"""
        return deepcopy(self._retrieval_snapshot)

    def _store_retrieval_snapshot(
        self, reference: dict[str, Any], receipt: dict[str, Any],
    ) -> dict[str, Any]:
        self.last_retrieval = deepcopy(receipt)
        self._retrieval_snapshot = {"receipt": deepcopy(receipt), "reference": deepcopy(reference)}
        return reference

    def _attach_retrieval_snapshot(
        self, reference: dict[str, Any], snapshot: RetrievalSnapshot,
    ) -> dict[str, Any]:
        original_limit = REF_TEXT_LIMIT - MAX_REFERENCE_CHARS - 2
        if len(reference["text"]) > original_limit:
            reference = dict(reference)
            reference["text"] = reference["text"][:original_limit]
            reference["truncated"] = True
        retrieval = snapshot.metadata()
        separator = "\n\n" if reference["text"] else ""
        available = REF_TEXT_LIMIT - len(reference["text"]) - len(separator)
        block = snapshot.reference_text[:available]
        reference = dict(reference)
        reference["text"] += separator + block
        retrieval["injected_chars"] = len(block)
        retrieval["truncated"] = retrieval["truncated"] or len(block) < len(snapshot.reference_text)
        return self._store_retrieval_snapshot(reference, retrieval)

    def _reference_with_retrieval(self, domain_name: str, reference: dict[str, Any]) -> dict[str, Any]:
        if self._retrieval_client_factory is None:
            receipt = {
                "status": "disabled", "term": domain_name, "domain": resolve_prior_key(domain_name),
                "language": "zh", "limit": 1, "elapsed_ms": 0, "cache_hit": False,
                "sources": [], "reasons": [], "injected_source_ids": [], "injected_chars": 0,
                "truncated": False,
            }
            return self._store_retrieval_snapshot(reference, receipt)
        retrieval_domain = resolve_prior_key(domain_name)
        client = None
        try:
            client = self._retrieval_client_factory()
            snapshot = client.retrieve(domain_name, domain=retrieval_domain, language="zh", limit=1)
        except DefinitionRetrievalError as exc:
            snapshot = RetrievalSnapshot.failure(domain_name, retrieval_domain, exc.reason)
        except Exception:
            snapshot = RetrievalSnapshot.failure(domain_name, retrieval_domain, "retrieval_failed")
        finally:
            if client is not None:
                client.close()
        return self._attach_retrieval_snapshot(reference, snapshot)

    @staticmethod
    def _valid_retrieval_snapshot(stored: Any) -> bool:
        if not isinstance(stored, dict) or not isinstance(stored.get("receipt"), dict):
            return False
        if not isinstance(stored.get("reference"), dict):
            return False
        receipt = stored["receipt"]
        reference = stored["reference"]
        return (
            receipt.get("status") in {"disabled", "ok", "partial", "no_evidence", "unavailable"}
            and all(isinstance(receipt.get(key), str) for key in ("term", "domain", "language"))
            and all(
                isinstance(receipt.get(key), int) and not isinstance(receipt.get(key), bool)
                and receipt[key] >= 0
                for key in ("limit", "elapsed_ms", "injected_chars")
            )
            and isinstance(receipt.get("cache_hit"), bool)
            and isinstance(receipt.get("truncated"), bool)
            and all(
                isinstance(receipt.get(key), list)
                and all(isinstance(item, str) for item in receipt[key])
                for key in ("reasons", "injected_source_ids")
            )
            and isinstance(receipt.get("sources"), list)
            and all(isinstance(item, dict) for item in receipt["sources"])
            and reference.get("mode") in {"direct", "text", "doc"}
            and isinstance(reference.get("text"), str)
            and len(reference["text"]) <= REF_TEXT_LIMIT
            and isinstance(reference.get("truncated"), bool)
        )

    def _reference_with_stored_retrieval(
        self, domain_name: str, reference: dict[str, Any], stored: Any,
    ) -> dict[str, Any]:
        """courses 单步只复用持久化快照；缺失或损坏时降级，绝不调用检索工厂。"""
        if stored is None and self._retrieval_client_factory is None:
            receipt = {
                "status": "disabled", "term": domain_name, "domain": resolve_prior_key(domain_name),
                "language": "zh", "limit": 1, "elapsed_ms": 0, "cache_hit": False,
                "sources": [], "reasons": [], "injected_source_ids": [], "injected_chars": 0,
                "truncated": False,
            }
            return self._store_retrieval_snapshot(reference, receipt)
        if stored is not None and self._valid_retrieval_snapshot(stored):
            return self._store_retrieval_snapshot(stored["reference"], stored["receipt"])
        reason = "snapshot_missing" if stored is None else "invalid_snapshot"
        snapshot = RetrievalSnapshot.failure(domain_name, resolve_prior_key(domain_name), reason)
        return self._attach_retrieval_snapshot(reference, snapshot)

    def explore(
        self,
        domain_name: str,
        *,
        scope_hint: str = _DEFAULT_SCOPE,
        mode: str = "direct",
        ref_text: str = "",
        ref_doc_path: str = "",
        confirm_name_override: str = "",
    ) -> dict[str, Any]:
        """confirm_name_override 非空 = 人工已确认领域名（P12 弹窗流），跳过确认检查并以该名贯穿后续。"""
        domain_template = templates_mod.get_template("domain-explore", "domain")
        courses_template = templates_mod.get_template("domain-explore", "courses")

        reference = _read_reference(mode, ref_text, ref_doc_path)
        reference = self._reference_with_retrieval(domain_name, reference)

        # step1 领域探索与校验（名称需确认且未带人工确认时提前结束）
        domain = self._run(
            domain_template,
            {"domain_name": domain_name, "scope_hint": scope_hint,
             "user_input": reference,
             "prior_knowledge": get_prior_for_step(domain_name, "domain")},
            {},
        )
        final_name = (confirm_name_override or "").strip() or str(domain_name)
        name_check = domain["name_check"]
        suggested = (name_check.get("suggested_name") or "").strip()
        # suggested 落在本领域正式名/合法别名内不算改名（如 计算机科学与技术 → 计算机科学）
        if not confirm_name_override and (
            not name_check.get("valid", False)
            or (suggested and suggested != domain_name and suggested not in legal_names(domain_name))
        ):
            raise NameConfirmationRequired(name_check)

        # step2 核心课程 + stage 层级 + prerequisites 先修（scope_hint 权威边界贯穿；
        # 单次生成天然 course_id 一致，跨步仅校验 track 归属）
        tracks = domain["classic_tracks"]
        courses = self._run(
            courses_template,
            {"domain": {
                "name": final_name,
                "description": domain["description"],
                "level": domain["level"],
                "classic_tracks": tracks,
                "entry_requirements": domain["entry_requirements"],
            },
             "scope_hint": scope_hint,
             "user_input": reference,
             "prior_knowledge": get_prior_for_step(final_name, "courses")},
            {"track_names": {t["name"] for t in tracks}},
        )
        edges = [
            {"from": pre, "to": course["course_id"]}
            for course in courses["courses"]
            for pre in course["prerequisites"]
        ]

        return {
            "domain": {
                "final_name": final_name,
                "description": domain["description"],
                "level": domain["level"],
                "stages": list(STAGES),
                "classic_tracks": tracks,
                "entry_requirements": domain["entry_requirements"],
                "prior_knowledge": domain.get("prior_knowledge", ""),
            },
            "courses": courses["courses"],
            "path": {
                "notes": courses.get("notes", ""),
                "edges": edges,
                "graph_td": templates_mod.render_graph_td(courses["courses"], edges),
            },
        }

    def explore_domain_only(
        self,
        domain_name: str,
        *,
        scope_hint: str = _DEFAULT_SCOPE,
        mode: str = "direct",
        ref_text: str = "",
        ref_doc_path: str = "",
        confirm_name_override: str = "",
    ) -> dict[str, Any]:
        """只跑 domain@v9，不跑 courses@v9。用于 dry-run 评估和探索第一轮。"""
        domain_template = templates_mod.get_template("domain-explore", "domain")
        reference = _read_reference(mode, ref_text, ref_doc_path)
        reference = self._reference_with_retrieval(domain_name, reference)

        # step1 领域探索与校验
        domain = self._run(
            domain_template,
            {"domain_name": domain_name, "scope_hint": scope_hint,
             "user_input": reference,
             "prior_knowledge": get_prior_for_step(domain_name, "domain")},
            {},
        )
        final_name = (confirm_name_override or "").strip() or str(domain_name)
        name_check = domain["name_check"]
        suggested = (name_check.get("suggested_name") or "").strip()
        # suggested 落在本领域正式名/合法别名内不算改名（如 计算机科学与技术 → 计算机科学）
        if not confirm_name_override and (
            not name_check.get("valid", False)
            or (suggested and suggested != domain_name and suggested not in legal_names(domain_name))
        ):
            raise NameConfirmationRequired(name_check)

        return {
            "domain": {
                "final_name": final_name,
                "description": domain["description"],
                "level": domain["level"],
                "stages": list(STAGES),
                "classic_tracks": domain["classic_tracks"],
                "entry_requirements": domain["entry_requirements"],
                "prior_knowledge": domain.get("prior_knowledge", ""),
            },
            "courses": None,  # 标记未跑 courses@v8
        }

    def explore_courses_only(
        self,
        domain_name: str,
        domain_info: dict[str, Any],
        *,
        mode: str = "direct",
        ref_text: str = "",
        ref_doc_path: str = "",
        retrieval_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """只跑 courses@v9；只消费 domain 阶段快照，不再次调用检索客户端。"""
        courses_template = templates_mod.get_template("domain-explore", "courses")
        # 有快照时其 reference 已包含 domain 阶段的用户参考与证据，不再读取 ref_*。
        fallback = _read_reference(mode, ref_text, ref_doc_path) if retrieval_snapshot is None else {
            "mode": "direct", "text": "", "truncated": False,
        }
        reference = self._reference_with_stored_retrieval(domain_name, fallback, retrieval_snapshot)

        tracks = domain_info.get("classic_tracks", [])
        courses = self._run(
            courses_template,
            {"domain": {
                "name": domain_name,
                "description": domain_info.get("description", ""),
                "level": domain_info.get("level", ""),
                "classic_tracks": tracks,
                "entry_requirements": domain_info.get("entry_requirements", ""),
            },
             # 范围边界取领域 scope（缺省回退学科中立默认边界）；level 只作层级，
             # 曾顶替 scope_hint 导致模型只按「本科」出课、硕士与前沿档被整段砍掉。
             "scope_hint": domain_info.get("scope") or _DEFAULT_SCOPE,
             "user_input": reference,
             "prior_knowledge": get_prior_for_step(domain_name, "courses")},
            {"track_names": {t["name"] for t in tracks}},
        )
        edges = [
            {"from": pre, "to": course["course_id"]}
            for course in courses["courses"]
            for pre in course["prerequisites"]
        ]

        return {
            "courses": courses["courses"],
            "path": {
                "notes": courses.get("notes", ""),
                "edges": edges,
                "graph_td": templates_mod.render_graph_td(courses["courses"], edges),
            },
        }

    def _run(self, template, payload, cross_context):
        """单步执行：模板组装 → _structured（校验 + 修复重试）→ 跨步校验并入；耗时入 step_calls。"""
        started = time.monotonic()
        try:
            value = self._structured(
                template.messages(payload),
                lambda v: _cross_check(template, v, cross_context),
                template_id=template.template_id,
            )
        except Exception as exc:  # noqa: BLE001 - 管线统一包装
            if isinstance(exc, PipelineError):
                raise
            raise PipelineError(f"领域探索步骤 {template.step} 失败：{exc}") from exc
        self.step_calls.append({
            "step": template.step,
            "template_id": template.template_id,
            "duration_ms": int((time.monotonic() - started) * 1000),
        })
        return value


class CoursePipeline(ExploreAdvisorBase):
    """课程教材采选：五步链（① 提名 → ② 核验 → ③ 三问 → ④ 补提名 → ⑤ 整理），QED-084。

    模型只在 ① 提名与 ⑤ 整理两端出场；② 核验与 ③ 三问由确定性程序完成——书目事实
    不经过模型转写，假书在核验面暴露，套形状缺口由代码判定后打回补提名。
    """

    contract_version = "prompt-optimize-v4"

    def __init__(self, *, proxy: str = "", pool_providers: Any = None, pool_limit: int = 3,
                 max_rounds: int = 2, **kwargs: Any) -> None:
        # ⑤ 步每套含回填后的完整 refs + intro 100~200 字，输出较长；
        # API/CLI 经 _advisor_kwargs 显式传 settings.llm_max_tokens=4096 会截断（finish_reason=length），
        # 故用 max 下限放宽到 16384。
        kwargs["max_tokens"] = max(int(kwargs.get("max_tokens", 16384)), 16384)
        super().__init__(**kwargs)
        self.proxy = proxy
        self._pool_providers = pool_providers
        self._owned_providers: list[tuple[str, Any]] | None = None
        self.pool_limit = pool_limit
        self.max_rounds = max(1, max_rounds)
        self.step_calls: list[dict[str, Any]] = []
        """单步调用明细（step/template_id/duration_ms，含修复重试耗时）。"""

    def _providers(self) -> list[tuple[str, Any]]:
        if self._pool_providers is not None:
            return list(self._pool_providers)
        if self._owned_providers is None:
            self._owned_providers = default_providers(proxy=self.proxy)
        return list(self._owned_providers)

    def close(self) -> None:
        """核验面 provider 自带 httpx 客户端，随管线一起关（注入的 provider 归调用方关）。"""
        for _, provider in self._owned_providers or ():
            provider.close()
        self._owned_providers = None
        super().close()

    def explore(
        self,
        course: dict[str, Any],
        *,
        domain_name: str = "",
        mode: str = "direct",
        ref_text: str = "",
        ref_doc_path: str = "",
    ) -> dict[str, Any]:
        """为已知课程采选「教材 + 习题集（+ 题解）」成套方案。

        course 逐字透传（含 course_id/name/aliases/stage/prerequisites/note 等，note 为课程介绍）；
        domain_name 用于 priors 注入（教材偏好）；mode/ref_* 与领域管线同语义。
        """
        reference = _read_reference(mode, ref_text, ref_doc_path)
        nominations_template = templates_mod.get_template("course-explore", "nominations")
        tutorials_template = templates_mod.get_template("course-explore", "tutorials")
        book_preference = get_prior_for_step(domain_name, "tutorials")
        providers = self._providers()

        nominations: list[dict[str, Any]] = []
        nudge: dict[str, Any] = {}
        pool = PoolResult(lines=(), missing=())
        shape = assess_shape(())
        for round_index in range(1, self.max_rounds + 1):
            batch = self._run(nominations_template, {
                "course": course,
                "book_preference": get_prior_for_step(domain_name, "nominations"),
                "reference": reference,
                "nudge": nudge,
            })["tutorials"]
            base = len(nominations)
            for offset, item in enumerate(batch, 1):
                item["tutorial_no"] = str(base + offset)
            nominations.extend(batch)
            pool = build_pool(nominations, providers=providers, limit=self.pool_limit)
            shape = assess_shape(pool.lines)
            if shape.sufficient or round_index == self.max_rounds:
                break
            nudge = nudge_from(shape, batch)

        if not pool.lines:
            raise PipelineError(
                "核验集为空：提名的书目无一通过书名+作者+语言核验，或核验面不可达"
                f"（missing＝{[item.get('reason', '') for item in pool.missing]}）",
                code="POOL_EMPTY",
            )

        value = self._run(tutorials_template, {
            "course": course,
            "book_preference": book_preference,
            "reference": reference,
            "pool": pool_view(pool.lines),
        })
        enriched = []
        for item in value["tutorials"]:
            entry = dict(item)
            entry["proposal_id"] = f"pp_{secrets.token_hex(6)}"
            enriched.append(entry)
        return {
            "course": course,
            "tutorials": enriched,
            "evidence": {
                "nominated_tutorials": len(nominations),
                "nominated_books": sum(
                    len(item.get("textbook") or ()) + (1 if item.get("exercise") else 0)
                    for item in nominations
                ),
                "rounds": min(round_index, self.max_rounds),
                "shape": {
                    "sufficient": shape.sufficient,
                    "missing_tiers": list(shape.missing_tiers),
                    "missing_roles": list(shape.missing_roles),
                    "soft_gaps": list(shape.soft_gaps),
                },
                "verified": pool_view(pool.lines),
                "missing": [dict(item) for item in pool.missing],
                "provider_calls": [dict(item) for item in pool.calls],
            },
        }

    def _run(self, template, payload):
        """单步执行：模板组装 → _structured（校验 + 修复重试）；耗时入 step_calls。"""
        started = time.monotonic()
        try:
            value = self._structured(
                template.messages(payload),
                template.validator(payload),
                template_id=template.template_id,
            )
        except Exception as exc:  # noqa: BLE001 - 管线统一包装
            if isinstance(exc, PipelineError):
                raise
            raise PipelineError(f"课程探索步骤 {template.step} 失败：{exc}") from exc
        self.step_calls.append({
            "step": template.step,
            "template_id": template.template_id,
            "duration_ms": int((time.monotonic() - started) * 1000),
        })
        return value
