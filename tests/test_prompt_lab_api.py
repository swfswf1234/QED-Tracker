"""prompt-lab dry-run API 契约测试（QED-043 评估模式）。

守护面：POST /api/v1/prompt-explores/dry-run 同步执行领域探索管线，
不入任务队列，唯一痕迹是 qed_llm_calls 的 LLM 日志
（direct 模式由 LlmClient 写入）。
零公网：DomainPipeline 经 monkeypatch 替换为固定响应 fake。
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from qed_tracker.api import main as api_main
from qed_tracker.config import load_settings
from qed_tracker.prompt_lab.pipeline import DomainPipeline, NameConfirmationRequired, PipelineError


def _assert_domain_dry_run_shape(body: dict) -> None:
    """校验领域 dry-run 的精确响应形状与状态字段，供变异探针复用。"""
    assert body["dry_run"] is True
    assert isinstance(body["confirmation_required"], bool)
    assert isinstance(body["retrieval"], dict)
    assert body["retrieval"]["status"] in {
        "disabled", "ok", "partial", "no_evidence", "unavailable",
    }
    if body["confirmation_required"]:
        assert set(body) == {"dry_run", "confirmation_required", "name_check", "retrieval"}
        assert isinstance(body["name_check"], dict)
    else:
        assert set(body) == {"dry_run", "confirmation_required", "report", "calls", "retrieval"}
        assert set(body["report"]) == {"domain", "courses", "path"}
        assert isinstance(body["calls"], list)
        for call in body["calls"]:
            assert set(call) == {"step", "template_id", "duration_ms"}



class FakePipeline:
    """固定报告 fake；记录构造 kwargs 与最近一次 explore 入参。"""

    last_instance: FakePipeline | None = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.step_calls = [
            {"step": "domain", "template_id": "domain-explore/domain@v9", "duration_ms": 5},
            {"step": "courses", "template_id": "domain-explore/courses@v9", "duration_ms": 6},
        ]
        self.last_call: dict = {}
        self.retrieval = {"status": "disabled", "sources": [], "reasons": [], "injected_chars": 0}
        FakePipeline.last_instance = self

    def explore(self, domain_name, *, scope_hint="", mode="direct", ref_text="", ref_doc_path="",
                confirm_name_override=""):
        self.last_call = {
            "domain_name": domain_name,
            "scope_hint": scope_hint,
            "mode": mode,
            "ref_text": ref_text,
            "ref_doc_path": ref_doc_path,
            "confirm_name_override": confirm_name_override,
        }
        if mode == "doc" and not Path(ref_doc_path).is_file():
            raise PipelineError(f"探索文档无法读取：{ref_doc_path}", code="INVALID_PARAMS")
        if mode == "text" and not ref_text.strip():
            raise PipelineError("mode=text 必须提供非空 ref_text", code="INVALID_PARAMS")
        return {
            "domain": {"final_name": domain_name, "description": "d", "level": "本科-硕士",
                       "classic_tracks": [], "entry_requirements": []},
            "courses": [],
            "path": {"notes": "", "edges": [], "graph_td": "graph TD\n"},
        }

    def metadata(self):
        return {"retrieval": self.retrieval}

    def close(self):
        self.closed = True


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "DomainPipeline", FakePipeline)
    FakePipeline.last_instance = None
    settings = replace(load_settings(data_root=tmp_path), db_password="")
    app = api_main.create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def test_dry_run_returns_report_step_calls_and_closes(client) -> None:
    response = client.post(
        "/api/v1/prompt-explores/dry-run",
        json={"domain_name": "高等数学", "scope_hint": "本科-硕士", "mode": "direct"},
    )
    assert response.status_code == 200
    body = response.json()
    _assert_domain_dry_run_shape(body)
    assert body["dry_run"] is True
    assert body["confirmation_required"] is False
    assert body["report"]["domain"]["final_name"] == "高等数学"
    assert [c["template_id"] for c in body["calls"]] == [
        "domain-explore/domain@v9", "domain-explore/courses@v9",
    ]
    instance = FakePipeline.last_instance
    assert instance is not None
    assert instance.kwargs["api_key"] == "k"
    assert instance.last_call == {
        "domain_name": "高等数学", "scope_hint": "本科-硕士",
        "mode": "direct", "ref_text": "", "ref_doc_path": "",
        "confirm_name_override": "",
    }
    assert getattr(instance, "closed", False)
    assert body["retrieval"]["status"] == "disabled"
    assert instance.kwargs["retrieval_client_factory"] is None


def test_real_domain_dry_run_has_no_business_or_file_side_effects(tmp_path, monkeypatch) -> None:
    """真实 DomainPipeline dry-run 不建任务、不写业务表、不落探索 JSON。"""
    from sqlalchemy import create_engine, func, select
    from sqlalchemy.orm import sessionmaker

    from qed_tracker.db.engine import utc_now
    from qed_tracker.db.knowledge_repository import KnowledgeRepository
    from qed_tracker.db.models import Base, QedDomain

    class RealPipeline(DomainPipeline):
        def _run(self, template, payload, context):
            self.step_calls.append({"step": template.step, "template_id": template.template_id, "duration_ms": 1})
            if template.step == "domain":
                return {"name_check": {"valid": True}, "description": "d", "level": "本科",
                        "classic_tracks": [], "entry_requirements": []}
            return {"courses": [], "notes": ""}

    data_root = tmp_path / "data"
    data_root.mkdir()
    engine = create_engine(f"sqlite:///{tmp_path / 'side-effects.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    now = utc_now()
    with factory() as session:
        session.add(QedDomain(domain_id="math", name="数学", description="d", stages=["基础"],
                              created_at=now, updated_at=now))
        session.commit()

    def table_counts() -> dict[str, int]:
        with factory() as session:
            return {table.name: session.scalar(select(func.count()).select_from(table))
                    for table in Base.metadata.sorted_tables}

    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "DomainPipeline", RealPipeline)
    repo = KnowledgeRepository(lambda: factory())
    app = api_main.create_app(
        replace(load_settings(data_root=data_root), db_password=""), knowledge_repository=repo,
    )
    before_counts = table_counts()
    before_files = sorted(path.relative_to(data_root).as_posix() for path in data_root.rglob("*"))
    with TestClient(app) as test_client:
        response = test_client.post("/api/v1/prompt-explores/dry-run", json={"domain_name": "数学"})
    assert response.status_code == 200
    _assert_domain_dry_run_shape(response.json())
    assert table_counts() == before_counts
    assert sorted(path.relative_to(data_root).as_posix() for path in data_root.rglob("*")) == before_files
    engine.dispose()


def test_domain_dry_run_shape_guard_rejects_mutations(client) -> None:
    """探针自测：形状守护必须拒绝漏字段、非布尔状态和非法回执状态。"""
    valid = {
        "dry_run": True, "confirmation_required": False,
        "report": {"domain": {}, "courses": [], "path": {}}, "calls": [],
        "retrieval": {"status": "disabled"},
    }
    _assert_domain_dry_run_shape(valid)
    for mutate in (
        lambda body: body.pop("report"),
        lambda body: body.update(dry_run="true"),
        lambda body: body["retrieval"].update(status="unknown"),
    ):
        body = {**valid, "report": dict(valid["report"]), "retrieval": dict(valid["retrieval"])}
        mutate(body)
        with pytest.raises(AssertionError):
            _assert_domain_dry_run_shape(body)


def test_dry_run_injects_retrieval_factory_and_returns_receipt(tmp_path, monkeypatch) -> None:
    def factory():
        return object()

    receipt = {
        "status": "ok", "term": "图灵机", "sources": [{"source_id": "wikipedia-zh"}],
        "reasons": [], "elapsed_ms": 12, "cache_hit": False, "injected_chars": 200,
    }

    class RetrievalPipeline(FakePipeline):
        def metadata(self):
            return {"retrieval": receipt}

    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "DomainPipeline", RetrievalPipeline)
    settings = replace(load_settings(data_root=tmp_path), db_password="")
    app = api_main.create_app(settings, definition_retrieval_factory=factory)
    with TestClient(app) as test_client:
        response = test_client.post("/api/v1/prompt-explores/dry-run", json={"domain_name": "图灵机"})

    assert response.status_code == 200
    assert response.json()["retrieval"] == receipt
    assert RetrievalPipeline.last_instance.kwargs["retrieval_client_factory"] is factory


def test_dry_run_returns_confirmation_marker_when_name_needs_review(tmp_path, monkeypatch) -> None:
    class ConfirmPipeline(FakePipeline):
        def explore(self, domain_name, **kw):
            self.last_call = {"domain_name": domain_name}
            raise NameConfirmationRequired(
                {"valid": False, "reason": "疑似拼写错误", "suggested_name": "高等数学"}
            )

        def metadata(self):
            return {"retrieval": {"status": "ok", "term": self.last_call["domain_name"], "sources": [], "reasons": []}}

    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "DomainPipeline", ConfirmPipeline)
    settings = replace(load_settings(data_root=tmp_path), db_password="")
    app = api_main.create_app(settings)
    with TestClient(app) as test_client:
        response = test_client.post("/api/v1/prompt-explores/dry-run", json={"domain_name": "高凳数学"})
    assert response.status_code == 200
    body = response.json()
    _assert_domain_dry_run_shape(body)
    assert body["confirmation_required"] is True
    assert body["name_check"]["suggested_name"] == "高等数学"
    assert body["retrieval"]["status"] == "ok"
    assert body["retrieval"]["term"] == "高凳数学"
    assert "report" not in body


def test_dry_run_scope_hint_defaults_when_blank(client) -> None:
    client.post("/api/v1/prompt-explores/dry-run", json={"domain_name": "物理学", "mode": "direct"})
    instance = FakePipeline.last_instance
    assert instance is not None
    assert instance.last_call["scope_hint"]  # 回退到默认范围说明（非空）


def test_dry_run_requires_domain_name(client) -> None:
    response = client.post("/api/v1/prompt-explores/dry-run", json={})
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARAMS"


def test_dry_run_rejects_unknown_mode(client) -> None:
    response = client.post(
        "/api/v1/prompt-explores/dry-run", json={"domain_name": "x", "mode": "web"}
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARAMS"


def test_dry_run_doc_mode_missing_file_maps_invalid_params(client, tmp_path) -> None:
    missing = str(tmp_path / "nope.txt")
    response = client.post(
        "/api/v1/prompt-explores/dry-run",
        json={"domain_name": "高等数学", "mode": "doc", "ref_doc_path": missing},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARAMS"
    assert getattr(FakePipeline.last_instance, "closed", False)  # 失败也要关闭连接


def test_dry_run_passes_confirm_name_override(client) -> None:
    client.post(
        "/api/v1/prompt-explores/dry-run",
        json={"domain_name": "高等数学", "confirm_name_override": "高等数学"},
    )
    instance = FakePipeline.last_instance
    assert instance is not None
    assert instance.last_call.get("domain_name") == "高等数学"


def test_dry_run_llm_failure_maps_502(tmp_path, monkeypatch) -> None:
    class BoomPipeline(FakePipeline):
        def explore(self, domain_name, **kw):
            raise PipelineError("模型网络请求失败", code="LLM_UNAVAILABLE")

    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "DomainPipeline", BoomPipeline)
    settings = replace(load_settings(data_root=tmp_path), db_password="")
    app = api_main.create_app(settings)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/prompt-explores/dry-run", json={"domain_name": "高等数学"}
        )
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "LLM_UNAVAILABLE"


def test_dry_run_unconfigured_key_maps_409(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(api_main, "llm_api_key", lambda: "")
    # 强制 local 模式：本机 .env 可能设 qed-engine，避免绕过无密钥检查
    settings = replace(load_settings(data_root=tmp_path, api_select="local"), db_password="")
    app = api_main.create_app(settings)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/prompt-explores/dry-run", json={"domain_name": "高等数学"}
        )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "LLM_UNAVAILABLE"


# ---------------- QED-047（A1）：课程层探索 dry-run 端点 ----------------


class FakeCoursePipeline:
    """课程管线固定 fake；记录构造 kwargs 与最近一次 explore 入参。"""

    last_instance: FakeCoursePipeline | None = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.step_calls = [
            {"step": "tutorials", "template_id": "course-explore/tutorials@v5", "duration_ms": 9},
        ]
        self.last_call: dict = {}
        FakeCoursePipeline.last_instance = self

    def explore(self, course, *, domain_name="", mode="direct", ref_text="", ref_doc_path=""):
        self.last_call = {
            "course": course, "domain_name": domain_name, "mode": mode,
            "ref_text": ref_text, "ref_doc_path": ref_doc_path,
        }
        if mode == "doc" and not Path(ref_doc_path).is_file():
            raise PipelineError(f"探索文档无法读取：{ref_doc_path}", code="INVALID_PARAMS")
        if mode == "text" and not ref_text.strip():
            raise PipelineError("mode=text 必须提供非空 ref_text", code="INVALID_PARAMS")
        return {
            "course": course,
            "tutorials": [
                {
                    "set_no": "1", "name": "教程1：菲赫金哥尔茨《微积分学教程》",
                    "position": "comprehensive", "intro": "苏版经典三卷本，中文翻译成熟，适合系统学习微积分。" * 5,
                    "textbook_ref": [{"line_id": "T1-B1"}], "exercise_ref": [{"line_id": "T1-E1"}],
                    "parallel_ref": None, "proposal_id": "pp_abc123",
                },
                {
                    "set_no": "2", "name": "教程2：Rudin《数学分析原理》",
                    "position": "beginner", "intro": "以严谨证明建立分析学基础，适合作为主教材。" * 6,
                    "textbook_ref": [{"line_id": "T2-B1"}], "exercise_ref": None,
                    "parallel_ref": None, "proposal_id": "pp_def456",
                },
            ],
            "evidence": {
                "nominated_tutorials": 2, "nominated_books": 3, "rounds": 1,
                "shape": {"sufficient": True, "missing_tiers": [], "missing_roles": [], "soft_gaps": []},
                "verified": [
                    {"line_id": "T1-B1", "tutorial_no": "1", "roles": ["textbook"], "tier": "comprehensive",
                     "title": "微积分学教程", "language": "zh", "authors": [{"name": "菲赫金哥尔茨", "role": "author"}]},
                    {"line_id": "T1-E1", "tutorial_no": "1", "roles": ["exercises"], "tier": "comprehensive",
                     "title": "吉米多维奇数学分析习题集", "language": "zh", "authors": [{"name": "吉米多维奇", "role": "author"}]},
                    {"line_id": "T2-B1", "tutorial_no": "2", "roles": ["textbook"], "tier": "introductory",
                     "title": "数学分析原理", "language": "en", "authors": [{"name": "Rudin", "role": "author"}]},
                ],
                "missing": [], "provider_calls": [],
            },
        }

    def close(self):
        self.closed = True


@pytest.fixture
def course_client(tmp_path, monkeypatch):
    """注入 SQLite 仓储（种子 01 数学分析）+ FakeCoursePipeline。"""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from qed_tracker.db.engine import utc_now
    from qed_tracker.db.knowledge_repository import KnowledgeRepository
    from qed_tracker.db.models import Base, QedCourse, QedDomain

    engine = create_engine(f"sqlite:///{tmp_path / 'course.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    now = utc_now()
    session.add(QedDomain(domain_id="math", name="数学（高等数学）", description="d",
                          stages=["基础", "进阶"], created_at=now, updated_at=now))
    session.add(QedCourse(course_id="01_math_analysis", domain_id="math", sort_order=1,
                          name="数学分析", aliases=["微积分"], stage="基础", prerequisites=[],
                          related_targets=[], description="分析学地基",
                          created_at=now, updated_at=now))
    session.commit()
    repo = KnowledgeRepository(lambda: factory())
    monkeypatch.setattr(api_main, "llm_api_key", lambda: "k")
    monkeypatch.setattr(api_main, "CoursePipeline", FakeCoursePipeline)
    FakeCoursePipeline.last_instance = None
    app = api_main.create_app(load_settings(data_root=tmp_path), knowledge_repository=repo)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def test_course_dry_run_returns_report_and_calls(course_client) -> None:
    response = course_client.post(
        "/api/v1/courses/01_math_analysis/prompt-explores/dry-run",
        json={"mode": "direct"},
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"dry_run", "report", "calls"}
    assert body["dry_run"] is True
    assert set(body["report"]) == {"course", "tutorials", "evidence"}
    assert body["report"]["course"]["course_id"] == "01_math_analysis"
    assert body["report"]["course"]["name"] == "数学分析"
    from qed_tracker.prompt_lab.templates import get_template
    validated = get_template("course-explore", "tutorials").validate_for(
        {"pool": body["report"]["evidence"]["verified"]}
    )({"tutorials": body["report"]["tutorials"]})
    assert {item["set_no"] for item in validated["tutorials"]} == {"1", "2"}
    tutorial = body["report"]["tutorials"][0]
    assert set(tutorial) == {"set_no", "name", "position", "intro", "textbook_ref",
                             "exercise_ref", "parallel_ref", "proposal_id"}
    assert tutorial["proposal_id"].startswith("pp_")
    assert tutorial["textbook_ref"] == [{"line_id": "T1-B1"}]
    assert body["calls"][0]["template_id"] == "course-explore/tutorials@v5"
    instance = FakeCoursePipeline.last_instance
    assert instance is not None
    assert instance.last_call["course"]["description"] == "分析学地基"
    assert getattr(instance, "closed", False)


def test_course_dry_run_unknown_course_404(course_client) -> None:
    response = course_client.post("/api/v1/courses/nope/prompt-explores/dry-run", json={})
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "COURSE_NOT_FOUND"


def test_course_dry_run_rejects_unknown_mode(course_client) -> None:
    response = course_client.post(
        "/api/v1/courses/01_math_analysis/prompt-explores/dry-run", json={"mode": "web"}
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARAMS"


def test_course_dry_run_doc_mode_missing_file_maps_invalid_params(course_client, tmp_path) -> None:
    missing = str(tmp_path / "nope.txt")
    response = course_client.post(
        "/api/v1/courses/01_math_analysis/prompt-explores/dry-run",
        json={"mode": "doc", "ref_doc_path": missing},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARAMS"
    assert getattr(FakeCoursePipeline.last_instance, "closed", False)


def test_course_dry_run_unconfigured_key_maps_409(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(api_main, "llm_api_key", lambda: "")
    # 强制 local 模式：本机 .env 可能设 qed-engine，避免绕过无密钥检查
    settings = replace(load_settings(data_root=tmp_path, api_select="local"), db_password="")
    app = api_main.create_app(settings)
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/courses/01_math_analysis/prompt-explores/dry-run", json={}
        )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "LLM_UNAVAILABLE"


def test_course_dry_run_llm_failure_maps_502(course_client, monkeypatch) -> None:
    """QED-047 502 覆盖：LLM 层异常映射为502 + 原始错误码。"""

    class BoomCoursePipeline(FakeCoursePipeline):
        def explore(self, course, **kw):
            raise PipelineError("模型网络请求失败", code="LLM_UNAVAILABLE")

    monkeypatch.setattr(api_main, "CoursePipeline", BoomCoursePipeline)
    response = course_client.post(
        "/api/v1/courses/01_math_analysis/prompt-explores/dry-run",
        json={"mode": "direct"},
    )
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "LLM_UNAVAILABLE"
