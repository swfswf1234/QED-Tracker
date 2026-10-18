"""书籍五阶段取书编排（QED-050，2026-09 设计裁决）与登记链路。

五阶段：检索 → 确认（确定性预筛 → 介绍查取(enrich) → LLM 确认） → 下载（候选级预算）
→ 机器验收（staging，无 LLM）→ 登记（mark_owned 唯一写入口）。语义唯一事实源：
docs/design/download-pipeline.md（九项裁决）。

- 阶段1 检索：渠道遍历顺序 = QED_SOURCES；硬编码检索词规则集 ① original_title+第一作者姓
  → ② title+作者（排除 translator）→ ③ title → ④ title+part，渠道内命中即止、跨渠道
  独立执行。全部渠道×query 无可用候选后，LLM 检索词变体兜底一次（book-query/variants@v1，
  书级全局、不逐渠道触发），变体重走渠道×query 循环；LLM 不可用 → 转人工指引。
- 阶段2 确认：预筛只拒硬失配（语言冲突/标题<0.82/作者全部<0.72，元数据缺失不硬拒，
  复用 matching.py 相似度函数）；介绍查取在 providers 内零新增 HTTP 完成（enrich 字段
  随 search/resolve 响应带回）；LLM 确认 book-confirm/assess@v1，verdict ∈
  {confirmed, uncertain}，confirmed→自动下载、uncertain→qt_sources 留痕换下一候选；
  LLM 失败/预算耗尽按 uncertain 降级，不阻塞。QED_BOOK_LLM_CONFIRM=false 时预筛通过
  即下载（明示降级风险）。
- 阶段3 下载：候选级预算（默认 300s）覆盖 resolve→开始稳定下载；「开始稳定下载」=
  首个 chunk 写入 .part（预算释放，允许跑完）；未到释放点超时 → 候选失败换下一个，
  孤儿线程随 service.close() 断连自灭；来源声明 md5 校验保留。
- 阶段4 机器验收：在 staging（tmp/qed-tracker/downloads）执行 accept_pdf 硬门槛
  （魔数/可解析/非加密/页数/大小）+ 文本层软信号（只记录不拒绝）；未过门槛文件停留
  staging 由下载器清理，永不进入数据根成品区。
- 阶段5 登记：repo.mark_owned 唯一写 qt_books.holding/file_path；内容身份三列
  （sha256/size_bytes/page_count）由 repo.set_content_identity 同步写入（QED-071 B 轮，
  资源 JSON 岛已退役、register_candidate 删除）；已 owned 书 fetch → no-op。
  LLM 判断不写资源事实。
- 教程级批处理：refs 聚合书集（去重）→ 排除已 owned → 默认 textbook_ref+exercise_ref
  （include_parallel 显式纳入 parallel_ref）→ 单任务顺序逐书 → 部分失败不中断。
- 论文分叉（QED-068 B 步）：`qt_books.kind='paper'` 不走「渠道 × 书名」检索——按
  `qt_sources(channel='arxiv')` 的 arXiv ID 经 arXiv 来源解析 PDF 直链，其余（预算下载、staging
  机器验收、promote 落盘、五层态迁移、内容身份三列）与教材共用本编排器；成品桶强制
  `raw/<domain>/_general/papers/<year>/`（论文没有默认桶），内容校验按「ID 解析到的即匹配」
  口径，不跑标题相似度。

并发与隔离：每次 fetch 经 factory 新建独立 BookService（providers + downloader +
books repo）与 advisor，结束即 close（中止超时候选遗留的孤儿下载线程连接）；staging
路径带唯一 tag，孤儿线程与后续候选不写同名 .download/.part 文件。
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from pathlib import Path

from qed_tracker.application.books import BookService
from qed_tracker.application.resources import ResourceService
from qed_tracker.config import Settings
from qed_tracker.db.knowledge_repository import KnowledgeRepository, _refs_book_ids
from qed_tracker.db.models import BookKind
from qed_tracker.downloader import DownloadManager, accept_pdf, verify_content
from qed_tracker.inventory import DEFAULT_DOMAIN_ID, raw_course_dir, raw_general_dir
from qed_tracker.matching import _language, _similarity
from qed_tracker.models import Availability, BookExpectation, Candidate, ResourceKind
from qed_tracker.providers.books import create_book_providers

ProgressCallback = Callable[[int, str], None]

logger = logging.getLogger("qed_tracker.book_fetch")

PAPER_SOURCE_CHANNEL = "arxiv"
"""论文书行的内容身份渠道（QED-068 B 步）：`qt_sources(channel='arxiv')` 的 provider_id 即 arXiv ID。"""


class BookFetchError(RuntimeError):
    """全部自动候选失败：消息携带逐候选摘要、预筛失配与人工下载指引。"""


def build_book_service(
    settings: Settings,
    names: tuple[str, ...] | None = None,
    *,
    books: KnowledgeRepository | None = None,
) -> BookService:
    """每次取书任务新建独立 BookService（与 CLI _book_service 同构，任务结束 close）。

    QED-071 B 轮：`books` 必传（M4）——书侧去重与内容身份写读全在 qt_books，
    无 repo 时教材下载路径显式报错，不再回落资源 JSON 岛。
    """
    providers = create_book_providers(
        names or settings.sources,
        proxy=settings.proxy,
        timeout=settings.timeout_seconds,
        tls_verify=settings.tls_verify,
    )
    downloader = DownloadManager(
        proxy=settings.proxy,
        timeout=settings.timeout_seconds,
        retries=settings.retries,
        tls_verify=settings.tls_verify,
        max_bytes=settings.max_download_bytes,
    )
    return BookService(providers, ResourceService(settings.data_root, downloader, books=books))


@dataclass(frozen=True, slots=True)
class _Verdict:
    ok: bool  # True=confirmed（或 LLM 关闭降级放行）；False=uncertain/LLM 不可用
    note: str = ""


def _surname(name: str) -> str:
    parts = name.split()
    return parts[-1] if len(parts) > 1 else name


def _hardcoded_queries(book: BookExpectation) -> list[str]:
    """阶段1 硬编码检索词规则集（设计表 ①~④）：出版社/丛书/年份不进检索词。"""
    queries: list[str] = []
    if book.original_title:
        queries.append(" ".join([book.original_title, _surname(book.authors[0])] if book.authors else [book.original_title]).strip())
    if book.authors:
        queries.append(f"{book.title} {' '.join(book.authors)}".strip())
    queries.append(book.title)
    if book.part:
        queries.append(f"{book.title} {book.part}".strip())
    return list(dict.fromkeys(q for q in queries if q))


def _expectation(book) -> BookExpectation:
    """qt_books 行 → 期望元数据（authors 仅 role=author，translator 排除防污染）。"""
    authors = tuple(
        str(entry.get("name", "")).strip()
        for entry in (book.authors or [])
        if isinstance(entry, dict) and entry.get("role", "author") == "author"
    )
    return BookExpectation(
        title=book.title,
        original_title=(book.original_title or "").strip(),
        part=book.part or "",
        authors=tuple(name for name in authors if name),
        language=book.language or "",
        publisher=book.publisher or "",
        edition=book.edition or "",
        year=str(book.year) if book.year else "",
    )


def _prescreen_rejection(candidate: Candidate, book: BookExpectation) -> str:
    """阶段2 确定性预筛（不耗 LLM）：只拒硬失配，元数据缺失不硬拒；空串 = 通过。

    复用 matching.py 相似度函数（设计：取 match_candidate 的硬失配子集，不复用其
    strict 判定与 CatalogTarget 语义——冻结目录链路不动）。
    """
    if book.language and candidate.language and _language(candidate.language) != _language(book.language):
        return f"语言失配（期望 {book.language}，候选 {candidate.language}）"
    expected_titles = [title for title in (book.title, book.original_title) if title]
    if expected_titles and candidate.title:
        best = max(_similarity(candidate.title, title) for title in expected_titles)
        if best < 0.82:
            return f"标题相似度 {best:.2f} < 0.82"
    if candidate.authors and book.authors:
        actual = " ".join(candidate.authors)
        if max((_similarity(actual, author) for author in book.authors), default=0.0) < 0.72:
            return "作者与期望全部低相似"
    return ""


class BookFetchService:
    """对单册书执行五阶段取书，或按教程批处理；书级入口 fetch()，教程级入口 fetch_tutorial()。"""

    def __init__(
        self,
        repo: KnowledgeRepository,
        service_factory: Callable[[], BookService],
        *,
        data_root: Path,
        candidate_budget: float = 300.0,
        min_pages: int = 10,
        min_size_bytes: int = 204800,
        search_limit: int = 8,
        query_variants: int = 3,
        llm_query: bool = True,
        llm_confirm: bool = True,
        advisor_factory: Callable[[], object | None] | None = None,
        paper_provider=None,
    ):
        self.repo = repo
        self.service_factory = service_factory
        self.data_root = data_root
        self.candidate_budget = max(0.05, candidate_budget)
        self.min_pages = min_pages
        self.min_size_bytes = min_size_bytes
        self.search_limit = search_limit
        self.query_variants = max(1, query_variants)
        self.llm_query = llm_query
        self.llm_confirm = llm_confirm
        self.advisor_factory = advisor_factory
        # kind=paper 分叉用的 arXiv 来源（只解析直链，不参与书名检索）；由调用方持有并关闭。
        self.paper_provider = paper_provider

    # ---------------- 书级入口 ----------------

    def fetch(self, book_id: str, *, progress: ProgressCallback | None = None) -> dict:
        """书级五阶段取书：已 owned → no-op；成功 → holding=owned + file_path。

        `kind='paper'` 的行在状态检查与自动 decide 之后转 `_fetch_paper` 直取分叉。
        """
        book = self.repo.get_book(book_id)
        if book is None:
            raise KeyError(f"书籍不存在：{book_id}")
        if book.holding == "owned":
            return {"ok": True, "book_id": book_id, "skipped": True, "reason": "已 owned，无需取书",
                    "file_path": book.file_path or ""}
        # 状态检查（QED-076 拆列）：选用态 status ∈ {candidate, decided, parallel}
        # 且下载态 download_state ∈ {none, failed} 方可取书；downloading 需先 cancel 复位，
        # downloaded/verified 已到手（holding=owned 已于上方 no-op 返回）。
        from qed_tracker.db.models import BookDownloadState, BookStatus
        current_status = BookStatus(book.status)
        current_download = BookDownloadState(book.download_state)
        if current_status not in (BookStatus.CANDIDATE, BookStatus.DECIDED, BookStatus.PARALLEL):
            raise ValueError(
                f"当前选用状态 {current_status.value} 不可取书"
                "（允许 candidate/decided/parallel）"
            )
        if current_download not in (BookDownloadState.NONE, BookDownloadState.FAILED):
            raise ValueError(
                f"当前下载状态 {current_download.value} 不可取书"
                "（允许 none/failed；downloading 需先 cancel 复位）"
            )
        # 自动 decide：candidate/parallel → decided
        if current_status in (BookStatus.CANDIDATE, BookStatus.PARALLEL):
            self.repo.decide_book(book_id)
        expectation = _expectation(book)

        def report(value: int, message: str) -> None:
            if progress is not None:
                progress(value, message)

        advisor = self.advisor_factory() if self.advisor_factory is not None else None
        service = self.service_factory()
        state = _RoundState(book_id=book_id)
        try:
            report(5, f"取书：{book.title}")
            if (book.kind or "") == BookKind.PAPER.value:
                return self._fetch_paper(service, book, report)
            # 开始下载前设置状态：decided → downloading
            self.repo.start_download(book_id)
            outcome, found_any = self._round(service, advisor, book, expectation, _hardcoded_queries(expectation), state, report)
            if not found_any:
                self.repo.add_source(
                    book_id, channel="search", ok=False,
                    note=f"零可用候选（queries={state.queries_used}）" + self._prescreen_note(state),
                    file_keywords="；".join(dict.fromkeys(state.queries_used)),
                )
                # 书级全局兜底：LLM 检索词变体一次（不逐渠道触发），变体重走渠道×query 循环
                if self.llm_query and advisor is not None:
                    report(35, "硬编码检索词耗尽，请求 LLM 检索词变体")
                    variants, variants_note = self._propose_variants(advisor, expectation)
                    if variants:
                        outcome, found_any = self._round(service, advisor, book, expectation, variants, state, report)
                        if not found_any:
                            self.repo.add_source(book_id, channel="search", ok=False,
                                                 note=f"LLM 变体零可用候选（queries={variants}）")
                    else:
                        note = variants_note or "LLM 检索词变体为空"
                        state.notices.append(note)
                        self.repo.add_source(book_id, channel="search", ok=False, note=note)
                elif self.llm_query:
                    note = "LLM 不可用，无法生成检索词变体"
                    state.notices.append(note)
                    self.repo.add_source(book_id, channel="search", ok=False, note=note)
            if outcome is None:
                self.repo.add_source(
                    book_id, channel="download", ok=False,
                    note=f"全部候选耗尽，转人工处理。{self._prescreen_note(state)}",
                    file_keywords="；".join(dict.fromkeys(state.queries_used)),
                )
                # 下载失败：downloading → failed
                self.repo.fail_download(book_id)
                raise BookFetchError(self._failure_message(state))
            return outcome
        except BookFetchError:
            raise
        except Exception as exc:  # noqa: BLE001 - 任务层兜底：异常汇总为书级失败并留痕
            self.repo.add_source(book_id, channel="download", ok=False, note=f"取书任务异常：{exc}")
            # 下载失败：仅 download_state=downloading 时置 failed，避免异常发生在 mark_owned 之后时
            # 用 InvalidTransition 掩盖原始异常（QED-060/QED-076 拆列）。
            current = self.repo.get_book(book_id)
            if current is not None and current.download_state == "downloading":
                self.repo.fail_download(book_id)
            raise BookFetchError(f"取书任务异常：{exc}") from exc
        finally:
            service.close()
            if advisor is not None and hasattr(advisor, "close"):
                advisor.close()

    def _fetch_paper(self, service: BookService, book, report: ProgressCallback) -> dict:
        """`kind=paper` 直取分叉（QED-068 B 步 B-6 B 案）：arXiv 内容身份 → 直链 → 同一登记链。

        论文的标识是 arXiv ID，走书名多渠道检索等于拿论文标题去图书渠道碰运气；本分支只把
        「检索+确认」两段换成「按 ID 解析直链」，预算下载、staging 机器验收、promote 落盘、
        五层态迁移与内容身份登记全部复用书本链（用户裁决 1）。调用方状态检查与自动 decide
        已在 `fetch()` 完成，此处只负责 decided → downloading → downloaded/failed。
        """
        provider = self.paper_provider
        if provider is None:
            raise ValueError(f"论文取书需要 arXiv 来源（paper_provider 未注入）：{book.book_id}")
        identity = next(
            (item for item in self.repo.list_sources(book.book_id)
             if item.channel == PAPER_SOURCE_CHANNEL and (item.provider_id or "").strip()),
            None,
        )
        if identity is None:
            raise ValueError(f"论文书行缺少 arXiv 内容身份（qt_sources channel={PAPER_SOURCE_CHANNEL}）：{book.book_id}")
        arxiv_id = identity.provider_id.strip()
        report(15, f"解析 arXiv 直链：{arxiv_id}")
        candidate = provider.get(arxiv_id)
        if not candidate.download_url:
            raise ValueError(f"arXiv 未给出 PDF 直链：{arxiv_id}")
        destination = self._destination_dir(book)
        self.repo.start_download(book.book_id)
        report(40, f"下载尝试：arxiv - {candidate.title or arxiv_id}")
        record, failure, _note = self._download_with_budget(
            service, candidate, destination_dir=destination, resolved=candidate, kind=ResourceKind.PAPER,
        )
        if record is None:
            self.repo.add_source(book.book_id, channel=PAPER_SOURCE_CHANNEL, provider_id=arxiv_id,
                                 page_url=candidate.page_url, download_url=candidate.download_url,
                                 ok=False, note=failure)
            self.repo.fail_download(book.book_id)
            raise BookFetchError(f"论文取书失败：{arxiv_id}（{failure}）")
        self.repo.add_source(book.book_id, channel=PAPER_SOURCE_CHANNEL, provider_id=arxiv_id,
                             page_url=candidate.page_url, download_url=candidate.download_url, ok=True,
                             note=f"{record.resource_id}")
        self.repo.mark_owned(book.book_id, file_path=record.file["relative_path"], download_state="downloaded")
        identity_note = self._record_content_identity(book.book_id, record)
        report(95, f"下载完成：{record.file['relative_path']}")
        return {
            "ok": True,
            "book_id": book.book_id,
            "skipped": False,
            "file_path": record.file["relative_path"],
            "resource_id": record.resource_id,
            "identity": identity_note,
            "attempts": [{"provider": PAPER_SOURCE_CHANNEL, "title": candidate.title,
                          "ok": True, "note": record.resource_id}],
            "provider_failures": [],
            "manual_guidance": [],
            "duplicates": self._duplicates(service, record, book),
        }

    # ---------------- 教程级入口 ----------------

    def fetch_tutorial(
        self, knowledge_id: str, *, include_parallel: bool = False, progress: ProgressCallback | None = None
    ) -> dict:
        """教程级批量取书：refs 聚合书集 → 排除已 owned/retired → 顺序逐书五阶段。

        部分失败不中断：成功的书保持 owned，失败的书汇总进任务结果（附人工指引）。
        """
        knowledge = self.repo.get_knowledge(knowledge_id)
        if knowledge is None:
            raise KeyError(f"教程不存在：{knowledge_id}")
        book_ids: list[str] = []
        ref_lists = [knowledge.textbook_ref or [], knowledge.exercise_ref or []]
        if include_parallel:
            ref_lists.append(knowledge.parallel_ref or [])
        for book_id in _refs_book_ids(*ref_lists):
            if book_id not in book_ids:
                book_ids.append(book_id)
        results: list[dict] = []
        for index, book_id in enumerate(book_ids):
            book = self.repo.get_book(book_id)
            if book is None or book.status == "retired":
                continue
            if book.holding == "owned":
                results.append({"book_id": book_id, "ok": True, "skipped": True, "reason": "已 owned"})
                continue
            if progress is not None:
                progress(int(90 * index / max(1, len(book_ids))), f"取书 {index + 1}/{len(book_ids)}：{book.title}")
            try:
                outcome = self.fetch(book_id)
                results.append({"book_id": book_id, "ok": True,
                                "file_path": outcome.get("file_path", ""), "skipped": outcome.get("skipped", False)})
            except BookFetchError as exc:
                results.append({"book_id": book_id, "ok": False, "error": str(exc)})
            except Exception as exc:  # noqa: BLE001 - QED-060：单本非法状态等异常不中断整批
                results.append({"book_id": book_id, "ok": False, "error": f"取书任务异常：{exc}"})
        failures = [item for item in results if not item["ok"]]
        return {
            "ok": not failures,
            "knowledge_id": knowledge_id,
            "include_parallel": include_parallel,
            "processed": results,
            "failed_count": len(failures),
        }

    # ---------------- 一轮「渠道 × query」循环 ----------------

    def _round(
        self,
        service: BookService,
        advisor,
        book,
        expectation: BookExpectation,
        queries: list[str],
        state: _RoundState,
        report: ProgressCallback,
    ) -> tuple[dict | None, bool]:
        """按 QED_SOURCES 渠道顺序执行 query 循环（硬编码轮与 LLM 变体轮共用）。

        返回 (成功 outcome, 是否找到过预筛可用候选)。渠道内命中（产出可用候选）即止，
        渠道候选耗尽换下一渠道；metadata_only 候选单独收集为人工指引，不进自动下载。
        """
        found_any = False
        for provider in service.providers:
            channel_hit = False
            for query in queries:
                if channel_hit:
                    break  # 渠道内命中即止：该渠道已有可用候选（未成功也不再跑后续 query）
                if query not in state.queries_used:
                    state.queries_used.append(query)
                try:
                    raw = provider.search(query, self.search_limit)
                except Exception as exc:  # noqa: BLE001 - 渠道级搜索失败留痕继续下一渠道
                    state.provider_failures.append((provider.name, str(exc)))
                    break
                candidates: list[Candidate] = []
                for candidate in raw:
                    key = (candidate.provider, candidate.provider_id, candidate.title.casefold())
                    if key in state.seen:
                        continue
                    state.seen.add(key)
                    if candidate.availability == Availability.METADATA_ONLY:
                        if candidate.links:
                            state.guidance.append(self._guidance(candidate))
                        continue
                    reason = _prescreen_rejection(candidate, expectation)
                    if reason:
                        state.prescreen_rejects.append(f"{candidate.provider}:{candidate.title}（{reason}）")
                        continue
                    candidates.append(candidate)
                if not candidates:
                    continue  # 该 query 无可用候选 → 渠道内下一条 query
                found_any = True
                channel_hit = True
                verdicts = self._confirm(advisor, expectation=expectation, candidates=candidates)
                destination = self._destination_dir(book)
                for index, candidate in enumerate(candidates, 1):
                    verdict = verdicts.get(candidate.provider_id)
                    if verdict is not None and not verdict.ok:
                        state.attempts.append({"provider": candidate.provider, "title": candidate.title,
                                               "ok": False, "note": verdict.note})
                        self.repo.add_source(state.book_id, channel=provider.name,
                                             provider_id=candidate.provider_id, page_url=candidate.page_url,
                                             ok=False, note=verdict.note)
                        continue
                    report(40 + int(50 * (index - 1) / max(1, len(candidates))),
                           f"下载尝试：{candidate.provider} - {candidate.title}")
                    record, failure, content_note = self._download_with_budget(
                        service, candidate, destination_dir=destination,
                        expected_titles=[t for t in (expectation.title, expectation.original_title) if t],
                    )
                    if record is None:
                        state.attempts.append({"provider": candidate.provider, "title": candidate.title,
                                               "ok": False, "note": failure})
                        self.repo.add_source(state.book_id, channel=provider.name,
                                             provider_id=candidate.provider_id, page_url=candidate.page_url,
                                             download_url=candidate.download_url, ok=False, note=failure)
                        continue
                    self.repo.add_source(state.book_id, channel=provider.name,
                                         provider_id=candidate.provider_id, page_url=candidate.page_url,
                                         download_url=candidate.download_url, ok=True,
                                         note=f"{record.resource_id}{content_note}")
                    # 阶段5 登记（裁决 4 书级完成判据）：mark_owned 唯一写 holding/file_path，
                    # 内容身份三列同事务边界紧随写入（QED-071 B 轮，岛已退役）。
                    self.repo.mark_owned(state.book_id, file_path=record.file["relative_path"], download_state="downloaded")
                    identity_note = self._record_content_identity(state.book_id, record)
                    state.attempts.append({"provider": candidate.provider, "title": candidate.title,
                                           "ok": True, "note": record.resource_id})
                    report(95, f"下载完成：{record.file['relative_path']}")
                    return {
                        "ok": True,
                        "book_id": state.book_id,
                        "skipped": False,
                        "file_path": record.file["relative_path"],
                        "resource_id": record.resource_id,
                        "identity": identity_note,
                        "attempts": state.attempts,
                        "provider_failures": state.provider_failures,
                        "manual_guidance": state.guidance,
                        "duplicates": self._duplicates(service, record, book),
                    }, True
        return None, found_any

    def _record_content_identity(self, book_id: str, record) -> str:
        """下载落盘成功后同步 qt_books 内容身份三列（B-W3）。

        D17 后 sha256 为普通索引：同内容多书各行为一行三列（N:1 共用，与岛旧语义等价），
        统一走 set_content_identity；去重命中他书只在返回值记 "shared:<book_id>" 留痕。
        写入异常记 qt_sources 留痕不失败（文件已登记，reconcile 兜底）。
        """
        sha = record.file.get("sha256") or ""
        try:
            hit = self.repo.find_owned_by_sha256(sha) if sha else None
            self.repo.set_content_identity(
                book_id, sha256=sha, size_bytes=record.file["size_bytes"], page_count=record.file["page_count"]
            )
            if hit is not None and hit.book_id != book_id:
                return f"shared:{hit.book_id}"
            return "owned"
        except (ValueError, KeyError) as exc:
            self.repo.add_source(book_id, channel="content_identity", ok=False,
                                 note=f"内容身份写入冲突（文件已登记，reconcile 可复核）：{exc}")
            return f"conflict:{exc}"

    def _confirm(self, advisor, *, expectation: BookExpectation,
                 candidates: list[Candidate]) -> dict[str, _Verdict]:
        """阶段2 LLM 确认（一批一次调用）；关闭/不可用按设计降级。"""
        if advisor is None or not self.llm_confirm:
            return {candidate.provider_id: _Verdict(True, "") for candidate in candidates}
        try:
            confirmations = advisor.confirm(expectation, candidates)
        except Exception as exc:  # noqa: BLE001 - LLM 失败按 uncertain 降级不阻塞
            note = f"LLM 确认不可用，按 uncertain 处理：{exc}"
            return {candidate.provider_id: _Verdict(False, note) for candidate in candidates}
        verdicts: dict[str, _Verdict] = {}
        for item in confirmations:
            verdicts[item.provider_id] = _Verdict(
                item.verdict == "confirmed", f"LLM {item.verdict}：{item.summary}"
            )
        return verdicts

    def _duplicates(self, service: BookService, record, book) -> dict:
        """提交面查重双报（QED-068 C 步）：登记完成后的只读清单，不影响本次登记结果。

        标题取书行登记标题（不是候选标题）——冲突对象是「这本书的其它副本」；两桶均不改动
        既有行与既有文件（download-pipeline.md「查重双报」节）。
        """
        return service.resources.duplicate_check(
            sha256=record.file.get("sha256") or "",
            title=book.title or "",
            exclude_book_id=book.book_id,
        )

    def _propose_variants(self, advisor, expectation: BookExpectation) -> tuple[list[str], str]:
        """书级 LLM 检索词变体兜底（一次）；失败返回空表 + 说明（转人工指引，不阻塞）。"""
        try:
            return advisor.propose_queries(expectation, variants=self.query_variants), ""
        except Exception as exc:  # noqa: BLE001 - LLM 不可用/预算耗尽 → 转人工指引
            return [], f"LLM 检索词变体不可用：{exc}"

    # ---------------- 阶段3+4：预算下载与 staging 验收 ----------------

    def _download_with_budget(self, service: BookService, candidate: Candidate, *,
                              destination_dir: Path,
                              expected_titles: list[str] | None = None,
                              resolved: Candidate | None = None,
                              kind: ResourceKind = ResourceKind.BOOK) -> tuple[object | None, str, str]:
        """resolve → 预检 → 候选级预算下载 → staging 机器验收 → 内容校验 → promote 落盘登记。

        预算覆盖 resolve→开始稳定下载；首个 chunk 写入 .part 即释放（允许跑完）。
        `resolved` 传入已解析直链（论文分叉：来源给出 pdf_url，不经图书渠道 resolve）；
        `kind` 决定成品登记语义（论文=ResourceKind.PAPER）。
        返回 (record, 失败原因, 内容校验 note)；成功时失败原因为空，失败时 note 为空。
        """
        started = threading.Event()
        executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="qed-book-fetch")
        tag = uuid.uuid4().hex[:8]

        def _work():
            target = resolved if resolved is not None else service.resolve(candidate)
            if not target.download_url:
                raise ValueError("resolve 无直链（IA 无公开 PDF / GB 无 downloadLink）")
            if target.size_bytes is not None and target.size_bytes < self.min_size_bytes:
                raise ValueError(f"大小预检：resolve 声明 {target.size_bytes}B < 下限 {self.min_size_bytes}B")
            return service.resources.stage_download(target, staging_tag=tag, on_start=started.set)

        try:
            future = executor.submit(_work)
            try:
                staged = future.result(timeout=self.candidate_budget)
            except FuturesTimeoutError:
                if not started.is_set():
                    # 未到释放点即超时：候选失败换下一个（孤儿线程随 close 断连自灭）
                    return None, f"超时（{self.candidate_budget:g}s 内未开始稳定下载）", ""
                staged = future.result()  # 已开始稳定下载：预算释放，允许跑完
        except Exception as exc:  # noqa: BLE001 - resolve/预检/传输/md5 失败：候选失败留痕
            return None, str(exc)[:300], ""
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        # 阶段4 机器验收（staging 上，无 LLM）：未过门槛文件永不进 raw/
        result = accept_pdf(staged.path, min_pages=self.min_pages, min_size=self.min_size_bytes)
        if not result.accepted:
            staged.path.unlink(missing_ok=True)
            return None, "机器验收拒绝：" + "；".join(result.reasons) + self._soft_signal_note(result), ""
        # 阶段4.5 内容校验（REQ-019, QED-066）：PDF 首页文本 vs 登记标题（软信号，不拒绝）
        content_note = ""
        if expected_titles:
            content_check = verify_content(staged.path, expected_titles)
            if content_check.passed:
                content_note = f"；内容校验 score={content_check.score:.2f}"
            else:
                content_note = f"；内容校验警告 score={content_check.score:.2f}（标题不匹配）"
                logger.info("内容校验警告（%s）：%s", candidate.title, content_check.message)
        record = service.resources.promote_staged(
            staged, candidate, kind=kind,
            destination_dir=destination_dir,
        )
        return record, "", content_note

    # ---------------- 内部 ----------------

    def _destination_dir(self, book) -> Path:
        """成品桶：refs 反查归属课程 → raw/<domain_id>/<course_id>/；反查不到 → 领域通用桶。

        QED-060：`domain_id` 取书籍真实领域（`QtBook.domain_id`），不得回落默认 `math`；
        为空时才用 `DEFAULT_DOMAIN_ID` 兜底。
        QED-068 B-7/⑤′：论文强制领域通用桶 + 年层 `papers/<year>/`（与 `PaperService.download`
        同目录），课程落位只是逻辑分组不改物理路径，且**没有**默认桶回落——领域缺失即拒绝落盘。
        """
        domain_id = (book.domain_id or "").strip()
        if (book.kind or "") == BookKind.PAPER.value:
            if not domain_id:
                raise ValueError(f"论文落盘需要领域（论文没有默认桶）：{book.book_id}")
            return (
                raw_general_dir(self.data_root, domain_id=domain_id)
                / "papers" / (str(book.year) if book.year else "unknown")
            )
        bucket = domain_id or DEFAULT_DOMAIN_ID
        course_id = self.repo.first_course_for_book(book.book_id)
        if course_id:
            return raw_course_dir(self.data_root, course_id, domain_id=bucket)
        return raw_general_dir(self.data_root, domain_id=bucket)

    @staticmethod
    def _guidance(candidate: Candidate) -> dict:
        return {
            "provider": candidate.provider,
            "title": candidate.title,
            "links": [{"label": link.label, "url": link.url, "kind": link.kind} for link in candidate.links],
        }

    @staticmethod
    def _soft_signal_note(result) -> str:
        if result.text_chars < 0:
            return "；文本层无法评估"
        if result.text_chars == 0:
            return "；无文本层（扫描版/空白页，软信号不拒绝）"
        return ""

    @staticmethod
    def _prescreen_note(state: _RoundState) -> str:
        if not state.prescreen_rejects:
            return ""
        return f"预筛失配 {len(state.prescreen_rejects)} 项：" + "；".join(state.prescreen_rejects[:5])

    @staticmethod
    def _failure_message(state: _RoundState) -> str:
        lines = [f"全部自动候选失败，已转人工处理（queries={state.queries_used}）。"]
        for note in state.notices:
            lines.append(f"- {note}")
        for attempt in state.attempts:
            lines.append(f"- [{attempt['provider']}] {attempt['title']}: {attempt['note']}")
        if state.prescreen_rejects:
            lines.append("预筛失配（未耗 LLM，未下载）：")
            lines.extend(f"- {item}" for item in state.prescreen_rejects)
        for name, error in state.provider_failures:
            lines.append(f"- 来源搜索失败 {name}: {error}")
        if state.guidance:
            lines.append("人工下载指引：")
            for item in state.guidance:
                links = ", ".join(link["url"] for link in item["links"])
                lines.append(f"- [{item['provider']}] {item['title']}: {links}")
        return "\n".join(lines)


class _RoundState:
    """单次书级 fetch 的跨轮聚合状态（attempt/留痕/去重跨硬编码轮与 LLM 变体轮共享）。"""

    def __init__(self, *, book_id: str):
        self.book_id = book_id
        self.queries_used: list[str] = []
        self.seen: set[tuple[str, str, str]] = set()
        self.attempts: list[dict] = []
        self.guidance: list[dict] = []
        self.prescreen_rejects: list[str] = []
        self.provider_failures: list[tuple[str, str]] = []
        self.notices: list[str] = []  # LLM 兜底链路说明（变体不可用等），进失败消息与留痕
