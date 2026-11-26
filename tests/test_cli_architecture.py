from pathlib import Path
from types import SimpleNamespace

from qed_tracker.application.books import RankedCandidate
from qed_tracker.cli import build_parser, main
from qed_tracker.models import Candidate


def test_cli_exposes_focused_commands():
    parser = build_parser()
    assert parser.parse_args(["books", "get", "Topology"]).books_command == "get"
    assert parser.parse_args(["papers", "get", "2401.00001"]).papers_command == "get"
    recommend = parser.parse_args(
        ["papers", "recommend", "RAG", "--domain", "math-advanced", "--recipe", "frontier", "--top", "5"]
    )
    assert recommend.papers_command == "recommend" and recommend.top == 5
    assert (recommend.domain, recommend.recipe) == ("math-advanced", "frontier")
    assert recommend.years_limit is None
    assert parser.parse_args(["papers", "recommend", "RAG", "--years-limit", "0"]).years_limit == 0
    selection = parser.parse_args(
        ["papers", "selections", "adopt", "sel-20260730T000000Z-12345678", "--pick", "1",
         "--domain", "math-advanced"]
    )
    assert selection.selections_command == "adopt" and selection.pick == [1]
    assert selection.domain == "math-advanced" and selection.course == ""
    assert parser.parse_args(["catalog", "show", "math-qe"]).catalog_command == "show"
    assert parser.parse_args(["axiom", "push", "mathanalysis-b01", "--parse"]).book_id == "mathanalysis-b01"


def test_removed_cli_commands_are_not_exposed():
    parser = build_parser()
    for argv in (
        ["books", "search", "Topology"],
        ["inventory", "export"],
        # QED-071 B 轮：D11 冻结目录批处理、D16 岛 scan 批量登记、D15 裸路径/sha 岛查通道
        ["catalog", "run", "math-qe", "--download"],
        ["inventory", "scan", "."],
        ["inventory", "list", "--kind", "book"],
        # QED-068 B 步：论文直写落盘面退役——采纳只产 kind=paper 书行，下载唯一路径是 books fetch
        ["papers", "selections", "download", "sel-20260730T000000Z-12345678", "--pick", "1"],
    ):
        try:
            parser.parse_args(argv)
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError(f"removed command still accepted: {argv}")


def test_books_get_previews_without_pick_and_downloads_with_pick(monkeypatch, tmp_path, capsys):
    services = []

    class FakeBookService:
        failures = []

        def __init__(self):
            self.candidate = Candidate("open", "1", "Open Textbook", download_url="https://example.test/book.pdf")
            self.downloaded = []
            self.closed = False

        def search(self, query, *, limit=10):
            return [RankedCandidate(self.candidate)]

        def download(self, candidate, *, kind):
            self.downloaded.append((candidate, kind))
            return SimpleNamespace(to_dict=lambda: {"resource_id": "sha256:test"})

        def close(self):
            self.closed = True

    def factory(settings, names=None):
        service = FakeBookService()
        services.append(service)
        return service

    monkeypatch.setattr("qed_tracker.cli._book_service", factory)

    assert main(["--data-root", str(tmp_path), "books", "get", "Topology"]) == 0
    assert "Open Textbook" in capsys.readouterr().out
    assert services[0].downloaded == []
    assert services[0].closed

    assert main(["--data-root", str(tmp_path), "books", "get", "Topology", "--pick", "1"]) == 0
    assert services[1].downloaded[0][0].title == "Open Textbook"
    assert services[1].closed


def test_cli_catalog_and_config_are_usable(tmp_path, capsys):
    assert main(["--data-root", str(tmp_path), "catalog", "list"]) == 0
    assert "math-qe" in capsys.readouterr().out
    assert main(["--data-root", str(tmp_path), "config", "show"]) == 0
    assert "data_root" in capsys.readouterr().out
    assert main(["papers", "profiles", "list"]) == 0
    assert "llm-engineering" in capsys.readouterr().out


def test_axiom_page_range_requires_parse(tmp_path, capsys):
    result = main(["--data-root", str(tmp_path), "axiom", "push", "mathanalysis-b01", "--page-start", "2"])
    assert result == 5
    assert "只能与 --parse" in capsys.readouterr().err


def test_serve_runs_uvicorn_with_created_app(monkeypatch, tmp_path):
    captured = {}
    retrieval_clients = []

    class FakeRetrievalClient:
        def __init__(self, *, gateway_url):
            retrieval_clients.append(gateway_url)

    def create_app(settings, **kwargs):
        captured.update({"settings": settings, "create_kwargs": kwargs})
        return fake_app

    monkeypatch.setattr("qed_tracker.cli._load_root_env", lambda start: None)
    monkeypatch.setattr("qed_tracker.cli.ensure_schema", lambda engine: None)
    monkeypatch.setattr("qed_tracker.cli._configure_serve_logging", lambda log_dir: None)
    monkeypatch.setattr("qed_tracker.providers.definition_retrieval.DefinitionRetrievalClient", FakeRetrievalClient)
    fake_app = object()
    monkeypatch.setattr("qed_tracker.api.main.create_app", create_app)
    monkeypatch.setattr("qed_tracker.cli.uvicorn.run", lambda app, **kwargs: captured.update({"app": app} | kwargs))
    assert main(["--data-root", str(tmp_path), "serve", "--port", "8901"]) == 0
    assert captured["app"] is fake_app
    assert captured["host"] == "127.0.0.1"
    assert captured["port"] == 8901
    factory = captured["create_kwargs"]["definition_retrieval_factory"]
    assert callable(factory)
    assert retrieval_clients == []
    factory()
    assert retrieval_clients == [captured["settings"].llm_gateway_url]


def test_serve_continues_when_database_migration_fails(monkeypatch, tmp_path, capsys):
    def boom(engine):
        raise RuntimeError("MySQL 不可用")

    monkeypatch.setattr("qed_tracker.cli._load_root_env", lambda start: None)
    monkeypatch.setattr("qed_tracker.cli.ensure_schema", boom)
    monkeypatch.setattr("qed_tracker.cli._configure_serve_logging", lambda log_dir: None)
    monkeypatch.setattr("qed_tracker.api.main.create_app", lambda settings, **kwargs: object())
    monkeypatch.setattr("qed_tracker.cli.uvicorn.run", lambda app, **kwargs: None)
    assert main(["--data-root", str(tmp_path), "serve", "--port", "8901"]) == 0
    assert "MySQL" in capsys.readouterr().err


def test_db_backed_commands_inject_root_env(monkeypatch, tmp_path):
    """mainline 依赖 qed 库，与 serve 一样必须注入根 .env（QED-031 任务 7 疏漏）。

    QED-037 后 config.py 也自动读 .env，故 chdir 到 tmp 隔离本机真实 .env，
    断言聚焦 cli._load_root_env 的调用点（mainline 注入；config 不注入）。
    """
    monkeypatch.chdir(tmp_path)
    calls = []
    monkeypatch.setattr("qed_tracker.cli._load_root_env", lambda start: calls.append(start) or None)
    assert main(["--data-root", str(tmp_path), "mainline", "list", "--course", "01_math_analysis"]) == 2
    assert main(["--data-root", str(tmp_path), "config", "show"]) == 0
    assert len(calls) == 1  # mainline 注入；config 不注入


def test_configure_serve_logging_writes_to_logs_dir(tmp_path):
    """serve 日志落盘传入 log_dir（生产为仓库根 logs/），root 挂 FileHandler 后幂等跳过。"""
    import logging

    from qed_tracker.cli import _configure_serve_logging

    root = logging.getLogger()
    original_handlers = list(root.handlers)
    try:
        root.handlers.clear()  # 隔离其他测试已挂的 handler，防止幂等跳过
        _configure_serve_logging(tmp_path)
        log_file = tmp_path / "qed-tracker.log"
        assert log_file.exists()
        logging.getLogger().info("serve-log-probe")
        assert "serve-log-probe" in log_file.read_text(encoding="utf-8")
        # 幂等：再次调用不重复挂 handler
        before = len(logging.getLogger().handlers)
        _configure_serve_logging(tmp_path)
        assert len(logging.getLogger().handlers) == before
    finally:
        root.handlers[:] = original_handlers


def test_serve_loads_root_env_into_environment(monkeypatch, tmp_path):
    """serve 独立启动时自动注入根 .env 的 QED_* 与密钥（不覆盖已显式设置的环境变量）。"""
    import os as os_module

    from qed_tracker import cli as cli_module

    monkeypatch.delenv("QED_DB_PASSWORD", raising=False)
    (tmp_path / ".env").write_text(
        "QED_DB_PASSWORD=secret123\nQWEN_API_KEY=sk-env\nQED_DB_NAME=qed_test        # qed\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("QWEN_API_KEY", "explicit")
    try:
        assert cli_module._load_root_env(tmp_path) == tmp_path / ".env"
        assert os_module.environ["QED_DB_PASSWORD"] == "secret123"
        # 内联注释剥离：库名不带 ` # qed`（QED-053/ADR 0006 排障）
        assert os_module.environ["QED_DB_NAME"] == "qed_test"
    finally:
        os_module.environ.pop("QED_DB_PASSWORD", None)
        os_module.environ.pop("QED_DB_NAME", None)
    assert os_module.environ["QWEN_API_KEY"] == "explicit"  # 已有值不被覆盖

    # main(serve) 以 cwd 为查找起点调用 _load_root_env
    seen = []
    monkeypatch.setattr("qed_tracker.cli._load_root_env", lambda start: seen.append(start) or None)
    monkeypatch.setattr("qed_tracker.cli.ensure_schema", lambda engine: None)
    monkeypatch.setattr("qed_tracker.cli._configure_serve_logging", lambda log_dir: None)
    monkeypatch.setattr("qed_tracker.api.main.create_app", lambda settings, **kwargs: object())
    monkeypatch.setattr("qed_tracker.cli.uvicorn.run", lambda app, **kwargs: None)
    assert main(["--data-root", str(tmp_path), "serve"]) == 0
    assert seen == [Path.cwd()]
    os_module.environ.pop("QED_DB_PASSWORD", None)  # 清理注入，避免污染其他测试


def test_production_package_has_no_removed_runtime_dependencies():
    root = Path(__file__).parents[1]
    source = "\n".join(path.read_text(encoding="utf-8") for path in (root / "src" / "qed_tracker").rglob("*.py"))
    for forbidden in ("psycopg2", "from app", "import app"):
        assert forbidden not in source.lower()
    assert not list((root / "app").rglob("*.py"))
    # scripts/ 自 QED-032（2026-08-17）起为正式生命周期脚本目录；
    # 只允许本仓库声明的脚本，新增脚本需同步本守卫（防旧布局无声明残留）。
    # apply_table_comments.py 已随 v0.1 数据库重构退役（ADR 0006：注释由 ORM comment= 建表即带）。
    # qed067_gateway_smoke.py = QED-067-1 人工冒烟件（默认测试不触网，见 code-map 登记）。
    # qed068_alter_book_kind.py = QED-068 A 步人工迁移件（qt_books 加 kind/course_id：
    # 备份→ALTER→核验，红线顺序见 docs/architecture/database-design.md；不触网）。
    # qed072a_dual_chain.py = QED-072-A A-6 双链路同 payload 对比件（默认只跑本地半程，
    # API 半程需 --allow-api 显式授权；见 docs/plans/2026-11-01-llm-chain-residuals.md）。
    assert set((root / "scripts").rglob("*.py")) == {
        root / "scripts" / "qed_tracker_service.py",
        root / "scripts" / "qed067_gateway_smoke.py",
        root / "scripts" / "qed068_alter_book_kind.py",
        root / "scripts" / "qed072a_dual_chain.py",
    }
