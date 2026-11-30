<!-- HIST-SUMMARY
任务ID：QED-077
主题：2026-10-17-database-design-doc-consolidation
结论：Historical
关闭日期：2026-10-17
承接文档：数据库设计（本轮产物）、根仓 QED-Engine/docs/architecture/database-design.md（qed_* 形状正本）
-->

# 数据库设计文档合并（两文归一 + 镜像根仓共享表正本）（database-design-doc-consolidation）

状态：Historical（2026-10-17 QED-077 关闭；关闭结果见[完成台账](../../trackers/completed.md)）
任务类型：Plan
最后更新：2026-10-17
关联 ADR：[ADR 0012](../../adr/0012-database-design-doc-consolidation.md)（本轮新立，取代 ADR 0007 拆分决定）、[ADR 0006](../../adr/0006-database-model-as-schema-rebuild.md)（模型即 schema）、[ADR 0007](../adr/0007-database-docs-split-by-table-family.md)（被取代）、[ADR 0011](../../adr/0011-artifact-placement-hygiene.md)（历史引用不改写）
关联设计：[数据库设计](../../architecture/database-design.md)（本轮产物）、根仓 `QED-Engine/docs/architecture/database-design.md`（`qed_*` 形状正本）
关联 Tracker：QED-077（关闭后已出 todo、入[完成台账](../../trackers/completed.md)）
归档判定：Retain（承载文档合并裁决、镜像定性与引用重定向口径）

## 背景与动机

QED-076 收口后，`qed_domain`/`qed_course` 的**形状正本**已移交根仓
`QED-Engine/docs/architecture/database-design.md`（承接其 T7「对方两份文档的唯一事实源声明改为
镜像的请求待承接」）。本仓库现有两份数据库设计文档（`database-shared-tables.md` /
`database-private-tables.md`，ADR 0007 按表族拆分的产物）出现三处不再成立：

1. **共享表定性过时**：`database-shared-tables.md` 头部仍声明「本文件是 `qed_*` 设计文档落点」，
   与「本项目不再为共享表事实源、根仓为形状正本」冲突——应降级为**镜像**。
2. **两文拆分与根仓单文件形态背离**：根仓已合并为单一 `database-design.md`（八章正本），本仓库
   按表族拆两文的收益（缩小跨项目同步面）在共享表移交后不再成立，反而制造两处维护点。
3. **样式与规则未对齐**：根仓 master 采用「前言 / 遵循的规则 R1~R12 / 全库总览 / 整体架构 /
   详细设计四件套 / 同步契约 / 变更运维 / 守护」八章稳定文档体裁；本仓库两文仍是旧体裁。

2026-10-17 用户裁决：**合并现有两文档为一份新 `docs/architecture/database-design.md`，归档旧两文，
立新 ADR 取代 ADR 0007**；整体架构章**只写本项目需要使用的部分**（不照抄根仓全库视角）。

## 裁决与定性（2026-10-17 用户裁决）

| # | 对象 | 裁决 | 落地 |
| --- | --- | --- | --- |
| 1 | 文档形态 | 两文合并为单一 `docs/architecture/database-design.md`，取代 ADR 0007 拆分 | 新文八章体裁；旧两文归档 `docs/history/` |
| 2 | 共享表定性 | 本项目**不再为共享表事实源**；根仓 master 五章为 `qed_*` 形状正本 | `qed_domain`/`qed_course` 在本文只作**受托建表面镜像**（ORM 建表 + 自愈 + 红线迁移 + 等价展示 DDL），不复述列语义 |
| 3 | 私有表定性 | `qt_*` 五表仍由本文承载**列级正本** | 完整四件套（用途→涉及模块→字段明细→建表语句） |
| 4 | 交互表 | `qed_knowledge_point`/`qed_llm_calls` 本项目不建表、不定义形状 | 只写交互契约（读坐标经 8900 HTTP / 写调用账 local 直连） |
| 5 | 整体架构章 | 只写本项目所需架构部分，不照抄根仓全库 21 表视角 | 命名空间拓扑（Tracker 视角）+ 本项目段数据主线 + 7 表 ER + 读写矩阵 + 角色分类，均裁剪到本项目域 |
| 6 | ADR | 新立 ADR 0012 记录合并决定，取代 ADR 0007 | ADR 0007 加「被取代：0012」，状态维持 Absorbed |
| 7 | 历史引用 | history/baselines 与 history/adr 内的旧指针**不改写** | 依 ADR 0011「历史引用不改写」；仅重定向活跃文档/代码/测试 |

## 新文档章节骨架（八章，四章裁剪）

```
一、前言            Tracker=PDF 获取前置；本文域=5 私有正本 + 2 受托建表镜像 + 2 仅交互；数据分层
二、遵循的规则      引根仓 master R1~R12 为正本，列出对 Tracker 生效的约束面（不复述全文）
三、本项目表总览    Base.metadata 7 张声明表 + 2 仅交互表；所有权/一行=/正本指针一览
四、整体架构（裁剪）
   4.1 命名空间与访问拓扑（Tracker 视角：直连 qt_* + 受托建表 qed_* / HTTP 透传 8900）
   4.2 本项目段数据主线（发现与下载 → 交根侧 knowledge_point 的引用键）
   4.3 关系视图（7 表 ER + 四条跨界引用）
   4.4 读写矩阵（8901/8900/8902/8903 四列，裁剪到本文 9 表）
   4.5 表角色分类
五、详细设计
   5.1~5.5  qt_* 五表完整四件套（正本）
   5.6~5.7  qed_domain/qed_course 受托建表面（镜像 + 等价展示 DDL）
   5.8      qed_knowledge_point/qed_llm_calls 仅交互契约
六、与 QED-Engine 的交互与同步契约（R2 HTTP 透传 / R3 变更先经根登记 / llm_calls 三项目可写 / 镜像承接声明）
七、变更与运维（ADR 0006 自愈、红线迁移、生产 qed D 类人工窗口、ensure_schema (0,0)）
八、守护与验证（test_db_models/test_schema/test_schema_mysql_smoke/test_documentation；受托建表比对=列名·列序·类型·可空性）
```

## 引用重定向面（活跃侧，~24 处）

代码：`src/qed_tracker/api/main.py`、`db/knowledge_repository.py`、`db/models.py`、
`scripts/qed068_alter_book_kind.py`、`tests/test_cli_architecture.py`、`tests/test_documentation.py`。
文档：`AGENTS.md`、`docs/architecture/{index,api,code-map,system-overview}.md`、
`docs/design/{index,download-pipeline,service-management,exploration-pipeline,knowledge-import,main-line-curriculum}.md`、
`docs/standards/{doc-governance,cross-project-collaboration}.md`、`docs/adr/{index,0006}.md`、
活跃 plans（`2026-09-28-bailian-retire-local-only`、`2026-09-29-llm-dual-link-prompt-ledger`、
`2026-09-14-download-channel-evaluation`）。
**不改写**：`docs/history/**`（baselines/index/adr）、`docs/trackers/completed.md`（历史闭环记录）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 治理脚手架：todo QED-077 行 + 本计划 + ADR 0012 | 完成 |
| W2 | 新建 `docs/architecture/database-design.md`（合并两文，四章裁剪，八章体裁） | 完成 |
| W3 | 归档两旧文至 `docs/history/`，状态 Historical + 取代指针（architecture/→history/ 同深度，无需调链接） | 完成 |
| W4 | 全仓活跃引用重定向（代码/文档/测试；history 不改写） | 完成 |
| W5 | 守护白名单 + 各 index 同步（architecture/index、design/index、history/index、adr/index、plans/index） | 完成 |
| W6 | 门禁：pytest 全量 + ruff + test_documentation 全绿 | 完成 |

## 验证与验收

- 文档守护：`tests/test_documentation.py` 全绿（新文登记、旧两文转 history、链接不断、元数据齐）。
- 单元：`test_db_models`/`test_schema`/`test_cli_architecture` 不受影响（仅 docstring 指针改动）。
- 引用清零：`rg "database-(private|shared)-tables" --glob '!docs/history/**' --glob '!docs/trackers/completed.md'`
  在活跃侧命中数为 0（history 与 completed 的历史指针保留）。
- 门禁：`D:/software/anaconda3/envs/QED_env/python.exe -m pytest` 全量 + `ruff check src tests scripts` 全绿。

## 执行结果（2026-10-17）

- W1~W6 全部完成。门禁：`ruff check src tests scripts` All checks passed；`pytest` 全量 **667 passed, 1 skipped**（skip = MySQL 冒烟默认跳过）；`tests/test_documentation.py` 9/9 全绿。
- 活跃侧旧指针清零：`architecture/database-(private|shared)-tables` 仅剩 `docs/history/**` 冻结记录（链接豁免、ADR 0011 不改写）；`completed.md` 三处台账链接随文件迁移改指 `../history/`（纯路径修复，叙述未改）。
- ADR 0012 取代 ADR 0007 双向元数据同步：0007 状态 Absorbed→Superseded、被取代=0012、承接落点改指合并后归档；adr/index.md 登记 0012 行 + 下一编号 0013 + 0005/0007 落点更新。
- 待用户收口（qed-closeout）：todo QED-077 行移 completed.md、计划按 ADR 0009 归档判定（Retain）。

## 回滚

- 代码/文档：`git revert` 本轮提交即回退；两旧文从 `docs/history/` 移回 `docs/architecture/`，
  白名单与 index 反向同步。
- 无磁盘表/数据改动（纯文档轮），无数据库回滚面。
