# ADR 0013：治理标准与台账事实边界收敛

状态：Accepted
日期：2026-11-28
最后更新：2026-11-28
领域：工程治理
决策阶段：v1.0
取代：—
被取代：—

## 背景

QED-Tracker 现有五份标准已覆盖文档、ADR、测试、跨项目协作和本地环境，但代码约束仍散落在 AGENTS，产物落位混在本地环境文档，标准索引又保存了与 Tracker 自有 ADR 流程冲突的根仓库规则。trackers 中 todo、project-status 与 roadmap 重复任务和状态，project-status 还保存服务表、历史里程碑与测试数。

用户确认采用 Tracker 自有治理：参照根仓库的标准体裁，但只控制本仓库；QED-Tracker 与 Axiom-Flow 不引入本地 `goals/`，服务目标分别由根仓库 8901/8902 目标稿承载。本轮由长期任务 QED-089 承载，不新增任务，不修改根仓库、Axiom-Flow 或业务代码。

## 决定

1. **标准集合固定为 6+index**：`doc-governance`、`adr-governance`、`code-standards`、`storage-conventions`、`testing`、`cross-project-collaboration`。`local-dev` 迁入 `guides/`，机器事实与通用落位规则分离。
2. **不建立独立任务生命周期标准**：六列台账、三类任务、四状态、一任务一主计划与成功标准冻结继续以 `docs/trackers/todo.md`「规则」为唯一 schema；AGENTS 与技能只保留指针。
3. **标准索引只导航**：Tracker 的实质规则变化由 Tracker ADR 决策；根标准只作为上游结构参照，跨项目事实只链接根正本，不复制正文。
4. **trackers 固定五份**：todo 管执行，completed 管关闭，project-status 只管总体阶段，roadmap 只管未立项方向，index 只导航。roadmap 不得保存任务 ID、状态、负责人、勾选或已实现事实，也不替代服务目标。
5. **Tracker 不建本地 goals**：服务能力目标链接根仓库 `docs/goals/8901-qed-tracker.md`；本轮确认 Axiom-Flow 同样以根 8902 目标稿为服务目标，不在子项目复制 goals 正文。
6. **ADR 去向**：0001、0006、0010、0012 保持 Accepted 并补充现行实现或部分改判说明；0011 的 D1～D4 迁入 storage 标准且 D5 已完成后，经用户确认转 Absorbed 并归档；0002～0009 保持归档。
7. **QED-089 扩为六面**：在 architecture、guides、trackers、design、plans 基础上增加 standards；S2 保持不变，roadmap 以薄文件形式保留。
8. **机械守护同批更新**：先改 `tests/test_documentation.py` 并观察红灯，再迁移文档；守护固定标准与 tracker 集合、元数据、project-status 上限、roadmap 无任务事实、index 纯导航和活跃判据保值。

## 后果

- Tracker 形成与本仓库规模匹配的治理面，不再机械复制根仓库五类任务、父锚、执行槽或本地 goals。
- 标准、台账、ADR 与导航各自只有一个事实维护位置，跨项目规则通过链接保持同源。
- ADR 活跃区保留仍有活约束或需常反查理由的决定，已完成的一次性落位裁决进入历史。
- 文档迁移涉及文件移动与精确白名单变化，必须按 TDD 红绿顺序执行，并以完整门禁收口。

## 关联

- 承载：[QED-089 大版本文档检验、整理与优化](../plans/2026-11-27-qed089-version-documentation-review.md)
- 正本：[规范索引](../standards/index.md)、[Tracker 索引](../trackers/index.md)、[文档治理规范](../standards/doc-governance.md)、[ADR 治理规范](../standards/adr-governance.md)
- 前序：[ADR 0004](../history/adr/0004-standards-governance-alignment.md)、[ADR 0010](0010-absorbed-adr-archival.md)、[ADR 0012](0012-database-design-doc-consolidation.md)
- 根仓库边界：[ADR 0035](../../../docs/adr/0035-unified-sixteen-table-database-design.md)、[ADR 0040](../../../docs/adr/0040-standards-boundary-guides-and-subproject-git.md)、[ADR 0041](../../../docs/adr/0041-task-ledger-and-service-goals-fact-boundary.md)
- 服务目标：[8901 QED-Tracker](../../../docs/goals/8901-qed-tracker.md)、[8902 Axiom-Flow](../../../docs/goals/8902-axiom-flow.md)
- 守护：`tests/test_documentation.py`
