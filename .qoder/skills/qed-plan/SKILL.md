---
name: qed-plan
description: Use when a QED task needs an implementation plan in docs/plans/ — writes the plan following the task-lifecycle plan contract (metadata + sections). Trigger on 写计划, 建计划, plans, 实施计划.
---

# QED 实施计划编写

计划格式与治理以 `docs/trackers/todo.md`「规则」节（任务 schema 唯一正文）和
[文档治理规范](../../../docs/standards/doc-governance.md)「元数据」节为准；`AGENTS.md`
只提供变更分级边界。本技能只给执行步骤与指针。

## 步骤

1. 确认任务已按 `qed-intake` 定级并登记 todo。
2. 在 `docs/plans/` 建主计划文件，命名 `YYYY-MM-DD-<类型>-<slug>.md`（类型如 `req067`，全小写连字符）。
3. 声明必需元数据：`状态`、`任务类型`、`最后更新`、`关联 ADR`、`关联设计`、`关联 Tracker`、`归档判定`。
4. 写入必需章节：目标与成功标准、范围与非目标、前置条件、工作项、验证与验收、回滚、关闭与归档。
5. 计划 `状态` 只取[文档治理规范](../../../docs/standards/doc-governance.md)「元数据」节两套正交枚举的
   取值，不自造词：方案成熟度用设计状态 `Draft / Proposed / Accepted / Rejected / Superseded /
   Historical`，交付进度用实现状态 `Not Started / In Progress / Implemented / Verified / Blocked /
   Completed`。新建未评审记 `Draft`，用户裁决立项记 `Accepted`，收口经 `qed-closeout` 判 `Completed`；
   取消或被取代分别落 `Superseded` 与「归档判定」节说明。`Blocked` 必须写阻塞证据、恢复条件、责任位置。
6. 在 `docs/trackers/todo.md` 由**该任务的唯一任务行**登记唯一主计划链接与状态，统一六列
   `ID | 类别 | 优先级 | 状态 | 任务描述 | 成功标准`；类别用 `功能任务 / 修复任务 / 长期任务`，
   状态用 `待开始 / 进行中 / 待验收 / Blocked`，不另设镜像行。
7. 主计划不复制判据条目：「目标与成功标准」节只写目标陈述 + 指向台账行的指针；执行进展、取证与
   裁决记录逐条写入壳的过程记录节（带日期戳），不写回 todo 行（todo「规则」节「成功标准冻结」）。
8. **一个目标任务一份主计划**：子任务（`QED-050-A`、`QED-067-1` 等）默认共用目标任务的主计划；
   只有升格为独立任务并登记独立 ID 后才建自己的主计划。调研、实测与历史证据只作支撑材料，
   由主计划引用，不直接挂台账、不单独承载任务状态。

## 指针（细则正文在本仓 AGENTS.md、todo「规则」节与文档治理规范，此处不重述）

- 任务分类与状态枚举、功能轮 / 普通修复轮 / 长期单表、成功标准冻结、子任务拆分、
  小 bug 承接（滚动缺陷台账）→ `docs/trackers/todo.md`「规则」节；变更分级边界 →
  `AGENTS.md`「变更分级与边界」。
- 两套正交枚举（设计状态 / 实现状态）、`Blocked` 三要素、确认状态 →
  [文档治理规范](../../../docs/standards/doc-governance.md)「元数据」与「确认状态」节。
- 机械防线＝`tests/test_documentation.py`（文档清单白名单、一任务一主计划、支撑计划归主计划所有）；
  步骤 3~4 的元数据与章节清单是本仓不设独立任务生命周期标准时的**本仓事实**，根侧同名技能
  指向其 `docs/standards/task-lifecycle.md`（REQ-124 R3 差异类③）。
- 计划只链接事实源，不复制通用命令、设计正文、实验结果或逐日工作日志；待评审设计内容随计划
  承载，用户确认后按标准映射「文档治理」以稳定名称迁入 `docs/design/`。
- 关闭时按 `qed-closeout` 做 Retain/Delete 两态判定。
