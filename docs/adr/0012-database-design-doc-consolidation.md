# ADR 0012：数据库设计文档合并回单文件（共享表降级为根仓正本镜像）

状态：Accepted
日期：2026-10-17
最后更新：2026-11-28
领域：工程治理
决策阶段：v1.0
取代：[ADR 0007](../history/adr/0007-database-docs-split-by-table-family.md)（数据库设计文档按表族拆分——本 ADR 撤销其拆分，合并回单一 `database-design.md`）
被取代：—

## 现行说明（2026-11-28）

本 ADR 的「Tracker 数据库说明合并为单文件」与「`qed_*` 只作受托建表镜像」继续有效。根仓库
[ADR 0035](../../../docs/adr/0035-unified-sixteen-table-database-design.md) 随后进一步集中全库设计权威，
因此决定2中「`qt_*` 五表由本文承载列级正本」已部分取代：当前全部 16 表的列级正本都在根数据库总设计，
Tracker 的 `database-design.md` 只保留建表实施形状、迁移顺序、运行约束与明确标注的实现镜像。

生产 `qed` 库 DDL 仍由人工窗口执行；设计集中不改变 Tracker 的表族实施所有权，也不授权自动迁移。
现行镜像边界见[数据库实现与迁移说明](../architecture/database-design.md)。

## 背景

ADR 0007（2026-09-07）把数据库设计文档按表族拆为 `database-shared-tables.md`（`qed_*`）与
`database-private-tables.md`（`qt_*`）两文，理由是「两表族的读者、同步节奏与变更主体不同」，
收益是缩小共享表对根仓库的同步面。

QED-076（2026-10-16）后前提变了：`qed_domain`/`qed_course` 的**结构所有权移交 QED-Engine 根仓库**，
本仓库降为**受托物理建表方**；根仓库 `docs/architecture/database-design.md` 已成为 `qed_*` 的
**形状正本**（八章单文件体裁，含 R1~R12 规则、全库总览、详细设计四件套），并登记 T7「对方两份
文档的唯一事实源声明改为镜像的请求待承接」。于是本仓库两文出现三处不再成立：

1. `database-shared-tables.md` 头部「本文件是 `qed_*` 设计文档落点」与「本项目不再为共享表事实源」
   冲突，应降级为**镜像**（形状指针指向根仓正本，本文只承载受托建表面事实）。
2. 拆分收益（缩小跨项目同步面）在共享表移交后消失，反而制造两处维护点、两种体裁。
3. 两文旧体裁与根仓 master 八章稳定文档体裁不一致，规则（R1~R12）无统一引用面。

2026-10-17 用户裁决：合并两文为一份新 `database-design.md`，归档旧两文，立新 ADR 取代 ADR 0007。

## 决定

1. **合并为单一 `docs/architecture/database-design.md`**（H1：数据库设计），采用根仓 master 八章
   稳定文档体裁（前言 / 遵循的规则 / 本项目表总览 / 整体架构 / 详细设计 / 与 QED-Engine 的交互与
   同步契约 / 变更与运维 / 守护与验证）。**整体架构章只写本项目需要使用的部分**，不照抄根仓全库
   21 表视角。
2. **表族定性三分**：
   - `qt_*` 五表：本文承载**列级正本**（完整四件套：用途→涉及模块→字段明细→建表语句）。
   - `qed_domain`/`qed_course`：本文只作**受托建表面镜像**——形状正本指针指向根仓 master 五章，
     本文不复述列语义，只承载 Tracker 真正拥有的事实（ORM 建表形状、`ensure_schema` 自愈、红线
     迁移、对齐 ORM 的等价展示 DDL）。
   - `qed_knowledge_point`/`qed_llm_calls`：本文**不建表、不定义形状**，只写交互契约（读坐标经
     8900 HTTP 透传 / 写调用账 local 直连的三项目可写例外）。
3. **旧两文归档** `docs/history/database-private-tables.md` 与 `docs/history/database-shared-tables.md`，
   状态改 Historical，头部加取代指针（指向新 `database-design.md` 与本 ADR），内部链接调 `../../` 深度。
4. **ADR 0007 处置**：加「被取代：ADR 0012」，状态维持 Absorbed（其决策曾由两文承接，现由新单文
   取代承接落点）；ADR 0005 决定①②（共享表文档归属、根仓登记同步点）随共享表移交一并由决定 2
   的镜像定性覆盖。
5. **历史引用不改写**（承 ADR 0011）：`docs/history/**` 与 `docs/trackers/completed.md` 内指向旧两文
   的指针保留原样；仅重定向活跃文档、代码 docstring 与测试白名单。

## 后果

- 好处：数据库设计一处维护、体裁与根仓 master 对齐；共享表定性如实反映「受托建表 + 根仓正本」；
  R1~R12 规则有统一引用面；镜像承接根仓 T7 请求。
- 成本：一次活跃侧引用重定向（约 24 处：AGENTS.md、architecture/design/standards 索引与正文、
  code-map、api.md、活跃 plans、源码 docstring 四处、守护白名单与 test_cli_architecture）；
  守护白名单需同步（去两旧文、加一新文 + 两归档文）。
- 风险：根仓库侧对本文的镜像指针需与根 master T7 承接状态对齐——以本 ADR 与新文六章「镜像承接
  声明」为准，根侧回执由其台账跟踪。

## 关联

- 关联标准：[文档治理规范](../standards/doc-governance.md)（一个事实一个维护位置、归档与删除两态）、
  [ADR 治理规范](../standards/adr-governance.md)
- 关联文档：[数据库设计](../architecture/database-design.md)（本轮产物）、
  根仓 `QED-Engine/docs/architecture/database-design.md`（`qed_*` 形状正本）
- 关联 ADR：[ADR 0007](../history/adr/0007-database-docs-split-by-table-family.md)（被取代）、
  [ADR 0006](0006-database-model-as-schema-rebuild.md)（模型即 schema 口径）、
  [ADR 0011](../history/adr/0011-artifact-placement-hygiene.md)（历史引用不改写）
- 承载任务：QED-077（[合并计划](../history/baselines/2026-10-17-database-design-doc-consolidation.md)，已按 ADR 0009 Retain 归档）
