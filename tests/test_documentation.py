"""QED-Tracker 文档治理守护契约测试。

守护面清单（裁剪自根仓库七类，适配本仓库五层文档体系）：
  - architecture：架构文档完整性（入口集合、元数据、链接）
  - design：设计文档完整性（元数据、链接、DesignRef 引用）
  - standards：工程规范合规（6＋index：文档、ADR、代码、存储、测试、跨项目）
  - guides：操作入口可用性（CLI 命令一致性、不链历史）
  - trackers：任务治理（五份文件、ID 唯一性、活跃计划关联、事实边界）

编写约定（承接根仓库 governance-contract.md 范本）：
  - 纯标准库（re, shlex, pathlib），无第三方依赖
  - 自包含（不依赖外部服务或数据库）
  - 零网络访问
"""
import re
import shlex
from pathlib import Path

from qed_tracker.cli import build_parser

ROOT = Path(__file__).parents[1]
REQUIRED_CURRENT_DOCS = {
    Path("README.md"),
    Path("AGENTS.md"),
    Path("docs/index.md"),
    Path("docs/trackers/roadmap.md"),
    Path("docs/trackers/project-status.md"),
    Path("docs/architecture/index.md"),
    Path("docs/architecture/overview.md"),
    Path("docs/architecture/code-map.md"),
    Path("docs/architecture/api-contracts.md"),
    Path("docs/architecture/database-design.md"),
    Path("docs/design/index.md"),
    Path("docs/design/paper-discovery.md"),
    Path("docs/design/main-line-curriculum.md"),
    Path("docs/design/exploration-pipeline.md"),
    Path("docs/design/knowledge-import.md"),
    Path("docs/design/download-pipeline.md"),
    Path("docs/design/service-management.md"),
    Path("docs/standards/index.md"),
    Path("docs/standards/doc-governance.md"),
    Path("docs/standards/adr-governance.md"),
    Path("docs/standards/code-standards.md"),
    Path("docs/standards/storage-conventions.md"),
    Path("docs/standards/testing.md"),
    Path("docs/standards/cross-project-collaboration.md"),
    Path("docs/adr/index.md"),
    Path("docs/adr/0001-tracker-service-architecture.md"),
    Path("docs/adr/0006-database-model-as-schema-rebuild.md"),
    Path("docs/adr/0010-absorbed-adr-archival.md"),
    Path("docs/adr/0012-database-design-doc-consolidation.md"),
    Path("docs/adr/0013-governance-standards-and-trackers-convergence.md"),
    Path("docs/guides/index.md"),
    Path("docs/guides/operations.md"),
    Path("docs/guides/development.md"),
    Path("docs/guides/local-dev.md"),
    Path("docs/knowledge/source-carriers.md"),
    Path("docs/plans/index.md"),
    Path("docs/plans/2026-09-source-discovery.md"),
    Path("docs/plans/2026-09-14-download-channel-evaluation.md"),
    Path("docs/plans/2026-09-14-bugfix-ledger.md"),
    Path("docs/plans/2026-09-24-v1-task-chain.md"),
    Path("docs/plans/2026-09-28-exploration-pipeline-local.md"),
    Path("docs/plans/2026-10-18-qed079-query-source-exploration.md"),
    Path("docs/plans/2026-11-01-llm-chain-residuals.md"),
    Path("docs/plans/2026-11-25-qed087-shared-definition-retrieval.md"),
    Path("docs/plans/2026-11-27-qed088-local-resource-intake.md"),
    Path("docs/plans/2026-11-27-qed089-version-documentation-review.md"),
    Path("docs/plans/2026-11-27-qed090-trusted-resource-retrieval.md"),
    Path("docs/trackers/index.md"),
    Path("docs/trackers/todo.md"),
    Path("docs/trackers/completed.md"),
}
REQUIRED_HISTORY_DOCS = {
    Path("docs/history/index.md"),
    Path("docs/plans/index.md"),
    Path("docs/trackers/index.md"),
    Path("docs/history/baselines/pre-acquisition-cli.md"),
    Path("docs/history/baselines/math-qe-2026-05.md"),
    Path("docs/history/baselines/catalog-set-field.md"),
    Path("docs/history/baselines/docs-restructure-alignment.md"),
    Path("docs/history/baselines/2026-08-service-and-book-download.md"),
    Path("docs/history/baselines/2026-08-31-req067-b10-b12-exploration-stage.md"),
    Path("docs/history/baselines/2026-08-docs-restructure-alignment.md"),
    Path("docs/history/baselines/2026-08-governance-contract-alignment.md"),
    Path("docs/history/baselines/2026-08-engine-exploration-alignment.md"),
    Path("docs/history/baselines/2026-08-prompt-explore-baseline.md"),
    Path("docs/history/baselines/2026-08-knowledge-dual-flow.md"),
    Path("docs/history/baselines/2026-08-review-round-dedup.md"),
    Path("docs/history/baselines/2026-07-acquisition-and-inventory.md"),
    Path("docs/history/baselines/2026-08-tracker-service.md"),
    Path("docs/history/baselines/2026-08-service-lifecycle.md"),
    Path("docs/history/baselines/2026-08-model-mode-config.md"),
    Path("docs/history/baselines/2026-08-tutorial-naming.md"),
    Path("docs/history/baselines/2026-08-service-lifecycle-encoding-fix.md"),
    Path("docs/history/baselines/2026-09-09-qed014-integration-issues.md"),
    Path("docs/history/baselines/2026-09-11-exploration-contract-alignment.md"),
    Path("docs/history/baselines/2026-09-doc-cleanup-leftovers.md"),
    Path("docs/history/baselines/2026-09-service-hardening.md"),
    Path("docs/history/baselines/2026-09-24-storage-json-island-retirement-request.md"),
    Path("docs/history/baselines/2026-09-24-storage-json-island-retirement.md"),
    Path("docs/history/baselines/2026-09-30-todo-governance-round.md"),
    Path("docs/history/baselines/2026-09-14-local-llm-langchain.md"),
    Path("docs/history/baselines/2026-09-21-deeptutor-survey.md"),
    Path("docs/history/baselines/2026-09-14-paper-pipeline-alignment.md"),
    Path("docs/history/baselines/2026-10-16-db-design-optimization.md"),
    Path("docs/history/baselines/2026-10-17-database-design-doc-consolidation.md"),
    Path("docs/history/baselines/2026-10-31-qed084-stage3-tutorials-contract.md"),
    Path("docs/history/baselines/2026-10-23-qed079a-download-sweep.md"),
    Path("docs/history/baselines/2026-09-28-bailian-retire-local-only.md"),
    Path("docs/history/baselines/2026-09-29-llm-dual-link-prompt-ledger.md"),
    Path("docs/history/qed-030-retire-qt_resources/index.md"),
    Path("docs/history/qed-036-tutorial-naming/index.md"),
    Path("docs/history/three-table-schema.md"),
    Path("docs/history/database-schema-ownership.md"),
    Path("docs/history/database-private-tables.md"),
    Path("docs/history/database-shared-tables.md"),
    Path("docs/history/adr/0002-version-cleanup-governance.md"),
    Path("docs/history/adr/0003-pending-design-location.md"),
    Path("docs/history/adr/0004-standards-governance-alignment.md"),
    Path("docs/history/adr/0005-shared-tables-doc-location.md"),
    Path("docs/history/adr/0007-database-docs-split-by-table-family.md"),
    Path("docs/history/adr/0008-design-doc-scope-reshuffle.md"),
    Path("docs/history/adr/0009-closed-plan-archival.md"),
    Path("docs/history/adr/0011-artifact-placement-hygiene.md"),
}
STANDARD_DOCS = {
    Path("docs/standards/doc-governance.md"),
    Path("docs/standards/adr-governance.md"),
    Path("docs/standards/code-standards.md"),
    Path("docs/standards/storage-conventions.md"),
    Path("docs/standards/testing.md"),
    Path("docs/standards/cross-project-collaboration.md"),
}
TRACKER_DOCS = {
    Path("docs/trackers/todo.md"),
    Path("docs/trackers/completed.md"),
    Path("docs/trackers/project-status.md"),
    Path("docs/trackers/roadmap.md"),
    Path("docs/trackers/index.md"),
}
ACTIVE_ADRS = {
    Path("docs/adr/0001-tracker-service-architecture.md"),
    Path("docs/adr/0006-database-model-as-schema-rebuild.md"),
    Path("docs/adr/0010-absorbed-adr-archival.md"),
    Path("docs/adr/0012-database-design-doc-consolidation.md"),
    Path("docs/adr/0013-governance-standards-and-trackers-convergence.md"),
}
ARCHIVED_ADRS = {
    Path("docs/history/adr/0002-version-cleanup-governance.md"),
    Path("docs/history/adr/0003-pending-design-location.md"),
    Path("docs/history/adr/0004-standards-governance-alignment.md"),
    Path("docs/history/adr/0005-shared-tables-doc-location.md"),
    Path("docs/history/adr/0007-database-docs-split-by-table-family.md"),
    Path("docs/history/adr/0008-design-doc-scope-reshuffle.md"),
    Path("docs/history/adr/0009-closed-plan-archival.md"),
    Path("docs/history/adr/0011-artifact-placement-hygiene.md"),
}
INDEX_DOCS = {
    Path("docs/index.md"),
    Path("docs/architecture/index.md"),
    Path("docs/design/index.md"),
    Path("docs/standards/index.md"),
    Path("docs/adr/index.md"),
    Path("docs/guides/index.md"),
    Path("docs/history/index.md"),
    Path("docs/trackers/index.md"),
}
ARCHITECTURE_DOCS = {
    Path("docs/architecture/overview.md"),
    Path("docs/architecture/database-design.md"),
    Path("docs/architecture/api-contracts.md"),
    Path("docs/architecture/code-map.md"),
}
DESIGN_DOCS = {
    Path("docs/design/paper-discovery.md"),
    Path("docs/design/main-line-curriculum.md"),
    Path("docs/design/exploration-pipeline.md"),
    Path("docs/design/knowledge-import.md"),
    Path("docs/design/download-pipeline.md"),
    Path("docs/design/service-management.md"),
}                 # design docs metadata check
LINK_PATTERN = re.compile(r"\[[^]]+\]\(([^)]+)\)")
COMMAND_PATTERN = re.compile(r"^\s*(qed-tracker(?:\s+.+)?)\s*$", re.MULTILINE)
CODE_REFERENCE_PATTERN = re.compile(r"`((?:src|tests)/[^`]+)`")
LEGACY_PATTERNS = {
    "legacy application path": re.compile(r"(?:^|[`\s(])app/"),
    "legacy documentation path": re.compile(r"docs/(?:discuss|worklogs|knowledge_base)/"),
    "legacy architecture API path": re.compile(r"docs/architecture/api\.md(?:[`)\s]|$)"),
    "retired version": re.compile(r"\b0\.2\b"),
}
PROCESS_ID_PATTERN = re.compile(
    r"\b(?:REQ-\d+|QED-\d+|PLAN-|DEFECT-|ARCH-\d+|BUGFIX-|OPS-|FEAT-|ADR\s+\d+)"
)
# Cross-repository links that reference files in QED-Engine root repo
# These cannot be resolved in QED-Tracker repo
CROSS_REPO_LINKS = {
    "docs/design/main-line-curriculum.md": {"../../../docs/design/course-acquisition-flow.md"},
    "docs/design/exploration-pipeline.md": {"../../../docs/design/dataset-conventions.md"},
    "docs/design/knowledge-import.md": {"../../../docs/design/dataset-conventions.md"},
    "docs/design/service-management.md": {
        "../../../docs/design/configuration-and-secrets.md",
        "../../../docs/design/llm-gateway-and-model-management.md",
        "../../../docs/design/service-contracts.md",
    },
}


def _all_markdown() -> list[Path]:
    return [ROOT / "README.md", ROOT / "AGENTS.md", *sorted((ROOT / "docs").rglob("*.md"))]


def _current_markdown() -> list[Path]:
    return [path for path in _all_markdown() if "history" not in path.relative_to(ROOT).parts]


def _local_targets(document: Path):
    for target in LINK_PATTERN.findall(document.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        local = target.split("#", 1)[0]
        if local:
            yield target, (document.parent / local).resolve()


def test_documentation_entrypoints_are_intentional():
    """守护：文档入口集合完整性。

    模块职责：确保当前文档与历史文档的集合严格匹配预定义白名单，
    防止未授权文件混入或必要文件被意外移除。

    设计关联（DesignRef）：docs/standards/doc-governance.md「文档分类与事实边界」
    实现状态：Implemented
    被测代码：docs/ 全目录 Markdown 文件集合
    守护面：architecture + design（文档结构完整性）
    失效后果：文档入口失控——新增文档未登记、必要文档被删除或历史文档混入当前层，
    导致 Agent 进场导航失效或过期信息误导决策。
    """
    all_docs = {path.relative_to(ROOT) for path in _all_markdown()}
    current = {path.relative_to(ROOT) for path in _current_markdown()}
    assert current == REQUIRED_CURRENT_DOCS
    assert all_docs == REQUIRED_CURRENT_DOCS | REQUIRED_HISTORY_DOCS
    assert INDEX_DOCS <= all_docs
    assert not list((ROOT / "docs").rglob("README.md"))
    assert not (ROOT / "docs/history/worklogs").exists()


def test_governance_directory_sets_are_intentional():
    """守护：标准、台账与 ADR 的目录集合符合治理收敛决定。

    模块职责：固定 6＋index 标准、5 份 trackers、活跃 ADR 与归档 ADR 集合，
    并禁止子项目引入本地 goals 目录。

    设计关联（DesignRef）：docs/adr/0013-governance-standards-and-trackers-convergence.md「决定」
    实现状态：Implemented
    被测代码：docs/standards/、docs/trackers/、docs/adr/、docs/history/adr/、docs/goals/
    守护面：standards + trackers
    失效后果：目录集合漂移会使 Agent 读错事实源，或把已归档决策与本地目标重新带回当前层。
    """
    assert {p.relative_to(ROOT) for p in (ROOT / "docs/standards").glob("*.md")} == (
        STANDARD_DOCS | {Path("docs/standards/index.md")}
    )
    assert {p.relative_to(ROOT) for p in (ROOT / "docs/trackers").glob("*.md")} == TRACKER_DOCS
    assert {p.relative_to(ROOT) for p in (ROOT / "docs/adr").glob("*.md")} - {
        Path("docs/adr/index.md")
    } == ACTIVE_ADRS
    assert {p.relative_to(ROOT) for p in (ROOT / "docs/history/adr").glob("*.md")} == ARCHIVED_ADRS
    assert not (ROOT / "docs/goals").exists()


def test_standards_and_tracker_indexes_are_navigation_only():
    """守护：规范与台账索引只导航，不另存治理规则。

    模块职责：标准规则留在各标准正文，任务 schema 留在 todo「规则」；
    两个索引仅提供入口与简短用途说明。

    设计关联（DesignRef）：docs/adr/0013-governance-standards-and-trackers-convergence.md「决定」
    实现状态：Implemented
    被测代码：docs/standards/index.md、docs/trackers/index.md
    守护面：standards + trackers
    失效后果：索引与正文重复维护规则，出现两套口径并增加同步成本。
    """
    normative = re.compile(r"必须|不得|禁止|应当|强制|规则")
    for relative in (Path("docs/standards/index.md"), Path("docs/trackers/index.md")):
        content = (ROOT / relative).read_text(encoding="utf-8")
        assert not normative.search(content), f"{relative} 含规范性规则正文"
        assert not re.search(r"^##+ .*规则", content, re.MULTILINE), f"{relative} 含规则章节"
    standards_index = (ROOT / "docs/standards/index.md").read_text(encoding="utf-8")
    for relative in STANDARD_DOCS:
        assert relative.name in standards_index, f"标准索引缺少 {relative.name}"
    trackers_index = (ROOT / "docs/trackers/index.md").read_text(encoding="utf-8")
    for relative in TRACKER_DOCS - {Path("docs/trackers/index.md")}:
        assert relative.name in trackers_index, f"台账索引缺少 {relative.name}"
    assert "../../../docs/goals/8901-qed-tracker.md" in trackers_index


def test_project_status_is_a_phase_snapshot():
    """守护：项目状态快照只保存总体阶段。

    模块职责：限制 project-status 的篇幅，并禁止任务 ID、表格、端口、
    服务细节与测试计数混入阶段摘要。

    设计关联（DesignRef）：docs/adr/0013-governance-standards-and-trackers-convergence.md「决定」
    实现状态：Implemented
    被测代码：docs/trackers/project-status.md
    守护面：trackers
    失效后果：状态快照退化为第二份台账或运行手册，与 todo、设计文档和测试记录互相漂移。
    """
    content = (ROOT / "docs/trackers/project-status.md").read_text(encoding="utf-8")
    assert len(content.splitlines()) <= 40, "project-status 超过 40 行"
    assert not re.search(r"QED-\d+", content), "project-status 含任务 ID"
    assert not re.search(r"^\s*\|", content, re.MULTILINE), "project-status 含表格"
    visible_content = re.sub(r"\[[^\]]+\]\([^)]+\)", "", content)
    assert not re.search(r"\b89\d{2}\b", visible_content), "project-status 含服务端口"
    assert not re.search(r"\d+\s*(?:passed|通过|项测试|个测试)", content, re.IGNORECASE), (
        "project-status 含测试计数"
    )


def test_roadmap_only_contains_unplanned_directions():
    """守护：roadmap 只保存未立项方向。

    模块职责：禁止任务 ID、执行状态、完成勾选、已实现事实以及
    todo/completed/plans 的执行链接进入 roadmap。

    设计关联（DesignRef）：docs/adr/0013-governance-standards-and-trackers-convergence.md「决定」
    实现状态：Implemented
    被测代码：docs/trackers/roadmap.md
    守护面：trackers
    失效后果：路线图变成第二份任务台账，未立项方向与执行事实混淆。
    """
    content = (ROOT / "docs/trackers/roadmap.md").read_text(encoding="utf-8")
    assert not re.search(r"QED-\d+", content), "roadmap 含任务 ID"
    assert not re.search(r"待开始|进行中|待验收|Blocked|已完成|已实现|已落地|已验证", content), (
        "roadmap 含执行或实现事实"
    )
    assert not re.search(r"^\s*-\s*\[[ xX]\]", content, re.MULTILINE), "roadmap 含完成勾选"
    assert not re.search(r"\]\((?:todo|completed)\.md|\.\./plans/", content), (
        "roadmap 含执行文件链接"
    )


def test_completed_rows_have_closure_facts_and_unique_ids():
    """守护：完成台账每行具备关闭结果与验证证据。

    模块职责：检查四列表头、ID 唯一性以及关闭日期、结果、证据三列非空；
    历史证据正文不压缩、不重写。

    设计关联（DesignRef）：docs/trackers/todo.md「规则」
    实现状态：Implemented
    被测代码：docs/trackers/completed.md
    守护面：trackers
    失效后果：关闭记录缺少结果或证据，后续无法追溯任务为何关闭以及如何验证。
    """
    lines = (ROOT / "docs/trackers/completed.md").read_text(encoding="utf-8").splitlines()
    header = "| ID | 关闭日期 | 结果 | 验证证据 |"
    assert header in lines, "完成台账缺少四列表头"
    ids = []
    for line in lines:
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.split("|")]
        if cells[1] == "ID" or cells[1].startswith("---"):
            continue
        assert len(cells) >= 6, f"完成台账行少于四列：{line[:80]}"
        row_id, closed_at, result, evidence = cells[1:5]
        assert row_id and re.fullmatch(r"\d{4}-\d{2}-\d{2}", closed_at), line[:80]
        assert result and evidence, f"关闭结果或验证证据为空：{row_id}"
        ids.append(row_id)
    assert ids
    assert len(ids) == len(set(ids)), "完成台账 ID 重复"


def test_managed_documentation_has_required_metadata():
    """守护：非架构文档元数据完整性。

    模块职责：确保标准、设计、指南、索引与 ADR 包含状态和最后更新；
    设计文档额外包含实现状态、关联代码与关联测试。architecture 由结果文档契约独立守护。

    设计关联（DesignRef）：docs/standards/doc-governance.md「元数据」
    实现状态：Implemented
    被测代码：docs/ 下非 architecture 的 Markdown 文件
    守护面：design + standards + guides + trackers（文档元数据规范）
    失效后果：文档缺少元数据导致 Agent 无法判断文档时效与关联，可能依据过期设计决策。
    """
    violations = []
    for document in sorted((ROOT / "docs").rglob("*.md")):
        if "architecture" in document.relative_to(ROOT).parts:
            continue
        content = document.read_text(encoding="utf-8")
        for field in ("状态：", "最后更新："):
            if field not in content:
                violations.append(f"{document.relative_to(ROOT)}: missing {field}")
    for relative in DESIGN_DOCS:
        content = (ROOT / relative).read_text(encoding="utf-8")
        for field in ("实现状态：", "关联代码：", "关联测试："):
            if field not in content:
                violations.append(f"{relative}: missing {field}")
    assert not violations, "\n".join(violations)


def test_architecture_documents_declare_only_result_metadata():
    """守护：architecture 正文只声明结果元数据。

    模块职责：确保 architecture 正文头部恰好包含设计状态与关联文档，
    设计状态取值合法，不混入实现状态、最后更新或确认状态。

    设计关联（DesignRef）：docs/standards/doc-governance.md「architecture 结果文档契约」
    实现状态：Implemented
    被测代码：docs/architecture/overview.md、docs/architecture/api-contracts.md、docs/architecture/database-design.md、docs/architecture/code-map.md
    守护面：architecture
    失效后果：架构结果文档退化为实施台账，过程状态覆盖稳定系统事实。
    """
    valid_statuses = {"Draft", "Proposed", "Accepted", "Rejected", "Superseded", "Historical"}
    for relative in ARCHITECTURE_DOCS:
        content = (ROOT / relative).read_text(encoding="utf-8")
        prefix = content.split("\n## ", 1)[0]
        keys = tuple(
            line.split("：", 1)[0].strip()
            for line in prefix.splitlines()
            if "：" in line and not line.startswith(("#", ">", "-"))
        )
        assert keys == ("设计状态", "关联文档"), f"{relative}: {keys}"
        status = next(line.split("：", 1)[1].strip() for line in prefix.splitlines() if line.startswith("设计状态："))
        assert status in valid_statuses, f"{relative}: {status}"


def test_architecture_file_set_and_index_are_result_navigation():
    """守护：architecture 文件集合固定且索引只导航结果文档。

    模块职责：固定 TAR-01 文件集合，TAR-02 索引不得保存元数据、过程编号或运行证据。
    设计关联（DesignRef）：docs/standards/doc-governance.md「architecture 结果文档契约」
    实现状态：Implemented
    被测代码：docs/architecture/ 文件集合与 index.md
    守护面：architecture（TAR-01、TAR-02）
    失效后果：架构目录新增第二份事实或过程台账，破坏结果文档边界。
    """
    actual = {path.relative_to(ROOT) for path in (ROOT / "docs/architecture").glob("*.md")}
    assert actual == ARCHITECTURE_DOCS | {Path("docs/architecture/index.md")}
    index = (ROOT / "docs/architecture/index.md").read_text(encoding="utf-8")
    assert "设计状态" not in index and "确认状态" not in index
    assert not PROCESS_ID_PATTERN.search(index)
    linked = {
        (ROOT / "docs/architecture" / target.split("#", 1)[0]).resolve()
        for target in LINK_PATTERN.findall(index)
        if not target.startswith(("http://", "https://", "#"))
    }
    assert {(ROOT / relative).resolve() for relative in ARCHITECTURE_DOCS} <= linked


def test_architecture_related_documents_are_stable_results_only():
    """守护：architecture 关联文档只依赖稳定结果文档。

    模块职责：TAR-04 禁止关联代码、测试、ADR、plans、trackers 或 history。
    设计关联（DesignRef）：docs/standards/doc-governance.md「architecture 结果文档契约」
    实现状态：Implemented
    被测代码：docs/architecture/ 四篇正文的关联文档元数据
    守护面：architecture（TAR-04）
    失效后果：稳定结果反向依赖过程资料，事实源优先级与链接寿命失控。
    """
    for relative in ARCHITECTURE_DOCS:
        content = (ROOT / relative).read_text(encoding="utf-8")
        prefix = content.split("\n## ", 1)[0]
        related = next(line for line in prefix.splitlines() if line.startswith("关联文档："))
        for target in LINK_PATTERN.findall(related):
            resolved = ((ROOT / relative).parent / target.split("#", 1)[0]).resolve()
            parts = resolved.parts
            assert "history" not in parts and "plans" not in parts and "adr" not in parts
            assert "trackers" not in parts and "standards" not in parts
            assert "architecture" in parts or "design" in parts, f"{relative} -> {target}"


def test_architecture_bodies_exclude_process_ids():
    """守护：architecture 正文与索引不出现过程性编号。

    模块职责：机械执行 TAR-05，任务追溯留在 trackers/plans/ADR。
    设计关联（DesignRef）：docs/standards/doc-governance.md「architecture 结果文档契约」
    实现状态：Implemented
    被测代码：docs/architecture/ 全部 Markdown
    守护面：architecture（TAR-05）
    失效后果：架构结果文档退化为任务过程记录，稳定契约被历史叙事覆盖。
    """
    violations = []
    for document in sorted((ROOT / "docs/architecture").glob("*.md")):
        match = PROCESS_ID_PATTERN.search(document.read_text(encoding="utf-8"))
        if match:
            violations.append(f"{document.relative_to(ROOT)}: {match.group(0)}")
    assert not violations, "\n".join(violations)


def test_database_design_book_id_width_matches_orm_contract():
    """守护：数据库结果文档不再声明 qt_books.book_id 为 VARCHAR(32)。

    模块职责：文档中的 book_id 宽度说明必须与 ORM 的 VARCHAR(100) 一致。
    设计关联（DesignRef）：docs/architecture/database-design.md
    实现状态：Implemented
    被测代码：docs/architecture/database-design.md
    守护面：architecture（数据契约一致性）
    失效后果：实现者按过期宽度建表或改列，破坏 qt_sources 外键与长标识写入。
    """
    content = (ROOT / "docs/architecture/database-design.md").read_text(encoding="utf-8")
    widths = []
    for match in re.finditer(r"qt_books\.book_id", content):
        widths.extend(re.findall(r"VARCHAR\((\d+)\)", content[match.end():match.end() + 120]))
    assert widths and set(widths) == {"100"}, widths


def _code_map_test_paths() -> list[str]:
    content = (ROOT / "docs/architecture/code-map.md").read_text(encoding="utf-8")
    return re.findall(r"^\|\s*`(tests/[^`]+\.py)`\s*\|", content, re.MULTILINE)


def test_code_map_covers_every_test_file_bidirectionally():
    """守护：每个测试文件都在 code-map 登记且映射路径真实存在。

    模块职责：双向比较测试目录与测试映射，防止新增测试失去设计追溯。
    设计关联（DesignRef）：docs/standards/code-standards.md
    实现状态：Implemented
    被测代码：tests/*.py 与 docs/architecture/code-map.md 测试映射
    守护面：code（代码-设计-测试双向映射）
    失效后果：测试脱离契约维护或文档指向已删除测试，回归门禁出现盲区。
    """
    mapped = _code_map_test_paths()
    actual = {path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").glob("test_*.py")}
    assert actual == set(mapped), f"缺少={sorted(actual - set(mapped))}，多余={sorted(set(mapped) - actual)}"
    assert all((ROOT / path).is_file() for path in mapped)


def test_code_map_orchestration_rows_are_exact_and_current():
    """守护：六个编排模块逐文件映射到稳定设计与对应测试。

    模块职责：T-02 精确源码覆盖，禁止用目录行替代模块责任与反向测试关联。
    设计关联（DesignRef）：docs/design/exploration-pipeline.md
    实现状态：Implemented
    被测代码：src/qed_tracker/orchestration/*.py 与 code-map 探索线
    守护面：code（源码到设计/测试双向映射）
    失效后果：编排组件新增或移动时无法定位契约与回归测试。
    """
    content = (ROOT / "docs/architecture/code-map.md").read_text(encoding="utf-8")
    names = ("config", "evidence", "fetchers", "lcel", "pipeline", "runner")
    for name in names:
        relative = f"src/qed_tracker/orchestration/{name}.py"
        row = next((line for line in content.splitlines() if f"`{relative}`" in line), None)
        assert row is not None, relative
        assert "| Current |" in row and "docs/design/exploration-pipeline.md" in row
        assert "tests/test_orchestration.py" in row
        assert "设计关联（DesignRef）：docs/design/exploration-pipeline.md" in (
            ROOT / relative
        ).read_text(encoding="utf-8")
    assert "`src/qed_tracker/orchestration/`" not in content
    assert "tests/test_evidence_fetchers.py" in content


def test_code_map_design_refs_never_target_process_documents():
    """守护：code-map 设计关联只指向当前稳定结果文档。

    模块职责：T-07 禁止历史、计划、ADR 或台账承担现行模块契约。
    设计关联（DesignRef）：docs/standards/doc-governance.md
    实现状态：Implemented
    被测代码：docs/architecture/code-map.md 设计关联列
    守护面：architecture + code（TAR-04）
    失效后果：现行代码被过期计划或历史叙事定义，稳定设计失去唯一性。
    """
    content = (ROOT / "docs/architecture/code-map.md").read_text(encoding="utf-8")
    assert not re.search(r"docs/(?:history|plans|adr|trackers)/", content)


def test_all_documentation_links_resolve():
    """守护：文档内链接有效性。

    模块职责：确保当前文档中所有本地相对链接指向真实存在的文件，
    防止断链导致 Agent 导航失败。（历史文件豁免：只读留档相对路径可能因文件移动失效）

    设计关联（DesignRef）：docs/standards/doc-governance.md「内部链接显式指向文件」
    实现状态：Implemented
    被测代码：docs/ 全目录 Markdown 文件（history/ 豁免）
    守护面：architecture + design（文档链接完整性）
    失效后果：断链导致 Agent 无法导航到关联文档，可能跳过关键设计约束或实现指南。
    """
    missing = []
    for document in _all_markdown():
        # 历史文件为只读留档，相对链接可能因文件移动而失效，豁免检查
        if "history" in document.relative_to(ROOT).parts:
            continue
        doc_rel = document.relative_to(ROOT).as_posix()
        excluded_targets = CROSS_REPO_LINKS.get(doc_rel, set())
        for target, resolved in _local_targets(document):
            if target in excluded_targets:
                continue
            if not resolved.exists():
                missing.append(f"{document.relative_to(ROOT)} -> {target}")
    assert not missing, "\n".join(missing)


def test_current_code_and_test_references_resolve():
    """守护：文档中代码/测试路径引用有效性。

    模块职责：确保当前文档中反引号引用的 src/ 和 tests/ 路径指向真实文件，
    防止文档描述的代码路径不存在。（plans/ 豁免：计划文档描述未来文件）

    设计关联（DesignRef）：docs/standards/doc-governance.md「代码与测试引用」
    实现状态：Implemented
    被测代码：docs/ 当前文档中 `src/...` 和 `tests/...` 反引号引用
    守护面：code（文档与代码对齐）
    失效后果：文档引用不存在的代码路径，Agent 按文档指引找不到对应实现，
    可能误判功能缺失或定位错误模块。
    """
    missing = []
    # docs/plans/ 描述未来文件与命令（计划语义），豁免反引号路径存在性检查
    for document in _current_markdown():
        if "plans" in document.relative_to(ROOT).parts:
            continue
        for target in CODE_REFERENCE_PATTERN.findall(document.read_text(encoding="utf-8")):
            if not (ROOT / target).exists():
                missing.append(f"{document.relative_to(ROOT)} -> {target}")
    assert not missing, "\n".join(missing)


def test_current_sources_and_tests_retire_legacy_api_path():
    """守护：源码与测试不再引用旧 architecture/api.md 路径。

    模块职责：清除旧 API 正本路径，统一指向 api-contracts.md。
    设计关联（DesignRef）：docs/standards/doc-governance.md
    实现状态：Implemented
    被测代码：src/ 与 tests/ 中的旧 API 文档路径
    守护面：code（文档追溯路径）
    失效后果：Agent 按旧路径定位 API 契约失败并误改已迁移文档。
    """
    violations = []
    for base in (ROOT / "src", ROOT / "tests"):
        for path in base.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if re.search(r"docs/architecture/api\.md(?:[`\s)]|$)", text):
                violations.append(path.relative_to(ROOT).as_posix())
            if base.name == "src" and re.search(r"docs/(?:history|plans)/", text):
                violations.append(f"{path.relative_to(ROOT).as_posix()}: process-document reference")
    assert not violations, violations


def test_current_documentation_has_no_legacy_guidance():
    """守护：当前文档无过期指导。

    模块职责：确保当前文档不包含旧版本路径（app/、docs/discuss/）、
    退役版本号（0.2）等过期内容，防止 Agent 执行已废弃操作。

    设计关联（DesignRef）：docs/standards/doc-governance.md「归档与删除」
    实现状态：Implemented
    被测代码：docs/ 当前文档（history/ 豁免）
    守护面：standards（文档时效性）
    失效后果：过期指导残留在当前文档中，Agent 可能执行已废弃的命令或
    引用已不存在的路径，导致操作失败或数据损坏。
    """
    violations = []
    for document in _current_markdown():
        content = document.read_text(encoding="utf-8")
        for name, pattern in LEGACY_PATTERNS.items():
            if pattern.search(content):
                violations.append(f"{document.relative_to(ROOT)}: {name}")
    assert not violations, "\n".join(violations)


def test_operational_entrypoints_do_not_link_to_history():
    """守护：操作入口不链历史。

    模块职责：确保 README.md 和操作指南（operations.md、development.md）
    中的本地链接不指向 docs/history/ 目录，防止用户执行历史操作。

    设计关联（DesignRef）：docs/standards/doc-governance.md「失效指南默认删除」
    实现状态：Implemented
    被测代码：README.md、docs/guides/operations.md、docs/guides/development.md
    守护面：guides（操作入口纯净性）
    失效后果：操作入口链向历史文档，用户可能按照过期指南执行操作，
    导致配置错误或功能异常。
    """
    operational = [
        ROOT / "README.md",
        ROOT / "docs/guides/operations.md",
        ROOT / "docs/guides/development.md",
    ]
    history_root = (ROOT / "docs/history").resolve()
    violations = []
    for document in operational:
        for target, resolved in _local_targets(document):
            if resolved == history_root or history_root in resolved.parents:
                violations.append(f"{document.relative_to(ROOT)} -> {target}")
    assert not violations, "\n".join(violations)


def test_documented_cli_commands_match_the_parser():
    """守护：文档 CLI 命令与 parser 一致。

    模块职责：确保当前文档中记录的 qed-tracker 命令行用法
    能被 CLI parser 正确解析，防止文档描述的命令不可用。

    设计关联（DesignRef）：docs/standards/doc-governance.md「CLI 命令一致性」
    实现状态：Implemented
    被测代码：src/qed_tracker/cli.py（build_parser）
    守护面：guides（CLI 可用性）
    失效后果：文档描述的命令无法被 parser 解析，用户执行时报错，
    降低文档可信度并阻碍操作流程。
    """
    parser = build_parser()
    commands = []
    for document in _current_markdown():
        if "plans" in document.relative_to(ROOT).parts:
            continue  # 计划文档描述规划命令（未实现），豁免
        commands.extend(COMMAND_PATTERN.findall(document.read_text(encoding="utf-8")))
    assert commands
    for command in commands:
        argv = shlex.split(command)[1:]
        try:
            parser.parse_args(argv)
        except SystemExit as exc:
            assert exc.code == 0, command


def test_tracker_ids_and_active_plan_are_governed():
    """守护：Tracker ID 唯一，一任务对应一个主计划，支撑文档归主计划所有。

    模块职责：确保待办列表中 QED-ID 唯一、不与完成台账重复；每个任务只在
    台账挂一个 plans/ 主计划；其余 plans/ 文档只作支撑材料，由主计划引用。

    设计关联（DesignRef）：docs/trackers/todo.md「任务 ID 治理规则」
    实现状态：Implemented
    被测代码：docs/trackers/todo.md、docs/trackers/completed.md、docs/plans/
    守护面：trackers（任务治理完整性）
    失效后果：Tracker ID 重复、一任务多主计划或支撑文档无归属，导致任务追踪混乱。
    """
    todo = (ROOT / "docs/trackers/todo.md").read_text(encoding="utf-8")
    completed = (ROOT / "docs/trackers/completed.md").read_text(encoding="utf-8")
    todo_ids = re.findall(r"^\| (QED-[A-Za-z0-9-]+) \|", todo, re.MULTILINE)
    completed_ids = re.findall(r"^\| (QED-[A-Za-z0-9-]+) \|", completed, re.MULTILINE)
    assert todo_ids
    assert len(todo_ids) == len(set(todo_ids))
    assert not set(todo_ids) & set(completed_ids)

    main_plan_owners = {}
    for line in todo.splitlines():
        if not re.match(r"\| QED-\d{3} \|", line):
            continue
        cells = [cell.strip() for cell in line.split("|")]
        task_id, description = cells[1], cells[5]
        plans = re.findall(r"\]\(\.\./plans/([^)]+\.md)\)", description)
        assert len(plans) == 1, f"{task_id} 必须且只能挂一个主计划：{plans}"
        assert plans[0] not in main_plan_owners, f"主计划被多个任务共用：{plans[0]}"
        main_plan_owners[plans[0]] = task_id
        assert task_id in (ROOT / "docs/plans" / plans[0]).read_text(encoding="utf-8"), (
            f"{task_id} 主计划未声明任务归属：{plans[0]}"
        )

    plan_names = {plan.name for plan in (ROOT / "docs/plans").glob("*.md") if plan.name != "index.md"}
    assert set(main_plan_owners) <= plan_names
    main_plan_content = "\n".join(
        (ROOT / "docs/plans" / name).read_text(encoding="utf-8") for name in main_plan_owners
    )
    for name in sorted(plan_names - set(main_plan_owners)):
        assert f"]({name})" in main_plan_content, f"支撑计划未被任何主计划引用：{name}"


def test_todo_tables_have_no_process_narrative():
    """守护：轮次台账结构、任务分类与零过程叙述。"""
    lines = (ROOT / "docs/trackers/todo.md").read_text(encoding="utf-8").split("\n")
    assert "## 普通任务轮" in lines, "普通任务轮节标题必须纯净存在"
    header = "| ID | 类别 | 优先级 | 状态 | 任务描述 | 成功标准 |"
    forbidden = re.compile("口径变更|改判|作废|已解|待裁|已裁")
    dated = re.compile(r"20\d\d-\d\d-\d\d")
    tables = 0
    rows = {}
    sections = {}
    section = ""
    for idx, ln in enumerate(lines):
        if ln.startswith("## ") or ln.startswith("### "):
            section = ln
        if ln != header or idx + 1 >= len(lines) or not lines[idx + 1].startswith("| ---"):
            continue
        tables += 1
        j = idx + 2
        while j < len(lines) and lines[j].startswith("|"):
            cells = [c.strip() for c in lines[j].split("|")]
            assert len(cells) == 8, lines[j][:80]
            task_id, category, priority, status = cells[1:5]
            description, criteria = cells[5:7]
            assert category in {"功能任务", "修复任务", "长期任务"}, (task_id, category)
            assert priority in {"高", "中", "低"}, (task_id, priority)
            assert status in {"待开始", "进行中", "待验收", "Blocked"}, (task_id, status)
            assert "](../plans/" in description, f"{task_id} 缺少主计划链接"
            assert criteria.startswith("S1 "), f"{task_id} 成功标准未条目化"
            for cell in (description, criteria):
                narrative = re.sub(r"\[[^\]]+\]\([^)]*\)", "", cell)
                assert not forbidden.search(narrative), f"过程叙述混入: {cell[:60]}"
                assert not dated.search(narrative), f"日期化叙述混入: {cell[:60]}"
            rows[task_id] = cells
            sections[task_id] = section
            j += 1
    assert tables == 5, "本期三个功能轮、普通修复轮与长期任务各一张表"
    assert {"QED-085", "QED-086", "QED-087", "QED-088", "QED-070"} <= set(rows)
    assert rows["QED-070"][2] == "修复任务"
    assert all(sections[task_id] == "## 长期任务" for task_id in ("QED-054", "QED-081", "QED-089", "QED-090"))
    assert all(cells[2] == "长期任务" for task_id, cells in rows.items() if sections[task_id] == "## 长期任务")
    assert all(cells[2] == "修复任务" for task_id, cells in rows.items() if sections[task_id] == "## 普通任务轮")


def test_existing_success_criteria_remain_frozen():
    """守护：台账迁移不改写既有任务的冻结判据。"""
    expected = {
        "QED-085": "S1 找得率口径成文并按对象档回填来源评估矩阵；REQ-020② 回执交付并声明乙路线口径；检索词规则集 v2 与主链合入清单经用户评审；重启后实施项各配守护用例、设计/架构同步，默认测试零公网且全量门禁绿",
        "QED-086": "S1 优化清单经用户评审；实施项各配守护用例且设计/架构同步；L0~L3 分级验收通过；8900 联调窗口完成端到端验证；默认测试零公网且全量门禁绿",
        "QED-070": "S1 每条缺陷闭环＝根因+修复+定向门禁证据；条目持续闭环，未闭环条目随台账滚动",
        "QED-087": "S1 真实 HTTP demo 返回来源、定位与 hash，Tracker 假 LLM 证明同料进入两步；S2 默认应用零公网且仅生产工厂启用，离线/无证据/异常响应不阻断探索，输入与响应预算受控；S3 无新增模型调用、无业务库或 dataset 写入，回执可查状态/来源/耗时/缓存；S4 code-map、设计调用说明、定向与完整门禁、独立审查记录齐备",
        "QED-089": "S1 每次大版本收口触发 architecture、standards、guides、trackers、design、plans 六面梳理；S2 同步项目状态、路线图、任务台账、计划索引与确认状态；S3 清理过期指针、失效链接与冗余历史并保留归档证据；S4 文档治理与代码映射门禁全绿",
    }
    header = "| ID | 类别 | 优先级 | 状态 | 任务描述 | 成功标准 |"
    actual = {}
    lines = (ROOT / "docs/trackers/todo.md").read_text(encoding="utf-8").split("\n")
    for idx, ln in enumerate(lines):
        if ln != header or idx + 1 >= len(lines) or not lines[idx + 1].startswith("| ---"):
            continue
        j = idx + 2
        while j < len(lines) and lines[j].startswith("|"):
            cells = [c.strip() for c in lines[j].split("|")]
            if cells[1] in expected:
                actual[cells[1]] = cells[6]
            j += 1
    assert actual == expected
