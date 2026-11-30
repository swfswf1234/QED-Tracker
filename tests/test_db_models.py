"""五表模型（qed_domain/qed_course/qt_knowledge/qt_books/qt_sources）ORM 断言。"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from qed_tracker.db.models import (
    Base,
    BookDownloadState,
    BookKind,
    BookStatus,
    KnowledgeStatus,
    QedCourse,
    QedDomain,
    QtBook,
    QtSource,
)

# qed_domain 新增探索字段（2026-08-27 表重构）
_DOMAIN_EXPLORE_COLUMNS = {
    "level", "scope", "exploration_stage", "classic_tracks", "path_results",
}
_DOMAIN_EXPECTED_COLUMNS = {
    "domain_id", "name", "description", "level", "scope", "exploration_stage",
    "classic_tracks", "stages", "path_results", "explore_pending", "meta",
    "created_by", "updated_by", "created_at", "updated_at",
}


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory()
    engine.dispose()


def test_enums_complete() -> None:
    assert {s.value for s in KnowledgeStatus} == {"draft", "confirmed"}
    # QED-076 裁决 3：合一 status 拆为选用四态 + 下载五态两套正交枚举
    assert {s.value for s in BookStatus} == {
        "candidate", "decided", "parallel", "retired",
    }
    assert {s.value for s in BookDownloadState} == {
        "none", "downloading", "downloaded", "verified", "failed",
    }


def test_legacy_three_tables_gone() -> None:
    """替换重构：旧三表模型不再存在（qt_selections 已随 REQ-032 重建为新 schema）。"""
    tables = {t.name for t in Base.metadata.sorted_tables}
    assert "qt_downloads" not in tables
    # qt_selections 已随 REQ-032 重建为新 schema（替代 meta/selections/ JSON），不再检查缺失


def test_shared_tables_exist(session) -> None:
    tables = {t.name for t in Base.metadata.sorted_tables}
    assert {QedDomain.__tablename__, QedCourse.__tablename__} <= tables
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    domain = QedDomain(domain_id="math", name="数学", description="d", stages=["本科基础"], created_at=now, updated_at=now)
    session.add(domain)
    session.commit()
    assert session.get(QedDomain, "math") is not None


def test_qed_domain_explore_columns(session) -> None:
    """qed_domain 新增探索字段（2026-08-27 表重构）：level/scope/exploration_stage/classic_tracks/path_results。"""
    columns = {c.name for c in QedDomain.__table__.columns}
    assert _DOMAIN_EXPECTED_COLUMNS == columns
    # 新增的 5 列全部存在
    assert _DOMAIN_EXPLORE_COLUMNS <= columns


def test_qed_domain_explore_defaults(session) -> None:
    """新字段默认值：exploration_stage=未开始, classic_tracks=[], path_results=null, level/scope=''。"""
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    domain = QedDomain(
        domain_id="math", name="数学", description="d",
        stages=[], created_at=now, updated_at=now,
    )
    session.add(domain)
    session.commit()
    row = session.get(QedDomain, "math")
    assert row.exploration_stage == "未开始"
    assert row.classic_tracks == []
    assert row.path_results is None
    assert row.level == ""
    assert row.scope == ""


def test_qed_domain_stages_no_default(session) -> None:
    """stages 字段无默认值——不传 stages 时 ORM 不自动填充。"""
    col = QedDomain.__table__.c.stages
    # 无 server_default 且无 Python default
    assert col.default is None or col.default.arg is None


def test_qed_domain_explore_full_roundtrip(session) -> None:
    """完整写入+读出：探索字段写入后原样返回。"""
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    domain = QedDomain(
        domain_id="math", name="数学", description="学科介绍",
        level="本科-硕士", scope="大学以上数学专业课程",
        exploration_stage="已生成",
        classic_tracks=[{"name": "分析学", "summary": "研究连续与变化的数学"}],
        stages=["本科基础", "本科进阶"],
        path_results={"notes": "", "edges": [{"from": "a", "to": "b"}], "graph_td": "graph TD\n"},
        created_at=now, updated_at=now,
    )
    session.add(domain)
    session.commit()
    session.expire_all()
    row = session.get(QedDomain, "math")
    assert row.level == "本科-硕士"
    assert row.scope == "大学以上数学专业课程"
    assert row.exploration_stage == "已生成"
    assert row.classic_tracks == [{"name": "分析学", "summary": "研究连续与变化的数学"}]
    assert row.stages == ["本科基础", "本科进阶"]
    assert row.path_results["edges"] == [{"from": "a", "to": "b"}]


def test_qt_books_unique_constraints() -> None:
    """B 轮（QED-071）后口径：内容身份三列 + sha256 **普通**索引 ix_qt_books_sha256
    （D17：唯一键与「同内容多书 N:1 共用」冲突，放宽为索引），仅 book_id 主键。"""
    table = QtBook.__table__
    names = {c.name for c in table.constraints}
    assert "uq_qt_books_knowledge_title_part" not in names
    assert "uk_qt_books_sha256" not in names
    assert "ix_qt_books_sha256" in {idx.name for idx in table.indexes}
    assert all("sha256" not in [c.name for c in getattr(constraint, "columns", [])]
               for constraint in table.constraints)
    columns = {c.name for c in table.columns}
    assert {"sha256", "size_bytes", "page_count"} <= columns
    assert table.primary_key.columns.keys() == ["book_id"]


def test_book_kind_enum() -> None:
    """QED-076 裁决 2：资源类别枚举开放式扩展（blog/webpage 预留值，当前无写入路径）。"""
    assert {k.value for k in BookKind} == {"book", "paper", "blog", "webpage"}


def test_qt_books_paper_columns(session) -> None:
    """QED-068 A 步：kind + course_id（落位课程，空串=领域级）两列与两索引。"""
    table = QtBook.__table__
    columns = {c.name: c for c in table.columns}
    assert {"kind", "course_id"} <= set(columns)
    assert columns["kind"].nullable is False
    assert columns["kind"].default.arg == BookKind.BOOK.value
    assert columns["course_id"].nullable is False
    assert columns["course_id"].default.arg == ""
    assert {"ix_qt_books_kind", "ix_qt_books_course_id"} <= {idx.name for idx in table.indexes}

    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    book = QtBook(book_id="math-b99", title="论文默认类别", language="zh",
                  domain_id="math", created_at=now, updated_at=now)
    session.add(book)
    session.commit()
    session.expire_all()
    row = session.get(QtBook, "math-b99")
    assert row.kind == "book"
    assert row.course_id == ""
    assert row.to_dict()["kind"] == "book"
    assert row.to_dict()["course_id"] == ""


def test_qt_books_paper_row_landing(session) -> None:
    """发现论文行：kind=paper + domain_id 必填 + course_id 空串=领域级、非空=课程级落位。"""
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    session.add(QtBook(book_id="math-p01", title="领域级论文", language="en", kind="paper",
                       domain_id="math", created_at=now, updated_at=now))
    session.add(QtBook(book_id="math-p02", title="课程级论文", language="en", kind="paper",
                       domain_id="math", course_id="01_math_analysis", created_at=now, updated_at=now))
    session.commit()
    session.expire_all()
    assert session.get(QtBook, "math-p01").course_id == ""
    assert session.get(QtBook, "math-p02").course_id == "01_math_analysis"


def test_qt_sources_foreign_key_to_books() -> None:
    fk = next(fk for fk in QtSource.__table__.foreign_keys if fk.parent.name == "book_id")
    assert fk.column.table.name == "qt_books"


def test_qt_books_book_id_width_matches_source_foreign_key() -> None:
    parent = QtBook.__table__.c.book_id
    child = QtSource.__table__.c.book_id
    assert parent.type.length == child.type.length == 100


def test_qt_books_accepts_100_character_book_id(session) -> None:
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    book_id = "math-" + "b" * 95
    assert len(book_id) == 100
    session.add(QtBook(book_id=book_id, title="长标识资源", language="zh",
                       domain_id="math", created_at=now, updated_at=now))
    session.add(QtSource(source_id="src-long-book", book_id=book_id, channel="manual",
                         attempted_at=now))
    session.commit()
    session.expire_all()
    assert session.get(QtBook, book_id).book_id == book_id
    assert session.get(QtSource, "src-long-book").book_id == book_id



def test_qt_books_download_state_and_meta_columns(session) -> None:
    """QED-076 裁决 3/5：status 拆出 download_state（默认 none）+ 扩展槽 meta + domain_id 定档 64。"""
    table = QtBook.__table__
    columns = {c.name: c for c in table.columns}
    assert {"status", "download_state", "meta"} <= set(columns)
    assert columns["download_state"].default.arg == BookDownloadState.NONE.value
    assert columns["download_state"].nullable is False
    assert columns["meta"].nullable is True
    # 宽度定档（裁决 5 附带修复：qt_books.domain_id 对齐 qed_domain 64）
    assert columns["domain_id"].type.length == 64
    assert {"ix_qt_books_status", "ix_qt_books_download_state"} <= {idx.name for idx in table.indexes}

    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    book = QtBook(book_id="math-b77", title="拆列默认", language="zh",
                 domain_id="math", created_at=now, updated_at=now)
    session.add(book)
    session.commit()
    session.expire_all()
    row = session.get(QtBook, "math-b77")
    assert row.status == BookStatus.CANDIDATE.value
    assert row.download_state == BookDownloadState.NONE.value
    assert row.meta is None
    payload = row.to_dict()
    assert payload["download_state"] == "none" and "meta" in payload


def test_mysql_smoke_column_sets_match_orm_metadata() -> None:
    """真实 MySQL 冒烟的期望列集合必须与 ORM 同步，且不依赖数据库执行。"""
    source = Path(__file__).with_name("test_schema_mysql_smoke.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    expected = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id.endswith("_COLUMNS")
    }
    models = {
        "DOMAIN_COLUMNS": QedDomain,
        "COURSE_COLUMNS": QedCourse,
        "KNOWLEDGE_COLUMNS": __import__("qed_tracker.db.models", fromlist=["QtKnowledge"]).QtKnowledge,
        "BOOK_COLUMNS": QtBook,
        "SOURCE_COLUMNS": QtSource,
        "TASK_COLUMNS": __import__("qed_tracker.db.models", fromlist=["QtTask"]).QtTask,
        "SELECTION_COLUMNS": __import__("qed_tracker.db.models", fromlist=["QtSelection"]).QtSelection,
    }
    assert set(expected) == set(models)
    for name, model in models.items():
        assert expected[name] == {column.name for column in model.__table__.columns}, name


def test_model_comments_are_structural_not_task_narrative() -> None:
    """ORM 注释只描述稳定结构，不携带任务号、轮次或决策沿革。"""
    source = Path(__file__).parents[1] / "src/qed_tracker/db/models.py"
    comments = "\n".join(
        token.string
        for token in tokenize.generate_tokens(io.StringIO(source.read_text(encoding="utf-8")).readline)
        if token.type == tokenize.COMMENT
    )
    tree = ast.parse(source.read_text(encoding="utf-8"))
    docstrings = "\n".join(
        ast.get_docstring(node) or ""
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef))
    )
    column_comments = "\n".join(
        keyword.value.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        for keyword in node.keywords
        if keyword.arg == "comment" and isinstance(keyword.value, ast.Constant)
        and isinstance(keyword.value.value, str)
    )
    narrative = re.compile(r"(?:QED-\d+|REQ-\d+|ADR\s+\d+|\bD\d+\b|[BD]\s*轮)")
    assert not narrative.search(comments), narrative.search(comments)
    assert not narrative.search(docstrings), narrative.search(docstrings)
    assert not narrative.search(column_comments), narrative.search(column_comments)


# qed_course 重构断言（2026-08-27：note→description + track + exploration_stage）
_COURSE_EXPECTED_COLUMNS = {
    "course_id", "domain_id", "sort_order", "name", "aliases", "track", "stage",
    "prerequisites", "related_targets", "description", "exploration_stage",
    "explore_pending", "meta",
    "created_by", "updated_by", "created_at", "updated_at",
}


def test_qed_course_columns(session) -> None:
    """qed_course 重构后列集合：note→description + track + exploration_stage。"""
    columns = {c.name for c in QedCourse.__table__.columns}
    assert _COURSE_EXPECTED_COLUMNS == columns
    assert "note" not in columns, "note 已重命名为 description"
    assert "track" in columns
    assert "exploration_stage" in columns


def test_qed_course_defaults(session) -> None:
    """新字段默认值：exploration_stage=未开始, track='', description=''。"""
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    domain = QedDomain(domain_id="math", name="数学", description="d",
                       stages=[], created_at=now, updated_at=now)
    session.add(domain)
    course = QedCourse(
        course_id="01_math_analysis", domain_id="math", sort_order=0,
        name="数学分析", aliases=[], stage="本科基础",
        prerequisites=[], related_targets=[],
        created_at=now, updated_at=now,
    )
    session.add(course)
    session.commit()
    row = session.get(QedCourse, "01_math_analysis")
    assert row.exploration_stage == "未开始"
    assert row.track == ""
    assert row.description == ""


def test_qed_course_full_roundtrip(session) -> None:
    """完整写入+读出：重构字段写入后原样返回。"""
    now = __import__("qed_tracker.db.engine", fromlist=["utc_now"]).utc_now()
    domain = QedDomain(domain_id="math", name="数学", description="d",
                       stages=[], created_at=now, updated_at=now)
    session.add(domain)
    course = QedCourse(
        course_id="01_math_analysis", domain_id="math", sort_order=0,
        name="数学分析", aliases=["微积分"], track="分析学", stage="本科基础",
        prerequisites=[], related_targets=["LAG1"],
        description="数学系的第一门严格分析课",
        exploration_stage="探索中",
        created_at=now, updated_at=now,
    )
    session.add(course)
    session.commit()
    session.expire_all()
    row = session.get(QedCourse, "01_math_analysis")
    assert row.track == "分析学"
    assert row.description == "数学系的第一门严格分析课"
    assert row.exploration_stage == "探索中"
    assert row.aliases == ["微积分"]
    assert row.related_targets == ["LAG1"]