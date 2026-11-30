---
name: qed-closeout
description: Use when a QED task is implemented and gates pass — runs the full gate, closes the plan (Retain/Delete), moves todo to completed.md, and syncs design/architecture docs. Trigger on 收尾, 关闭任务, 任务完成, 收口.
---

# QED 任务收尾（门禁 → 关闭 → 同步）

声称完成前先调用 `verification-before-completion`，本技能负责流程性收尾。
判据正文只在[文档治理规范](../../../docs/standards/doc-governance.md)（元数据、归档与删除）与
`docs/trackers/todo.md`「规则」节（状态枚举、成功标准冻结、小 bug 承接），本技能只给步骤与指针。

## 1. 门禁全绿

运行当前仓库 `AGENTS.md`「标准映射」表中「开发/联调门禁」对应指南的「验证门禁」节全部命令，保留真实输出（各仓库命令不同，以本仓库指南为准）。

## 2. 逐条对照关闭

1. 打开该任务台账行，逐条核对行内事项与约束是否达成，把每条的达成证据写进主计划的过程记录节
   （带日期戳），不写回 todo 行。
2. 主计划的归档判定（Retain / Delete）按标准映射「文档治理」的归档与删除节（
   [ADR 0009](../../../docs/history/adr/0009-closed-plan-archival.md) 口径）：

   - **Retain（默认）**：关闭主计划正文移入 `docs/history/`（通常 `baselines/`），保留原文件名，不删除。
   - **Delete（例外）**：仅当计划内容已完全并入固定文档且无独立查阅价值、或用户明确指示删除时，
     且 Git 锚点有效后删除，不保留主计划。
   - 用户在任务关闭时可指定；未指定时按默认 Retain 建议，经用户确认后执行。

3. 两态均从 todo 移除该任务的唯一任务行，并在 `plans/index.md` 与 `docs/history/index.md` 登记去处。

## 3. 台账与文档同步

- 完成任务从 `todo.md` 原子移除并追加到 `completed.md`（关闭日期 + 结果 + 验证证据）；
  **不把进展写回 todo**。
- 顺带自查（判据见 todo「规则」节，守护见 `tests/test_documentation.py`）：状态枚举只用
  `待开始 / 进行中 / 待验收 / Blocked`；类别只用 `功能任务 / 修复任务 / 长期任务`；普通任务轮只放
  修复任务；成功标准经确认不改写；一任务只挂一个主计划，支撑计划归主计划所有；六标准、五 trackers、
  活跃/归档 ADR 精确集合与文档清单白名单保持同步。
- 检查涉及模块的 `architecture/`、`design/` 文档是否需增改删；契约变化同步对应文档。
- `design/` 三态梳理（Superseded 删除 / 存档移 `history/` / 有效保持）。
- 主线任务另按标准映射「文档治理」做文档一致性梳理。

## 4. 跨项目回执

跨项目任务向需求方回执：本仓库提交号 + 门禁输出 + 联调结果（按标准映射「跨项目协作」）。

## 5. git

未获用户明确要求不提交、不推送、不打标签。
