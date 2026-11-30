<!-- HIST-SUMMARY
任务ID：QED-076
主题：2026-10-16-db-design-optimization
结论：Historical
关闭日期：2026-10-16
承接文档：数据库专用表设计、数据库共享表设计、下载管线设计、论文发现设计
-->

# 数据库设计评估与优化（共享表受托建表对齐 + 专用表精简）（db-design-optimization）

状态：Historical（2026-10-16 QED-076 关闭；关闭结果见[完成台账](../../trackers/completed.md)）
任务类型：A
最后更新：2026-10-16
关联 ADR：[ADR 0006](../../adr/0006-database-model-as-schema-rebuild.md)（模型即 schema + 重建式自愈）、[ADR 0007](../adr/0007-database-docs-split-by-table-family.md)（按表族拆分）、[ADR 0011](../../adr/0011-artifact-placement-hygiene.md)
关联设计：[数据库专用表设计](../../architecture/database-private-tables.md)、[数据库共享表设计](../../architecture/database-shared-tables.md)、[下载管线设计](../../design/download-pipeline.md)、[论文发现设计](../../design/paper-discovery.md)
关联 Tracker：QED-076（本期计划行，关闭后已出 todo、入完成台账）
归档判定：Retain（承载五项结构裁决的事实源与红线迁移口径）

## 背景与动机

本轮对 qed 库做一次结构评估与优化，触发点有三：

1. **共享表归属改判**：`qed_domain`/`qed_course` 最终归 QED-Engine 项目负责（结构事实源与写权限移交根仓库）；
   QED-Tracker 由「所有权方」改为「受托物理建表方」——`ensure_schema` 仍建这两表，但形状必须跟随根仓定档 DDL。
2. **专用表专业化复审**：`qt_books` 承载职责已超「书籍」（论文已书本化，后续还有博客/网页），且 `status`
   一列混装选用态与下载态两套正交状态机；`qt_selections` 过度列化（12 个 JSON 列，多为纯快照）；
   多处逻辑外键列宽不一致（`course_id` 一处 32 一处 64）。
3. **调试扩展槽**：共享表 REQ-118 已加 `meta JSON` 免「加字段=改表结构」；专用表面临同一 `ensure_schema`
   重建风险，需要同口径的结构化调试槽。

## 五项裁决（2026-10-16 用户直接裁决）

| # | 对象 | 裁决 | 落地方式 |
| --- | --- | --- | --- |
| 1 | `qed_domain`/`qed_course` | 仍由 Tracker 受托物理建表，形状跟随根仓定档 | `models.py` 两表各加 `meta JSON`；`QedDomain.domain_id` 与 `QedCourse.domain_id` 宽度 32→64；文档所有权栏改「QED-Engine 拥有、Tracker 受托建表」 |
| 2 | `qt_books` 语义 | **不拆表**，改为「资源库」语义（书籍/论文/博客/网页共表，`kind` 区分） | 保留物理名 `qt_books`/`book_id`（FK/refs/文件路径/API 破坏面过大）；`BookKind` 加 `blog`/`webpage`（开放式，后续可增）；表/列描述从「书籍」改「资源」 |
| 3 | `qt_books.status` | 合一列拆两列 | `status`（选用四态 candidate/decided/parallel/retired）+ `download_state`（下载生命周期 none/downloading/downloaded/verified/failed）；两套迁移表分别守护 |
| 4 | `qt_selections` | 过度列化，准许精简 | 保留索引/排序键 `selection_id`/`schema_version`/`status`/`created_at`/`updated_at`；其余 12 列折进单一 `payload JSON`；`created_at` String→DATETIME、补 `updated_at`；`SelectionStore` 保持 dict-in/dict-out 契约不变（papers/api/cli 零改动） |
| 5 | `qt_books`/`qt_knowledge` | 各加结构化调试槽，与共享表统一 | 两表各加 `meta JSON`（**统一用 `meta` 名**，与 `qed_*.meta` 同口径：只读不筛、定档后升实体列）；既有 `notes` TEXT 保留为人读散文，`meta` 为机读调试槽 |

附带修复（随本轮一并落地，属 C1 列宽一致性）：`qt_knowledge.course_id` 32→64（对齐 `qed_course.course_id`
与 `qt_books.course_id`）；`qt_books.domain_id` 32→64（随资源库 rebuild 一并定档，对齐 `qed_domain.domain_id`
64——因 `_table_drifted` 不比宽度，须手工 `ALTER MODIFY` 才落 64）；`qt_sources.book_id`/`source_id`
宽度维持（FK 兼容，不改）。

## 状态机拆列设计（裁决 3 详解）

拆列前 `status` 一列承载 8 值；拆列后两列各自承载一套正交状态机。映射关系（下载态隐含选用=decided）：

```text
选用状态机 status（_SELECTION_TRANSITIONS）：
  candidate → decided / parallel / retired
  parallel  → decided / retired
  decided   → retired
  retired   →（终态）

下载状态机 download_state（_DOWNLOAD_TRANSITIONS，仅 status=decided 可操作）：
  none        → downloading        （start_download）
  downloading → downloaded         （mark_owned，同时 holding=owned）
  downloading → failed             （fail_download）
  downloading → none               （cancel_download 复位）
  downloaded  → verified           （verify_book）
  failed      → downloading        （start_download 重试）
  verified    →（终态）
```

**消费者语义保持**：
- `course_closure` 的 `decided` 判定改读 `status == decided`（拆列后 decided 涵盖下载中的书，
  更贴合「该课程 refs 书集中 decided 全 owned」的原意；`missing` 仍按 `holding != owned`）。
- `book_fetch` 取书门禁：允许 `status ∈ {candidate, decided, parallel}` 且 `download_state ∈ {none, failed}`；
  candidate/parallel 先 `decide_book` 再进下载。
- API 5 端点（start/fail/verify/cancel + register/import 的 `mark_owned`）改为驱动 `download_state`；
  `mark_owned` 的 `status="downloaded"` 入参改为 `download_state="downloaded"`。
- CLI `mainline review` 书籍展示由 `{status}/{holding}` 改为 `{status}/{download_state}/{holding}`。
- 响应面 `to_dict()` 自动含新列，8901 书籍响应新增 `download_state`/`meta`（消费侧根仓 8903 需随步，属根侧）。

## qt_selections 精简设计（裁决 4 详解）

保留实体列（被 `WHERE`/排序/契约消费）：`selection_id`(PK)、`schema_version`、`status`(索引)、
`created_at`(DATETIME，索引)、`updated_at`(DATETIME)。其余折进 `payload JSON`：
`profile`/`temporary_goal`/`allowed_categories`/`search_plan`/`search_failures`/`excluded_existing`/
`candidates`/`assessments`/`recommendations`/`model`/`downloads`/`error`。

`SelectionStore` 契约不变：`save(report_dict)` 把非实体键塞进 `payload`；`load`/`list` 由
`_report_from_row` 把 `payload` 摊平回顶层 + `created_at` 序列化为 ISO 串，故 `papers.py`/`api`/`cli`
读到的 report 形状恒定。`schema_version` 升 3（payload 形态），`SUPPORTED_SCHEMA_VERSIONS` 加 3。

## 红线迁移顺序（私有表加列/改列，防数据丢失）

`ensure_schema` 对列集漂移是 DROP+CREATE 全表重建（ADR 0006）。`qt_books`/`qt_knowledge`/`qt_selections`
承载人工决策与报告快照，一旦重建不可从事实源重放。硬顺序（每表）：
① `mysqldump` 备份进 `<data_root>/backups/<日期>-qed076-db-optimization/` → ② 先 ALTER 磁盘表 →
③ 才改 `models.py` → ④ 启动验证 `ensure_schema` 返回 `(created, rebuilt) == (0, 0)`。
生产 `qed` 库属 D 类转人工；本轮只在 `qed_test` 与代码侧落地，生产迁移语句随文档一并给出。
共享表 `qed_domain`/`qed_course` 加 `meta`/放宽 `domain_id` 同走此红线（重建会清 `path_results`/
`explore_pending`，须择窗先备份）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 治理脚手架：todo QED-076 行 + 本计划 | 已完成 |
| W2 | `models.py` 全部 schema 变更（裁决 1~5 + 列宽修复） | 已完成 |
| W3 | `knowledge_repository.py` 状态机拆两列 + 消费者语义 | 已完成 |
| W4 | `book_fetch.py`/`api/main.py`/`cli.py` 下游适配 | 已完成 |
| W5 | `selection_repository.py` qt_selections 精简 | 已完成 |
| W6 | 两份架构文档同步（专用表 + 共享表所有权/meta/宽度） | 已完成 |
| W7 | 测试更新 + 完整门禁（pytest + ruff + 文档守护） | 已完成 |

## 验证与验收

- 单元：`test_db_models`（列集/枚举/默认值）、`test_schema`（自愈幂等/重建）、`test_knowledge_repository`
  （两套迁移表 + 非法迁移 409）、`test_book_fetch`/`test_book_api`/`test_knowledge_api`（拆列后端点）、
  `test_paper_application`/`test_profiles_and_selections`/`test_paper_api`（精简后 report 形状恒定）、
  `test_reconcile`/`test_services`/`test_main_line_cli`。
- 冒烟：`test_schema_mysql_smoke`（`QED_DB_NAME=qed_test` 时）7 表契约列随新形状更新。
- 文档：`test_documentation` 全绿（两份架构文档元数据/链接）。
- 门禁：`D:/software/anaconda3/envs/QED_env/python.exe -m pytest` 全量 + `ruff check` 全绿。

## 回滚

- 代码/文档：`git revert` 本轮提交即回退；`models.py` 改回后 `ensure_schema` 下次启动按旧形状重建。
- 磁盘表：本轮不动生产 `qed`；`qed_test` 若已 ALTER，从 W2 前备份 `mysqldump` 恢复。

## 收尾轮（2026-10-16 关闭）

- W1~W7 全部交付，五项结构裁决落地，两份架构文档与 ORM 模型同步。
- 完整门禁：全量 `pytest tests -q` **667 passed / 1 skipped**；`ruff check src tests scripts` All checks passed!；
  `qed-tracker --version` 0.5.0；`--json catalog list` `["math-qe"]`；`test_documentation.py` 9 passed；
  `git diff --check` 仅 CRLF 换行提示无空白错误。
- 测试同步面：`test_db_models`（download_state/meta/枚举/域宽 64）、`test_knowledge_repository`（两套迁移表）、
  `test_book_fetch`/`test_book_fetch_paper`/`test_book_api`/`test_knowledge_api`/`test_main_line_cli`/`test_reconcile`
  全部改读 `download_state`；`test_paper_application`/`test_profiles_and_selections` report `schema_version` 升 3。
- 生产遗留（转人工，D 类）：真实 `qed` 库上线新模型前须按红线顺序先 ALTER——`qt_books` 加 `download_state`/`meta`
  触发列集漂移（重建）、`qt_knowledge` 加 `meta`、`qt_selections` 折 payload（重建）、`qed_domain`/`qed_course`
  加 `meta` + `domain_id` 32→64（宽度漂移不被 `_table_drifted` 检测，须手工 `ALTER MODIFY`）。
  本轮只在代码 + `qed_test` 落地，生产未连接、未改动。
- 关闭处置：QED-076 行出 todo、入完成台账；本计划按 [ADR 0009](../adr/0009-closed-plan-archival.md) Retain 归档至 `history/baselines/`。
