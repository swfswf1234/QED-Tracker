"""`qed-tracker` 统一命令行入口。"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from qed_tracker.db.knowledge_repository import KnowledgeRepository

import uvicorn

from qed_tracker import __version__
from qed_tracker.application import BookService, ResourceService
from qed_tracker.application.papers import PaperService
from qed_tracker.application.reconcile import UNRECONCILED_STATUSES, reconcile_content_identity
from qed_tracker.axiom import AxiomClient
from qed_tracker.catalog import list_catalogs, load_catalog
from qed_tracker.config import Settings, llm_api_key, load_settings
from qed_tracker.courses import Curriculum
from qed_tracker.db.schema import ensure_schema
from qed_tracker.downloader import DownloadManager, inspect_pdf
from qed_tracker.inventory import raw_general_dir
from qed_tracker.models import Availability, Candidate, ResourceKind
from qed_tracker.paper_recipes import RECIPES
from qed_tracker.profiles import list_paper_profiles, load_paper_profile
from qed_tracker.providers import ArxivProvider, create_book_providers


def _add_limit(parser: argparse.ArgumentParser, default: int = 10) -> None:
    parser.add_argument("--limit", type=int, default=default, help="每个来源的最大结果数")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qed-tracker", description="教材、习题集与 arXiv 论文下载工具")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--data-root", type=Path, help="覆盖数据根目录")
    parser.add_argument("--proxy", help="覆盖 HTTP 代理")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    commands = parser.add_subparsers(dest="command", required=True)

    books = commands.add_parser("books", help="教材和习题集")
    books_commands = books.add_subparsers(dest="books_command", required=True)
    books_get = books_commands.add_parser("get", help="搜索，并在显式选择时下载")
    books_get.add_argument("query")
    books_get.add_argument("--source", action="append", dest="sources")
    books_get.add_argument("--pick", type=int, help="直接选择搜索结果序号")
    books_get.add_argument("--kind", choices=["book", "exercise"], default="book")
    _add_limit(books_get)
    books_url = books_commands.add_parser("fetch-url", help="从明确的 PDF URL 下载")
    books_url.add_argument("url")
    books_url.add_argument("--title", required=True)
    books_url.add_argument("--author", action="append", default=[])
    books_url.add_argument("--language", default="")
    books_url.add_argument("--kind", choices=["book", "exercise"], default="book")
    books_import = books_commands.add_parser(
        "import", help="手动导入本地 PDF（外部路径 → 校验 → 拷入数据根 → mark_owned 登记）"
    )
    books_import.add_argument("book_id", help="书籍标识（qt_books.book_id）")
    books_import.add_argument("file_path", type=Path, help="本地 PDF 路径（可在数据根外）")
    books_import.add_argument("--target", dest="target_path", default="",
                              help="期望落盘相对路径（raw/<domain>/<course>/<书名>.pdf，自动补 _<sha8>）")
    books_import.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    books_fetch = books_commands.add_parser(
        "fetch", help="书级自动取书（经 8901 五阶段编排：检索→确认→下载→验收→登记）"
    )
    books_fetch.add_argument("book_id", help="书籍标识（qt_books.book_id）")
    books_fetch.add_argument("--timeout", type=float, default=1800.0, help="任务轮询超时秒数（默认 1800）")
    books_fetch.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")

    papers = commands.add_parser("papers", help="arXiv 论文")
    paper_commands = papers.add_subparsers(dest="papers_command", required=True)
    paper_search = paper_commands.add_parser("search", help="按关键词、分类或作者搜索")
    paper_search.add_argument("query", nargs="?", default="")
    paper_search.add_argument("--category", default="")
    paper_search.add_argument("--author", default="")
    paper_search.add_argument("--download", type=int, action="append", default=[], metavar="INDEX")
    paper_search.add_argument("--domain", default="", help="落盘领域桶（论文无默认桶，必填且须为已存在领域，raw/<domain>/_general/papers/）")
    _add_limit(paper_search)
    paper_get = paper_commands.add_parser("get", help="按 arXiv ID 或 URL 下载")
    paper_get.add_argument("identifiers", nargs="+")
    paper_get.add_argument("--domain", default="", help="落盘领域桶（论文无默认桶，必填且须为已存在领域，raw/<domain>/_general/papers/）")
    paper_recommend = paper_commands.add_parser(
        "recommend", help="领域级论文探索（经 8901 后台任务：配方规划→检索→评分→选择报告）"
    )
    paper_recommend.add_argument("goal", nargs="?", default="", help="本次临时研究目标")
    paper_recommend.add_argument(
        "--domain", default="", help="探索领域（必填，须为 qed_domain 已登记领域；论文没有默认桶）"
    )
    paper_recommend.add_argument(
        "--recipe", choices=sorted(RECIPES), default="frontier",
        help="探索配方：frontier=近年前沿 / core=核心文献（年窗与数量随配方）",
    )
    paper_recommend.add_argument(
        "--category", action="append", dest="categories", default=[],
        help="显式 arXiv 分类（领域名/描述映射不到分类时必填，可重复）",
    )
    paper_recommend.add_argument("--top", type=int, default=None, help="最多推荐数量（缺省按配方）")
    paper_recommend.add_argument(
        "--years-limit", type=int, default=None, help="只看近 N 年（0=不限；缺省按配方）"
    )
    paper_recommend.add_argument("--limit", type=int, default=None, help="每组检索抓取量（缺省按配方）")
    paper_recommend.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    paper_recommend.add_argument("--timeout", type=float, default=900.0, help="任务轮询超时秒数（默认 900）")
    paper_profiles = paper_commands.add_parser("profiles", help="查看论文目标档案")
    paper_profile_commands = paper_profiles.add_subparsers(dest="profiles_command", required=True)
    paper_profile_commands.add_parser("list", help="列出内置档案")
    paper_profile_show = paper_profile_commands.add_parser("show", help="显示档案")
    paper_profile_show.add_argument("profile")
    paper_selections = paper_commands.add_parser("selections", help="查看选择报告或按报告逐条落位采纳")
    paper_selection_commands = paper_selections.add_subparsers(dest="selections_command", required=True)
    paper_selection_list = paper_selection_commands.add_parser("list", help="列出选择报告（经 8901）")
    paper_selection_list.add_argument("--domain", default="", help="按探索领域过滤")
    paper_selection_list.add_argument("--recipe", choices=sorted(RECIPES), default="", help="按配方过滤")
    paper_selection_list.add_argument("--limit", type=int, default=0, help="最多返回条数（0=全量）")
    paper_selection_list.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    paper_selection_show = paper_selection_commands.add_parser("show", help="显示选择报告（经 8901）")
    paper_selection_show.add_argument("selection_id")
    paper_selection_show.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    # QED-068 B 步：`selections download`（论文直写落盘面）退役——采纳只产书行，
    # 下载唯一路径是 `books fetch <book_id>`（裁决 5＝不自动链式下载）。
    paper_selection_adopt = paper_selection_commands.add_parser(
        "adopt", help="把报告中的推荐逐条落位为 kind=paper 书行（不触发下载）"
    )
    paper_selection_adopt.add_argument("selection_id")
    paper_selection_adopt.add_argument("--pick", type=int, action="append", required=True, help="推荐序号（可重复）")
    paper_selection_adopt.add_argument(
        "--domain", default="", help="落位领域（必填，须为 qed_domain 已登记领域）"
    )
    paper_selection_adopt.add_argument(
        "--course", default="", help="落位课程（留空=领域级；课程只是逻辑分组，不改物理目录）"
    )
    paper_selection_adopt.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    paper_selection_adopt.add_argument("--timeout", type=float, default=600.0, help="任务轮询超时秒数（默认 600）")

    catalog = commands.add_parser("catalog", help="冻结下载目录（只读查看，历史资料）")
    catalog_commands = catalog.add_subparsers(dest="catalog_command", required=True)
    catalog_commands.add_parser("list", help="列出内置目录")
    catalog_show = catalog_commands.add_parser("show", help="显示目录目标")
    catalog_show.add_argument("catalog_id")
    # QED-071 D11（2026-09-26）：`catalog run` 冻结目录批处理退役——自动取书唯一正源
    # 是 qt_books 驱动的五阶段编排（mainline download / books fetch）。

    inventory = commands.add_parser("inventory", help="DB 书目视图与内容身份校验")
    inventory_commands = inventory.add_subparsers(dest="inventory_command", required=True)
    # QED-071 D16（2026-09-26）：`inventory scan`（原地批量登记）删除——批量回填走
    # reconcile；`inventory list` 改读 qt_books（--kind 参数随之删除）。
    inventory_commands.add_parser("list", help="列出 DB 书目（qt_books：book_id/title/holding/file_path/sha8）")
    inventory_commands.add_parser("verify", help="重算磁盘文件并比对 qt_books 内容身份三列")
    inventory_commands.add_parser(
        "reconcile", help="磁盘重算内容身份并回填/对账 qt_books 三列（QED-071 B 轮，需数据库）"
    )

    axiom = commands.add_parser("axiom", help="交付给 Axiom-Flow")
    axiom_commands = axiom.add_subparsers(dest="axiom_command", required=True)
    axiom_push = axiom_commands.add_parser("push", help="显式上传一本已登记书（仅 book_id，D15）")
    axiom_push.add_argument("book_id", help="书籍标识（qt_books.book_id，holding=owned 且文件在位）")
    axiom_push.add_argument("--url", dest="axiom_url")
    axiom_push.add_argument("--parse", action="store_true")
    axiom_push.add_argument("--page-start", type=int)
    axiom_push.add_argument("--page-end", type=int)

    config = commands.add_parser("config", help="生效配置")
    config_commands = config.add_subparsers(dest="config_command", required=True)
    config_commands.add_parser("show", help="显示生效配置")

    courses = commands.add_parser("courses", help="学科课程体系")
    courses_commands = courses.add_subparsers(dest="courses_command", required=True)
    courses_commands.add_parser("list", help="列出学科课程体系")
    courses_show = courses_commands.add_parser("show", help="查看单门课（含前置/关联目标）")
    courses_show.add_argument("course_id")

    domains = commands.add_parser("domains", help="领域知识导入与 LLM 探索")
    domains_commands = domains.add_subparsers(dest="domains_command", required=True)
    domains_import = domains_commands.add_parser("import", help="导入领域标准答案 JSON（docs/knowledge/<domain>.json）")
    domains_import.add_argument("path", type=Path, help="领域 JSON 文件路径")
    domains_import.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    domains_explore = domains_commands.add_parser(
        "explore",
        help="LLM 领域探索（经 8901 dry-run 同步执行；不写库，唯一痕迹是 qed_llm_calls 日志）",
    )
    domains_explore.add_argument("name", help="领域名称（如 高等数学）")
    domains_explore.add_argument("--scope", default="", help="范围提示（缺省用内置范围说明）")
    domains_explore.add_argument("--mode", default="direct", choices=["direct", "text", "doc"],
                                 help="参考输入模式（direct/text/doc）")
    domains_explore.add_argument("--ref-text", default="", help="参考文本（mode=text 必填，超长截断）")
    domains_explore.add_argument("--ref-doc", dest="ref_doc_path", default="",
                                 help="参考文档路径（mode=doc 必填，UTF-8 文本）")
    domains_explore.add_argument("--confirm-name", dest="confirm_name", default="",
                                 help="人工确认的规范领域名（跳过名称确认，贯穿后续步骤）")
    domains_explore.add_argument("--timeout", type=float, default=600.0,
                                 help="同步探索超时秒数（默认 600；两步管线真实耗时约 1~3 分钟）")
    domains_explore.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    domains_confirm = domains_commands.add_parser(
        "confirm",
        help="确认领域知识：读取暂存文件 → 覆盖写入数据库",
    )
    domains_confirm.add_argument("domain_id", help="领域 ID（如 math-advanced）")
    domains_confirm.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")

    knowledge = commands.add_parser("knowledge", help="课程知识手动导入")
    knowledge_commands = knowledge.add_subparsers(dest="knowledge_command", required=True)
    knowledge_import = knowledge_commands.add_parser(
        "import",
        help="导入课程标准答案 JSON（docs/knowledge/<domain>/<course>.json）→ 导入即确认+建候选册",
    )
    knowledge_import.add_argument("path", type=Path, help="课程 JSON 文件路径")
    knowledge_import.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")

    mainline = commands.add_parser("mainline", help="主链路教材条目（课程梳理→下载→验收）")
    mainline_commands = mainline.add_subparsers(dest="mainline_command", required=True)
    mainline_list = mainline_commands.add_parser("list", help="列出课程教材条目")
    mainline_list.add_argument("--course", required=True)
    mainline_new = mainline_commands.add_parser("new", help="新建条目（LLM 预填评价）")
    mainline_new.add_argument("--course", required=True)
    mainline_new.add_argument("--title", required=True)
    mainline_new.add_argument("--author", action="append", default=[])
    mainline_new.add_argument(
        "--set-no", default="",
        help="套标记（1~4 中文套 / en 英文对照套）：有值时 name 按「教程{set_no}：书名（作者）」规范生成",
    )
    mainline_review = mainline_commands.add_parser("review", help="人工评审定稿（draft → confirmed）")
    mainline_review.add_argument("knowledge_id")
    mainline_download = mainline_commands.add_parser(
        "download", help="教程级取书（经 8901 五阶段编排：检索→确认→下载→验收→登记）"
    )
    mainline_download.add_argument("knowledge_id")
    mainline_download.add_argument(
        "--include-parallel", action="store_true", help="显式纳入 parallel_ref 平行读物（默认仅教材+习题集）"
    )
    mainline_download.add_argument("--timeout", type=float, default=1800.0, help="任务轮询超时秒数（默认 1800）")
    mainline_download.add_argument("--url", dest="tracker_url", help="覆盖 8901 地址（默认取配置 tracker_url）")
    mainline_verify = mainline_commands.add_parser("verify", help="只读复核已登记书籍（inspect_pdf 重算比对）")
    mainline_verify.add_argument("knowledge_id")
    mainline_verify.add_argument("--book", help="指定书籍 book_id（缺省复核该教程全部 owned 书籍）")
    mainline_commands.add_parser("channels", help="渠道有效性汇总")

    serve = commands.add_parser("serve", help="启动工作台 API 服务（8901）")
    serve.add_argument("--host", default="127.0.0.1", help="监听地址")
    serve.add_argument("--port", type=int, default=None, help="监听端口（默认取配置 port）")
    return parser


def _settings(args) -> Settings:
    return load_settings(data_root=args.data_root, proxy=args.proxy)


def _curriculum_repository(settings: Settings) -> KnowledgeRepository | None:
    if not settings.db_configured:
        return None
    from qed_tracker.db.engine import create_engine_for, session_factory
    from qed_tracker.db.knowledge_repository import KnowledgeRepository

    engine = create_engine_for(settings)
    return KnowledgeRepository(session_factory(engine))


def _print(value, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    else:
        print(value)


def _candidate_dict(candidate: Candidate) -> dict:
    value = asdict(candidate)
    value["availability"] = candidate.availability.value
    value["authors"] = list(candidate.authors)
    return value


def _display_candidates(candidates: list[Candidate]) -> None:
    for index, item in enumerate(candidates, 1):
        authors = ", ".join(item.authors) or "-"
        print(f"[{index}] [{item.provider}] [{item.availability.value}] {item.title}")
        print(f"    {authors} | {item.language or '-'} | {item.year or '-'}")


def _book_service(settings: Settings, names: tuple[str, ...] | None = None) -> BookService:
    providers = create_book_providers(
        names or settings.sources,
        proxy=settings.proxy,
        timeout=settings.timeout_seconds,
        tls_verify=settings.tls_verify,
    )
    downloader = DownloadManager(
        proxy=settings.proxy, timeout=settings.timeout_seconds, retries=settings.retries,
        tls_verify=settings.tls_verify, max_bytes=settings.max_download_bytes,
    )
    # B 轮（M4）：教材下载去重走 qt_books；DB 未配置时搜索仍可用，下载显式报错。
    return BookService(providers, ResourceService(settings.data_root, downloader, books=_curriculum_repository(settings)))


def _books_import(args, settings: Settings) -> int:
    """手动下载导入：外部 PDF → 经 8901 POST /books/{id}/import 登记（D3/D4；无离线直连）。"""
    import httpx

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")
    payload: dict = {"file_path": str(args.file_path)}
    if getattr(args, "target_path", ""):
        payload["target_path"] = args.target_path
    try:
        response = httpx.post(f"{base_url}/api/v1/books/{args.book_id}/import", json=payload, timeout=120.0)
    except httpx.HTTPError as exc:
        _print({"error": f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve"}, True) if args.json else print(
            f"ERROR: 8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve", file=sys.stderr
        )
        return 6
    if response.status_code >= 400:
        detail = response.json().get("detail", response.text)
        _print({"error": detail}, True) if args.json else print(f"ERROR: {detail}", file=sys.stderr)
        return 2
    _print(response.json(), args.json)
    return 0


def _paper_domain_checker(books: KnowledgeRepository) -> Callable[[str], bool]:
    """F9 裁定（2026-10-01）：论文落盘领域必须已在 qed_domain 登记，未登记即拒绝落盘。"""
    return lambda domain_id: books.get_domain(domain_id) is not None


def _paper_service(settings: Settings) -> PaperService:
    provider = ArxivProvider(retries=settings.retries)
    manager = DownloadManager(
        proxy=settings.proxy,
        timeout=max(settings.timeout_seconds, 120),
        retries=settings.retries,
        tls_verify=settings.tls_verify,
        max_bytes=settings.max_download_bytes,
    )
    resources = ResourceService(settings.data_root, manager)
    # QED-068 A 步（F3）：配置了数据库就必须把真实 session_factory 交给 PaperService，
    # 否则选择报告落 in-memory SQLite、进程退出即丢（qt_selections 恒空）。
    # B 步起 CLI 不再本地跑推荐（`papers recommend` 转 8901），故不建顾问。
    engine = None
    factory = None
    domain_exists: Callable[[str], bool] | None = None
    if settings.db_configured:
        from qed_tracker.db.engine import create_engine_for, session_factory
        from qed_tracker.db.knowledge_repository import KnowledgeRepository

        engine = create_engine_for(settings)
        factory = session_factory(engine)
        domain_exists = _paper_domain_checker(KnowledgeRepository(factory))
    return PaperService(
        provider,
        resources,
        session_factory=factory,
        db_engine=engine,
        domain_exists=domain_exists,
    )


def _display_selection(report: dict) -> None:
    print(f"Selection: {report['selection_id']} | {report['status']}")
    for item in report.get("assessments", []):
        candidate = item["candidate"]
        assessment = item["assessment"]
        marker = "RECOMMEND" if item.get("recommended") else "REVIEW"
        print(f"[{item['rank']}] [{marker}] [{item['score']}] {candidate['title']}")
        print(f"    {candidate['identifiers'].get('arxiv', '-')} | {assessment['reason']}")


def _books(args, settings: Settings) -> int:
    if args.books_command == "import":
        return _books_import(args, settings)
    if args.books_command == "fetch":
        return _books_fetch(args, settings)
    if args.books_command == "fetch-url":
        manager = DownloadManager(
            proxy=settings.proxy,
            timeout=settings.timeout_seconds,
            retries=settings.retries,
            tls_verify=settings.tls_verify,
            max_bytes=settings.max_download_bytes,
        )
        # fetch-url 是手动通道：习题落通用桶、不占 qt_books 行（DB 登记走 books import/fetch）。
        resources = ResourceService(settings.data_root, manager)
        try:
            candidate = Candidate(
                "url", args.url, args.title, tuple(args.author), args.language, page_url=args.url, download_url=args.url
            )
            record = resources.download_candidate(
                candidate, kind=ResourceKind(args.kind), destination_dir=raw_general_dir(settings.data_root)
            )
            _print(record.to_dict(), args.json)
            return 0
        finally:
            resources.close()
    try:
        service = _book_service(settings, tuple(args.sources) if args.sources else None)
    except ValueError as exc:
        _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    try:
        ranked = service.search(args.query, limit=args.limit)
        candidates = [item.candidate for item in ranked]
        for name, error in service.failures:
            print(f"WARN {name}: {error}", file=sys.stderr)
        if not candidates:
            print("没有搜索结果", file=sys.stderr)
            return 3
        if args.pick is None:
            _print([_candidate_dict(item) for item in candidates], True) if args.json else _display_candidates(
                candidates
            )
            return 0
        pick = args.pick
        if pick < 1 or pick > len(candidates):
            print("选择序号超出范围", file=sys.stderr)
            return 2
        candidate = candidates[pick - 1]
        if candidate.availability != Availability.DOWNLOADABLE:
            print("该结果只有元数据，不能直接下载", file=sys.stderr)
            return 3
        record = service.download(candidate, kind=ResourceKind(args.kind))
        _print(record.to_dict(), args.json)
        return 0
    finally:
        service.close()


def _papers(args, settings: Settings) -> int:
    if args.papers_command == "recommend":
        return _papers_recommend(args, settings)
    if args.papers_command == "selections":
        return _papers_selections(args, settings)
    if args.papers_command == "profiles":
        try:
            if args.profiles_command == "list":
                _print(list(list_paper_profiles()), args.json)
                return 0
            profile = load_paper_profile(args.profile)
            _print(asdict(profile), True) if args.json else print(
                json.dumps(asdict(profile), ensure_ascii=False, indent=2)
            )
            return 0
        except ValueError as exc:
            _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    # F9 裁定（2026-10-01）：论文没有默认桶——单条直写通道必须显式给 --domain，否则不触发下载。
    landing = args.papers_command == "get" or (
        args.papers_command == "search" and bool(args.download)
    )
    if landing and not (getattr(args, "domain", "") or "").strip():
        print("ERROR: 论文落盘需要显式 --domain（无默认桶，且须为 qed_domain 已登记领域）", file=sys.stderr)
        return 2
    service = _paper_service(settings)
    try:
        if args.papers_command == "get":
            candidates = service.get(args.identifiers)
            picks = range(len(candidates))
        else:
            candidates = service.search(args.query, category=args.category, author=args.author, limit=args.limit)
            if args.json and not args.download:
                _print([_candidate_dict(item) for item in candidates], True)
            elif not args.download:
                _display_candidates(candidates)
            picks = [index - 1 for index in args.download]
        records = []
        for index in picks:
            if index < 0 or index >= len(candidates):
                raise ValueError(f"论文序号超出范围：{index + 1}")
            records.append(service.download(candidates[index], domain_id=args.domain))
        if records:
            _print([record.to_dict() for record in records], args.json)
        return 0 if candidates else 3
    except ValueError as exc:
        _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    finally:
        service.close()


def _paper_get_via_api(args, settings: Settings, path: str, params: dict | None = None) -> tuple[int, dict]:
    """论文读面：GET 8901 同步端点。返回 (exit_code, payload)：0 正常 / 2 请求错误 / 6 服务不可达。"""
    import httpx

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")

    def _fail(code: int, message: str) -> tuple[int, dict]:
        _print({"error": message}, True) if args.json else print(f"ERROR: {message}", file=sys.stderr)
        return code, {}

    try:
        response = httpx.get(f"{base_url}{path}", params=params or {}, timeout=30.0)
    except httpx.HTTPError as exc:
        return _fail(6, f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve")
    if response.status_code >= 400:
        return _fail(2, str(response.json().get("detail", response.text)))
    return 0, response.json()


def _papers_recommend(args, settings: Settings) -> int:
    """领域级论文探索：提交 `paper_recommend` 后台任务→轮询→读回报告展示（检索/评分在 8901）。"""
    domain_id = (args.domain or "").strip()
    if not domain_id:
        print("ERROR: papers recommend 需要 --domain（论文没有默认桶，须先登记领域）", file=sys.stderr)
        return 2
    payload: dict = {"domain_id": domain_id, "recipe": args.recipe, "goal": args.goal or "",
                     "categories": list(args.categories)}
    for key in ("top", "limit", "years_limit"):
        value = getattr(args, key, None)
        if value is not None:
            payload[key] = value
    code, result = _fetch_task_via_api(args, settings, "/api/v1/papers/recommend", payload,
                                       label="论文探索任务")
    if code != 0:
        return code
    selection_id = str(result.get("selection_id", ""))
    if not selection_id:
        print("ERROR: 任务结果缺少 selection_id", file=sys.stderr)
        return 3
    get_code, report = _paper_get_via_api(args, settings, f"/api/v1/papers/selections/{selection_id}")
    if get_code != 0:
        return get_code
    _print(report, True) if args.json else _display_selection(report)
    return 0 if report.get("status") == "ranked" else 3


def _papers_selections(args, settings: Settings) -> int:
    """选择报告读面与逐条落位采纳（全部经 8901，不再本地直调 PaperService）。"""
    if args.selections_command == "list":
        params = {"domain_id": args.domain or "", "recipe": args.recipe or "", "limit": args.limit or 0}
        code, payload = _paper_get_via_api(args, settings, "/api/v1/papers/selections", params)
        if code != 0:
            return code
        items = payload.get("selections", [])
        if args.json:
            _print(items, True)
            return 0
        if not items:
            print("（暂无选择报告）")
        for item in items:
            print(f"{item['selection_id']} | {item['status']} | 领域 {item['domain_id'] or '-'} | "
                  f"{item['recipe'] or '-'} | {item['recommendation_count']} 条推荐 | {item['created_at']}")
        return 0
    if args.selections_command == "show":
        code, report = _paper_get_via_api(args, settings, f"/api/v1/papers/selections/{args.selection_id}")
        if code != 0:
            return code
        _print(report, True) if args.json else _display_selection(report)
        return 0
    domain_id = (args.domain or "").strip()
    if not domain_id:
        print("ERROR: papers selections adopt 需要 --domain（论文没有默认桶）", file=sys.stderr)
        return 2
    picks = [{"rank": rank, "domain_id": domain_id, "course_id": (args.course or "").strip()}
             for rank in args.pick]
    code, result = _fetch_task_via_api(
        args, settings, f"/api/v1/papers/selections/{args.selection_id}/adopt", {"picks": picks},
        label="论文采纳任务",
    )
    if code != 0:
        return code
    if args.json:
        _print(result, True)
        return 0
    for entry in result.get("adopted", []):
        print(f"[{entry.get('status', '')}] rank {entry.get('rank')} {entry.get('arxiv_id', '')} "
              f"→ {entry.get('book_id', '')}{('（' + entry['reason'] + '）') if entry.get('reason') else ''}")
    print("下一步下载：qed-tracker books fetch <book_id>（采纳不自动下载）")
    return 0


def _catalog(args, settings: Settings) -> int:
    if args.catalog_command == "list":
        _print(list(list_catalogs()), args.json)
        return 0
    catalog = load_catalog(args.catalog_id)
    if args.catalog_command == "show":
        value = {
            "id": catalog.id,
            "name": catalog.name,
            "description": catalog.description,
            "status": catalog.status,
            "targets": [asdict(target) for target in catalog.targets],
        }
        _print(value, True) if args.json else print(
            "\n".join(
                f"{target.id}: {target.course_name} | {target.kind.value} | {target.title}"
                for target in catalog.targets
            )
        )
        return 0
    raise ValueError(f"未知 catalog 命令：{args.catalog_command}")


def _inventory(args, settings: Settings) -> int:
    if args.inventory_command == "reconcile":
        return _inventory_reconcile(args, settings)
    # QED-071 D16：list/verify 均读 qt_books（岛已退役）；DB 未配置时显式报错，
    # 绝不静默回退读岛（裁决 M4）。
    repo = _curriculum_repository(settings)
    if repo is None:
        message = f"数据库未配置：inventory {args.inventory_command} 需读取 qt_books"
        _print({"error": message}, True) if args.json else print(f"ERROR: {message}", file=sys.stderr)
        return 2
    if args.inventory_command == "list":
        books = repo.list_books()
        _print(
            [
                {
                    "book_id": book.book_id,
                    "title": book.title,
                    "holding": book.holding,
                    "file_path": book.file_path,
                    "sha256": book.sha256,
                }
                for book in books
            ],
            True,
        ) if args.json else print(
            "\n".join(
                f"{book.book_id} | {book.title} | {book.holding} | {book.file_path or '-'} | "
                f"{(book.sha256 or '')[:8]}"
                for book in books
            )
            or "（qt_books 为空）"
        )
        return 0
    if args.inventory_command == "verify":
        return _inventory_verify(args, settings, repo)
    raise ValueError(f"未知 inventory 命令：{args.inventory_command}")


def _inventory_verify(args, settings: Settings, repo: KnowledgeRepository) -> int:
    """QED-071 D10：verify = 磁盘 inspect_pdf 重算 vs qt_books 内容身份三列。"""
    rows = [book for book in repo.list_books() if book.file_path]
    results: list[dict] = []
    for book in rows:
        path = settings.data_root / book.file_path
        if not path.is_file():
            results.append({"book_id": book.book_id, "title": book.title, "status": "missing"})
            continue
        try:
            sha256, size, pages = inspect_pdf(path)
        except Exception as exc:
            results.append({"book_id": book.book_id, "title": book.title, "status": f"invalid: {exc}"})
            continue
        if not book.sha256:
            results.append({"book_id": book.book_id, "title": book.title, "status": "unfilled"})
            continue
        status = (
            "ok"
            if sha256 == book.sha256 and size == book.size_bytes and pages == book.page_count
            else "changed"
        )
        results.append({"book_id": book.book_id, "title": book.title, "status": status})
    _print(results, True) if args.json else print(
        "\n".join(f"[{item['status']}] {item['book_id']} {item['title']}" for item in results)
        or "（无带 file_path 的书目行）"
    )
    return 4 if any(item["status"] != "ok" for item in results) else 0


def _inventory_reconcile(args, settings: Settings) -> int:
    """QED-071 B-W2：磁盘重算内容身份并回填/对账 qt_books 三列（B-W3 校验读路径的前置输入）。"""
    repo = _curriculum_repository(settings)
    if repo is None:
        message = "数据库未配置：inventory reconcile 需 qt_books 内容身份列"
        _print({"error": message}, True) if args.json else print(f"ERROR: {message}", file=sys.stderr)
        return 2
    report = reconcile_content_identity(repo, settings.data_root)
    if args.json:
        _print(report, True)
    else:
        for item in report["items"]:
            extras = []
            if item.get("recorded_sha8"):
                extras.append(f"记录 sha8={item['recorded_sha8']}")
            if item.get("sha256"):
                extras.append(f"重算 sha8={item['sha256'][:8]}")
            if item.get("detail"):
                extras.append(item["detail"])
            suffix = f"（{'；'.join(extras)}）" if extras else ""
            print(f"[{item['status']}] {item['book_id']} {item['file_path']}{suffix}")
        summary = report["summary"]
        print(
            "对账小结：total={total} filled={filled} ok={ok} missing={missing} "
            "invalid={invalid} mismatch={mismatch} conflict={conflict} unattributed={unattributed}".format(**summary)
        )
    return 4 if any(item["status"] in UNRECONCILED_STATUSES for item in report["items"]) else 0


def _axiom(args, settings: Settings) -> int:
    if (args.page_start is not None or args.page_end is not None) and not args.parse:
        raise ValueError("--page-start/--page-end 只能与 --parse 一起使用")
    if args.page_start is not None and args.page_start < 1:
        raise ValueError("--page-start 必须大于等于 1")
    if args.page_end is not None and args.page_start is not None and args.page_end < args.page_start:
        raise ValueError("--page-end 不能小于 --page-start")
    # QED-071 D15：push 只接受 book_id（qt_books 行 + holding=owned + 文件在位）；
    # 裸路径与 sha 查岛通道已删除。上传用现场重算的内容身份，与 DB 记录不一致即拒绝。
    repo = _curriculum_repository(settings)
    if repo is None:
        message = "数据库未配置：axiom push 需读取 qt_books（仅接受 book_id）"
        _print({"error": message}, True) if args.json else print(f"ERROR: {message}", file=sys.stderr)
        return 2
    book = repo.get_book(args.book_id)
    if book is None:
        raise ValueError(f"书籍不存在：{args.book_id}")
    if book.holding != "owned" or not book.file_path:
        raise ValueError(f"仅 holding=owned 且已落盘的书可上传：{args.book_id}（当前 holding={book.holding}）")
    path = settings.data_root / book.file_path
    if not path.is_file():
        raise ValueError(f"登记文件不在位（先 inventory verify/reconcile）：{book.file_path}")
    sha256, size, pages = inspect_pdf(path)
    if book.sha256 and sha256 != book.sha256:
        raise ValueError(
            f"磁盘内容与 qt_books 记录不一致（changed），拒绝上传：{args.book_id}"
            f"（记录 sha8={book.sha256[:8]}，重算 sha8={sha256[:8]}）"
        )
    resource = ResourceService.record_from_book(book)
    resource.file = {
        "relative_path": book.file_path,
        "sha256": sha256,
        "size_bytes": size,
        "mime_type": "application/pdf",
        "page_count": pages,
    }
    client = AxiomClient(
        args.axiom_url or settings.axiom_url, timeout=max(settings.timeout_seconds, 120), tls_verify=settings.tls_verify
    )
    try:
        result = client.push(resource, settings.data_root, parse=args.parse, page_start=args.page_start, page_end=args.page_end)
        _print(result, True if args.json else False)
        return 0
    finally:
        client.close()


def _config(args, settings: Settings) -> int:
    if args.config_command == "show":
        _print(
            {
                "data_root": str(settings.data_root),
                "proxy": settings.proxy,
                "timeout_seconds": settings.timeout_seconds,
                "retries": settings.retries,
                "sources": list(settings.sources),
                "axiom_url": settings.axiom_url,
                "tls_verify": settings.tls_verify,
                "llm_model": settings.llm_model,
                "llm_base_url": settings.llm_base_url,
                "llm_timeout_seconds": settings.llm_timeout_seconds,
                "llm_call_budget": settings.llm_call_budget,
                "llm_max_tokens": settings.llm_max_tokens,
                "port": settings.port,
                "tracker_url": settings.tracker_url,
                "db_host": settings.db_host,
                "db_port": settings.db_port,
                "db_name": settings.db_name,
                "db_user": settings.db_user,
                "db_configured": settings.db_configured,
            },
            True,
        )
        return 0
    raise ValueError(f"未知 config 命令：{args.config_command}")


def _courses(args, settings: Settings) -> int:
    from qed_tracker.courses import list_courses, set_repository

    repo = _curriculum_repository(settings)
    if repo is None:
        _print({"error": "数据库未配置：课程体系读取需 qed_course 表"}, True) if args.json else print(
            "ERROR: 数据库未配置：课程体系读取需 qed_course 表", file=sys.stderr
        )
        return 2
    set_repository(repo)

    if args.courses_command == "list":
        subjects = list_courses()
        if args.json:
            _print({"subjects": list(subjects)}, True)
        else:
            for subject in subjects:
                print(subject)
        return 0
    try:
        curriculum = _load_curriculum(args.course_id)
    except ValueError as exc:
        _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        _print(
            {
                "subject": curriculum.subject,
                "name": curriculum.name,
                "description": curriculum.description,
                "stages": list(curriculum.stages),
                "courses": [asdict(c) for c in curriculum.courses],
            },
            True,
        )
    else:
        print(f"{curriculum.name}（{curriculum.subject}）：{curriculum.description}")
        for course in curriculum.courses:
            prefix = " " if course.prerequisites else "*"
            print(
                f"{prefix} {course.course_id} {course.name} [{course.stage}] 前置: {', '.join(course.prerequisites) or '-'}"
            )
    return 0


def _load_curriculum(subject_or_course_id: str) -> Curriculum:
    """按学科名或课程 ID 定位课程体系（课程 ID 需在某个学科内解析）。"""
    from qed_tracker.courses import list_courses, load_course

    try:
        return load_course(subject_or_course_id)
    except ValueError:
        for subject in list_courses():
            curriculum = load_course(subject)
            if any(course.course_id == subject_or_course_id for course in curriculum.courses):
                return curriculum
        raise ValueError(f"未知学科课程体系：{subject_or_course_id}") from None


def _domains(args, settings: Settings) -> int:
    """domains 子命令分发：import / explore / confirm。"""
    if args.domains_command == "explore":
        return _domains_explore(args, settings)
    if args.domains_command == "confirm":
        return _domains_confirm(args, settings)
    return _domains_import(args, settings)


def _domains_import(args, settings: Settings) -> int:
    """手动领域知识导入：本地校验 → 经 8901 API 写入文件暂存 → 待确认。"""
    import httpx

    from qed_tracker.application.knowledge_import import KnowledgeImportError, validate_domain

    try:
        with open(args.path, encoding="utf-8") as stream:
            data = json.load(stream)
    except OSError as exc:
        _print({"error": f"文件不可读：{args.path}（{exc}）"}, True) if args.json else print(
            f"ERROR: 文件不可读：{args.path}（{exc}）", file=sys.stderr
        )
        return 2
    except json.JSONDecodeError as exc:
        _print({"error": f"JSON 解析失败：{exc}"}, True) if args.json else print(
            f"ERROR: JSON 解析失败：{exc}", file=sys.stderr
        )
        return 2
    try:
        validate_domain(data)
    except KnowledgeImportError as exc:
        _print({"error": f"校验失败：{exc}"}, True) if args.json else print(
            f"ERROR: 校验失败：{exc}", file=sys.stderr
        )
        return 2

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")
    try:
        response = httpx.post(
            f"{base_url}/api/v1/domains/import",
            json={"domain": data},
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        _print({"error": f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve"}, True) if args.json else print(
            f"ERROR: 8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve", file=sys.stderr
        )
        return 6
    if response.status_code >= 400:
        detail = response.json().get("detail", response.text)
        _print({"error": detail}, True) if args.json else print(f"ERROR: {detail}", file=sys.stderr)
        return 2
    result = response.json()
    _print(result, args.json)
    if not args.json:
        domain_id = result.get("domain_id", "")
        print("\n  下一步：确认后写入数据库")
        print(f"  qed-tracker domains confirm {domain_id}")
    return 0


def _domains_explore(args, settings: Settings) -> int:
    """LLM 领域探索：经 8901 dry-run 端点同步执行（不写库；LLM 日志落 qed_llm_calls）。

    confirmation_required（名称需人工确认）时打印 name_check 并以退出码 2 结束，
    提示用户核对后带 --confirm-name 重跑。
    """
    import httpx

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")
    payload: dict = {
        "domain_name": args.name,
        "mode": args.mode,
        "ref_text": args.ref_text,
        "ref_doc_path": args.ref_doc_path,
        "confirm_name_override": args.confirm_name,
    }
    if args.scope.strip():
        payload["scope_hint"] = args.scope.strip()
    try:
        response = httpx.post(
            f"{base_url}/api/v1/prompt-explores/dry-run",
            json=payload,
            timeout=args.timeout,
        )
    except httpx.HTTPError as exc:
        _print({"error": f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve"}, True) if args.json else print(
            f"ERROR: 8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve", file=sys.stderr
        )
        return 6
    if response.status_code >= 400:
        detail = response.json().get("detail", response.text)
        _print({"error": detail}, True) if args.json else print(f"ERROR: {detail}", file=sys.stderr)
        return 2
    body = response.json()
    if body.get("confirmation_required"):
        if args.json:
            _print(body, True)
        else:
            name_check = body.get("name_check", {})
            print("领域名称需要人工确认：")
            print(f"  原因：{name_check.get('reason', '')}")
            suggested = name_check.get("suggested_name") or ""
            if suggested:
                print(f"  建议：{suggested}")
            print(f"  核对后带 --confirm-name \"{suggested or args.name}\" 重跑。")
        return 2
    if args.json:
        _print(body, True)
    else:
        report = body.get("report", {})
        domain = report.get("domain", {})
        courses = report.get("courses", [])
        path = report.get("path", {})
        print(f"领域：{domain.get('final_name', args.name)}（{domain.get('level', '')}）")
        print(f"课程数：{len(courses)}")
        for course in courses:
            print(f"  [{course.get('stage', '')}] {course.get('name', '')}"
                  f"（{course.get('course_id', '')}，前置：{', '.join(course.get('prerequisites', [])) or '无'}）")
        graph = path.get("graph_td", "")
        if graph:
            print("学习路径（graph TD）：")
            print(graph)
        print("调用明细：")
        for call in body.get("calls", []):
            print(f"  {call.get('step')} {call.get('template_id')} {call.get('duration_ms')}ms")
    return 0


def _domains_confirm(args, settings: Settings) -> int:
    """确认领域知识：经 8901 API 读取暂存文件 → 覆盖写入数据库。"""
    import httpx

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")
    try:
        response = httpx.post(
            f"{base_url}/api/v1/domains/{args.domain_id}/confirm",
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        _print({"error": f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve"}, True) if args.json else print(
            f"ERROR: 8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve", file=sys.stderr
        )
        return 6
    if response.status_code >= 400:
        detail = response.json().get("detail", response.text)
        _print({"error": detail}, True) if args.json else print(f"ERROR: {detail}", file=sys.stderr)
        return 2
    _print(response.json(), args.json)
    return 0


def _knowledge_import(args, settings: Settings) -> int:
    """课程标准答案导入：本地校验（数据文件版契约）→ 经 8901 A2 采纳（source=manual）→ 定稿。

    采纳（POST /courses/{id}/knowledge）即按 refs 幂等建 decided/parallel 书行并回填
    book_id；仍为 draft 的套逐套 POST /knowledge/{id}/confirm 定稿，已确认套跳过，
    重放可续。CLI 路径直达"已确认+书库就绪"。
    """
    import httpx

    from qed_tracker.application.knowledge_import import KnowledgeImportError, validate_course

    try:
        with open(args.path, encoding="utf-8") as stream:
            data = json.load(stream)
    except OSError as exc:
        _print({"error": f"文件不可读：{args.path}（{exc}）"}, True) if args.json else print(
            f"ERROR: 文件不可读：{args.path}（{exc}）", file=sys.stderr
        )
        return 2
    except json.JSONDecodeError as exc:
        _print({"error": f"JSON 解析失败：{exc}"}, True) if args.json else print(
            f"ERROR: JSON 解析失败：{exc}", file=sys.stderr
        )
        return 2
    try:
        validate_course(data)
    except KnowledgeImportError as exc:
        _print({"error": f"校验失败：{exc}"}, True) if args.json else print(
            f"ERROR: 校验失败：{exc}", file=sys.stderr
        )
        return 2

    course_id = data["course_id"]
    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")
    try:
        response = httpx.post(
            f"{base_url}/api/v1/courses/{course_id}/knowledge",
            json={"tutorials": data["tutorials"], "source": "manual"},
            timeout=30.0,
        )
    except httpx.HTTPError as exc:
        _print({"error": f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve"}, True) if args.json else print(
            f"ERROR: 8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve", file=sys.stderr
        )
        return 6
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        _print({"error": detail}, True) if args.json else print(f"ERROR: {detail}", file=sys.stderr)
        return 2

    def _post(url: str, payload: dict) -> tuple[int, dict]:
        resp = httpx.post(url, json=payload, timeout=30.0)
        try:
            body = resp.json()
        except ValueError:
            body = {"detail": resp.text}
        return resp.status_code, body

    created = response.json().get("created", [])
    confirmed = 0
    skipped_confirm = 0
    books_created = 0
    errors: list[str] = []
    for item in created:
        knowledge_id = str(item.get("knowledge_id", ""))
        set_no = str(item.get("set_no", "")).strip()
        status = str(item.get("status", ""))
        books_created += int(item.get("books_created", 0) or 0)
        if not knowledge_id:
            errors.append(f"套 {set_no or '?'}：采纳结果缺 knowledge_id")
            continue
        if status == "draft":
            code, body = _post(f"{base_url}/api/v1/knowledge/{knowledge_id}/confirm", {})
            if code >= 400:
                errors.append(f"套 {set_no} 确认失败（{code}）：{body.get('detail', body)}")
            else:
                confirmed += 1
        else:
            skipped_confirm += 1

    summary = {
        "course_id": course_id,
        "sets": len(created),
        "confirmed": confirmed,
        "confirm_skipped": skipped_confirm,
        "books_created": books_created,
        "errors": errors,
    }
    _print(summary, args.json)
    if not args.json and errors:
        for message in errors:
            print(f"WARN: {message}", file=sys.stderr)
    return 2 if errors else 0


def _llm_call_engine(settings: Settings):
    """local 模式调用记录写 qed_llm_calls 用（QED-037）：DB 未配置时返回 None 不落库。"""
    if not settings.db_configured:
        return None
    from qed_tracker.db.engine import create_engine_for

    return create_engine_for(settings)


def _mainline_advisor(*, api_key: str, model: str, base_url: str, timeout: float, call_budget: int, max_tokens: int,
                      api_select: str = "local", gateway_url: str = "", engine=None):
    from qed_tracker.main_line.advisor import MainLineAdvisor

    return MainLineAdvisor(
        api_key=api_key,
        model=model,
        base_url=base_url,
        timeout=timeout,
        call_budget=call_budget,
        max_tokens=max_tokens,
        api_select=api_select,
        gateway_url=gateway_url,
        engine=engine,
    )


def _mainline(args, settings: Settings) -> int:
    from qed_tracker.courses import set_repository
    from qed_tracker.db.knowledge_repository import InvalidTransition, KnowledgeRepository

    if args.mainline_command == "download":
        # 教程级取书经 8901 后台任务执行五阶段编排（D4：无离线直连），CLI 侧无需直连 DB。
        return _mainline_download(args, settings)

    if not settings.db_configured:
        _print({"error": "数据库未配置：主链路需 qt_knowledge/qt_books 表"}, True) if args.json else print(
            "ERROR: 数据库未配置：主链路需 qt_knowledge/qt_books 表", file=sys.stderr
        )
        return 2
    from qed_tracker.db.engine import create_engine_for, session_factory

    engine = create_engine_for(settings)
    factory = session_factory(engine)
    repo = KnowledgeRepository(factory)
    try:
        set_repository(repo)
        return _mainline_impl(args, repo, settings)
    except (KeyError, InvalidTransition, ValueError) as exc:
        _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - DB 故障兜底
        _print({"error": f"数据库错误：{exc}"}, True) if args.json else print(f"ERROR: 数据库错误：{exc}", file=sys.stderr)
        return 2
    finally:
        engine.dispose()


def _fetch_task_via_api(args, settings: Settings, submit_path: str, payload: dict, *,
                        label: str = "取书任务") -> tuple[int, dict]:
    """后台任务提交与等待（书级/教程级/论文探索与采纳共用）：POST submit_path → 轮询 GET /tasks/{id} 至终态。

    五阶段编排在服务端执行（D4：无离线直连）。返回 (exit_code, 任务 result)：
    0 = 任务 succeeded；2/3/6 = 请求错误 / 任务失败或轮询超时 / 服务不可达（错误已打印）。
    """
    import httpx

    base_url = (args.tracker_url or settings.tracker_url).rstrip("/")

    def _fail(code: int, message: str) -> tuple[int, dict]:
        _print({"error": message}, True) if args.json else print(f"ERROR: {message}", file=sys.stderr)
        return code, {}

    try:
        response = httpx.post(f"{base_url}{submit_path}", json=payload, timeout=30.0)
    except httpx.HTTPError as exc:
        return _fail(6, f"8901 服务不可达（{base_url}）：{exc}；请先启动 qed-tracker serve")
    if response.status_code >= 400:
        detail = response.json().get("detail", response.text)
        return _fail(2, str(detail))
    task_id = str(response.json().get("task_id", ""))
    if not task_id:
        return _fail(2, f"{label}提交异常：响应缺 task_id（{response.text[:200]}）")

    deadline = time.monotonic() + float(args.timeout)
    body: dict = {}
    while True:
        if time.monotonic() > deadline:
            return _fail(3, f"{label}轮询超时（{args.timeout}s）：task_id={task_id}，可稍后查询任务结果")
        try:
            poll = httpx.get(f"{base_url}/api/v1/tasks/{task_id}", timeout=30.0)
        except httpx.HTTPError as exc:
            return _fail(6, f"8901 服务不可达（{base_url}）：{exc}")
        if poll.status_code >= 400:
            detail = poll.json().get("detail", poll.text)
            return _fail(2, str(detail))
        body = poll.json()
        if body.get("status") in ("succeeded", "failed"):
            break
        time.sleep(2.0)

    if body.get("status") == "failed":
        return _fail(3, f"{label}失败：{body.get('error', '')}（task_id={task_id}）")
    return 0, body.get("result") or {}


def _books_fetch(args, settings: Settings) -> int:
    """书级取书入口：经 8901 POST /books/{id}/fetch 提交五阶段后台任务并轮询至终态。

    退出码：0 取得或已 owned / 3 任务失败 / 2 请求错误 / 6 服务不可达。
    """
    code, result = _fetch_task_via_api(args, settings, f"/api/v1/books/{args.book_id}/fetch", {})
    if code != 0:
        return code
    if args.json:
        _print(result, True)
        return 0 if result.get("ok") else 3
    if result.get("skipped"):
        print(f"[跳过] {args.book_id}（{result.get('reason', '已 owned')}）")
    else:
        print(f"取书完成：{args.book_id} → {result.get('file_path', '')}")
    return 0 if result.get("ok") else 3


def _mainline_download(args, settings: Settings) -> int:
    """教程级取书入口：经 8901 POST /knowledge/{id}/fetch 提交后台任务并轮询至终态。

    五阶段编排（检索→确认→下载→验收→登记）在服务端执行（D4：无离线直连）；
    CLI 只负责提交与等待。退出码：0 全部成功 / 2 请求错误 / 3 任务失败或部分失败
    或轮询超时 / 6 服务不可达。
    """
    code, result = _fetch_task_via_api(
        args, settings,
        f"/api/v1/knowledge/{args.knowledge_id}/fetch",
        {"include_parallel": bool(getattr(args, "include_parallel", False))},
    )
    if code != 0:
        return code
    if args.json:
        _print(result, True)
        return 0 if result.get("ok") else 3
    processed = result.get("processed", [])
    failed = [item for item in processed if not item.get("ok")]
    print(f"取书完成：{result.get('knowledge_id', args.knowledge_id)}"
          f"（成功 {len(processed) - len(failed)}，失败 {len(failed)}）")
    for item in processed:
        if not item.get("ok"):
            print(f"  [失败] {item.get('book_id')}：{item.get('error', '')}")
        elif item.get("skipped"):
            print(f"  [跳过] {item.get('book_id')}（{item.get('reason', '已 owned')}）")
        else:
            print(f"  [完成] {item.get('book_id')} → {item.get('file_path', '')}")
    return 0 if result.get("ok") else 3


def _mainline_impl(args, repo: KnowledgeRepository, settings: Settings) -> int:
    from qed_tracker.courses import load_course
    from qed_tracker.db.knowledge_repository import InvalidTransition, tutorial_name

    if args.mainline_command == "list":
        items = repo.list_knowledge(course_id=args.course)
        if args.json:
            payload = [
                {
                    "knowledge_id": item.knowledge_id,
                    "course_id": item.course_id,
                    "kind": item.kind,
                    "set_no": item.set_no,
                    "name": item.name,
                    "status": item.status,
                    "books": [
                        {"book_id": book.book_id, "title": book.title, "part": book.part,
                         "status": book.status, "download_state": book.download_state}
                        for book in repo.list_books(item.knowledge_id)
                    ],
                }
                for item in items
            ]
            _print(payload, True)
        else:
            for item in items:
                books = repo.list_books(item.knowledge_id)
                summary = "、".join(
                    f"{book.title}[{book.status}/{book.download_state}/{book.holding}]" for book in books
                ) or "-"
                print(f"{item.knowledge_id} [{item.status}] {item.name}（{item.kind} 套{item.set_no}）")
                print(f"    书籍: {summary}")
        return 0

    if args.mainline_command == "channels":
        # 域级书库全量遍历：每书聚合一次（书库化后一书可被多套 refs 引用，按教程走会重复计数）
        stats: dict[str, dict[str, int]] = {}
        for book in repo.list_books():
            for source in repo.list_sources(book.book_id):
                bucket = stats.setdefault(source.channel, {"ok": 0, "fail": 0})
                if source.ok:
                    bucket["ok"] += 1
                else:
                    bucket["fail"] += 1
        _print_channel_summary(stats, args.json)
        return 0

    if args.mainline_command == "new":
        try:
            curriculum = load_course("math")
            course = next(c for c in curriculum.courses if c.course_id == args.course)
        except (ValueError, StopIteration):
            _print({"error": f"未知课程：{args.course}"}, True) if args.json else print(
                f"ERROR: 未知课程：{args.course}", file=sys.stderr
            )
            return 2
        existing = [item for item in repo.list_knowledge(course_id=args.course) if item.name == args.title]
        if existing:
            _print({"error": f"教材条目已存在：{existing[0].knowledge_id}"}, True) if args.json else print(
                f"ERROR: 教材条目已存在：{existing[0].knowledge_id}", file=sys.stderr
            )
            return 2
        set_no = args.set_no or ""
        # QED-036：有 set_no 时 name 按「教程{set_no}：书名（作者）」规范生成；否则保持原始 title
        name = tutorial_name(set_no, args.title, args.author) if set_no else args.title
        knowledge = repo.create_knowledge(
            course_id=args.course, kind="tutorial", set_no=set_no, name=name
        )
        advisor = _mainline_advisor(
            api_key=llm_api_key(),
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout_seconds,
            call_budget=settings.llm_call_budget,
            max_tokens=settings.llm_max_tokens,
            api_select=settings.api_select,
            gateway_url=settings.llm_gateway_url,
            engine=_llm_call_engine(settings),
        )
        try:
            prefilled = advisor.prefill(
                course={"course_id": course.course_id, "name": course.name, "stage": course.stage},
                title=args.title,
                authors=list(args.author),
            )
        except ValueError as exc:
            print(f"WARN: LLM 预填失败（{exc}）；draft 已建，可在 review 时人工补简介", file=sys.stderr)
            prefilled = {}
        finally:
            advisor.close()
        _print(
            {"knowledge_id": knowledge.knowledge_id, "status": knowledge.status, "prefill": prefilled}, True
        ) if args.json else print(f"已创建条目 {knowledge.knowledge_id}（{knowledge.status}），请 review 定稿")
        if prefilled:
            evaluation = prefilled["evaluation"]
            advice = prefilled["advice"]
            print(f"LLM 预填评价：{evaluation['text']}（权威性 {evaluation['authority']}）")
            print(f"LLM 建议：{advice['download']} - {advice['reason']}")
        return 0

    if args.mainline_command == "review":
        # 定稿 = 状态迁移 draft → confirmed（refs/简介已在采纳时落行，tutorials@v5 契约）
        knowledge = repo.get_knowledge(args.knowledge_id)
        if knowledge is None:
            _print({"error": f"教程不存在：{args.knowledge_id}"}, True) if args.json else print(
                f"ERROR: 教程不存在：{args.knowledge_id}", file=sys.stderr
            )
            return 2
        try:
            updated = repo.confirm_knowledge(knowledge.knowledge_id)
        except InvalidTransition as exc:
            _print({"error": str(exc)}, True) if args.json else print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        _print(updated.to_dict(), True) if args.json else print(f"已定稿：{updated.knowledge_id} → {updated.status}")
        return 0

    if args.mainline_command == "verify":
        # 只读复核（设计裁决 6）：重算 inspect_pdf 比对 sha/size/pages，不做状态迁移。
        knowledge = repo.get_knowledge(args.knowledge_id)
        if knowledge is None:
            _print({"error": f"教程不存在：{args.knowledge_id}"}, True) if args.json else print(
                f"ERROR: 教程不存在：{args.knowledge_id}", file=sys.stderr
            )
            return 2
        books = repo.list_books(knowledge.knowledge_id)
        owned = [b for b in books if b.holding == "owned" and b.file_path]
        if args.book:
            targets = [b for b in owned if b.book_id == args.book]
            if not targets:
                _print({"error": f"书籍不存在、未登记或不属于该教程：{args.book}"}, True) if args.json else print(
                    f"ERROR: 书籍不存在、未登记或不属于该教程：{args.book}", file=sys.stderr
                )
                return 2
        else:
            targets = owned
            if not targets:
                _print({"error": "没有已登记（owned）的书籍，请先取书或人工导入"}, True) if args.json else print(
                    "ERROR: 没有已登记（owned）的书籍，请先取书或人工导入", file=sys.stderr
                )
                return 2
        from qed_tracker.downloader import inspect_pdf

        rows: list[dict] = []
        has_invalid = has_missing = has_changed = False
        for book in targets:
            path = settings.data_root / Path(book.file_path)
            entry: dict = {"book_id": book.book_id, "title": book.title, "path": str(path), "status": "ok"}
            if not path.is_file():
                entry["status"] = "missing"
                has_missing = True
            else:
                try:
                    digest, size, pages = inspect_pdf(path)
                except Exception as exc:  # noqa: BLE001 - 逐书复核兜底
                    entry["status"] = f"invalid: {exc}"
                    has_invalid = True
                else:
                    entry["sha256"] = digest
                    entry["size_bytes"] = size
                    entry["page_count"] = pages
                    fingerprint = re.search(r"_([0-9a-f]{8})$", path.stem)  # D9 内容指纹
                    if fingerprint and not digest.startswith(fingerprint.group(1)):
                        entry["status"] = "changed"
                        has_changed = True
            rows.append(entry)
        if args.json:
            _print(rows, True)
        else:
            for entry in rows:
                tail = ""
                if "sha256" in entry:
                    tail = (f" | sha256={entry['sha256'][:16]}... | {entry['size_bytes']} bytes"
                            f" | {entry['page_count']} 页")
                print(f"[{entry['status']}] {entry['book_id']} {entry['title']} | {entry['path']}{tail}")
        if has_invalid:
            return 2
        if has_missing:
            return 3
        if has_changed:
            return 4
        return 0

    print(f"ERROR: 未实现的 mainline 命令：{args.mainline_command}", file=sys.stderr)
    return 2


def _print_channel_summary(stats: dict[str, dict[str, int]], json_output: bool) -> None:
    """按渠道聚合成功/失败次数（qt_sources 运行时事实）。"""
    if json_output:
        _print({"channels": stats}, True)
    else:
        print(f"{'渠道':<20} 成功  失败")
        for name, counts in sorted(stats.items()):
            print(f"{name:<20} {counts['ok']:>3}  {counts['fail']:>3}")


def _configure_serve_logging(log_dir: Path) -> None:
    """serve 日志双通道：stderr + 仓库根 logs/qed-tracker.log（UTF-8）。

    幂等：root 已挂 FileHandler 时跳过（重复调用与 pytest 捕获 handler 均不干扰）；
    测试通过 monkeypatch 本函数隔离日志目录（不写仓库根 logs/）。
    """
    import logging

    root = logging.getLogger()
    if any(isinstance(handler, logging.FileHandler) for handler in root.handlers):
        return
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    log_dir.mkdir(parents=True, exist_ok=True)
    for handler in (logging.StreamHandler(), logging.FileHandler(log_dir / "qed-tracker.log", encoding="utf-8")):
        handler.setFormatter(formatter)
        root.addHandler(handler)


def _serve(args, settings: Settings) -> int:
    from qed_tracker.api.main import create_app
    from qed_tracker.providers.definition_retrieval import DefinitionRetrievalClient

    def definition_retrieval_factory() -> DefinitionRetrievalClient:
        return DefinitionRetrievalClient(gateway_url=settings.llm_gateway_url)

    _configure_serve_logging(Path(__file__).resolve().parents[2] / "logs")
    try:
        # 模型即 schema：启动自愈（缺表补建/改列重建/幂等），无 Alembic 迁移链（ADR 0006）。
        from qed_tracker.db.engine import create_engine_for, dispose

        engine = create_engine_for(settings)
        try:
            ensure_schema(engine)
        finally:
            dispose(engine)
    except Exception as exc:  # 数据库不可用时服务仍可启动（健康/浏览可用，任务明确报错）
        print(f"WARN 数据库 schema 自愈跳过：{exc}", file=sys.stderr)
    uvicorn.run(
        create_app(settings, definition_retrieval_factory=definition_retrieval_factory),
        host=args.host,
        port=args.port or settings.port,
        log_level="info",
        log_config=None,
    )
    return 0


def _load_root_env(start: Path) -> Path | None:
    """从 start 向上查找根 `.env`，注入 `QED_*` 与供应商密钥（已有环境变量不覆盖）。

    独立启动 `qed-tracker serve` 时补上根仓库统一配置，保持与 `qed` 注入环境一致。
    """
    env_path = next(
        (candidate / ".env" for candidate in [start, *start.parents] if (candidate / ".env").is_file()), None
    )
    if env_path is None:
        return None
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("QED_") or key in ("QWEN_API_KEY", "DEEPSEEK_API_KEY", "GLM_API_KEY"):
            # 内联注释剥离（与 config._env_file_values 一致；` #` 才截断，`abc#def` 保留）
            from qed_tracker.config import strip_inline_comment

            os.environ.setdefault(key, strip_inline_comment(value.strip()).strip('"').strip("'"))
    return env_path


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command in ("serve", "mainline"):
            # DB 系命令与 serve 一样注入根 .env（QED-031：mainline 依赖 qed 库）
            _load_root_env(Path.cwd())
        settings = _settings(args)
        handlers = {
            "books": _books,
            "papers": _papers,
            "catalog": _catalog,
            "inventory": _inventory,
            "axiom": _axiom,
            "config": _config,
            "courses": _courses,
            "domains": _domains,
            "knowledge": _knowledge_import,
            "mainline": _mainline,
            "serve": _serve,
        }
        return handlers[args.command](args, settings)
    except (ValueError, OSError, RuntimeError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
