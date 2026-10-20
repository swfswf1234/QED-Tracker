---
name: qed-intake
description: Use when starting any task in QED-Engine / QED-Tracker / Axiom-Flow — reads required docs, classifies the change level (变更分级), sets up todo/plans before coding. Trigger on 接任务, 任务开始, 定级, 立项.
---

# QED 任务进场（读必读 → 定级 → 立项）

任务动手前的统一入口。**未定级不实施**；无法判定时询问用户。
登记与收口细则的事实源在本仓库 `AGENTS.md`「变更分级与边界」表与 `docs/trackers/todo.md`
「规则」节（本仓库暂无独立任务生命周期标准），本技能只给步骤与指针。

## 1. 读必读文档

读当前仓库 `AGENTS.md`，按其「标准映射」表定位并阅读：项目状态快照、本地环境、文档治理、
任务生命周期，以及本任务涉及的 `architecture/` 文档与模块映射（code-map）。

## 2. 定级

按 `AGENTS.md`「变更分级与边界」表判定变更对象属于大修改 / 阻止项 / 小修改 / 先立 ADR / 豁免；
判据只在该表，本技能不复述。无法判定或涉及改判他轮归属时询问用户。
任务分类（Plan / Defect / Validation / Candidate）与状态枚举见 todo「规则」节。

## 3. 立项

1. **先找承载再新建**：绑定 `plans/` 主线的任务 → **本期计划**表；一行一事、可长期滚动的小额
   事项（含滚动台账类）→ **普通任务轮**表，不建专项计划；持续进行的长期工作 → **长期任务**
   清单，不绑 `plans/`。分层与状态枚举判据见 todo「规则」节。
2. **一任务一行一壳**：大修改在 `docs/trackers/todo.md` 建唯一任务行，并在 `docs/plans/`
   建其唯一计划壳（见 `qed-plan`），不为一个任务发两个 ID。
3. **行的写法**：事项与成功标准一经用户评审确立即冻结、不得改写；口径变化只能新建子任务或
   普通任务轮行承载新口径，并在关联计划/台账登记改判理由；过程与细节一律写入 `docs/plans/`，
   不进表。
4. **子任务拆分**：可按阶段/契约拆子任务（如 `QED-050-A~E`、`QED-067-1~5`），默认共用目标任务的
   一份主计划（计划是状态事实源），仅当需要独立评审口径时才建专表计划并在 todo 关联。
5. **小 bug 不另起任务行**：修复级小 bug 登记进普通任务轮滚动缺陷台账（当前为 QED-070
   `plans/2026-09-14-bugfix-ledger.md`）作子项闭环；只有涉及契约/架构变更或需独立评审时才升格
   为本期计划任务。
6. 跨项目需求按标准映射「跨项目协作」承接登记；豁免级直接实施，以差异与验证记录承接。

定级与立项完成后进入实现（`qed-implement`）。

## 指针

- 判据正文：`AGENTS.md`「变更分级与边界」表；`docs/trackers/todo.md`「规则」节（任务分类与状态
  枚举、任务分层、成功标准冻结、子任务拆分、小 bug 承接）。
- 机械守护：`tests/test_documentation.py`（文档清单白名单、`docs/plans/` 每份文件必须被 todo 引用）。
- 相对根仓库同名技能的差异（REQ-124 R3 允许的三类）：① 本仓标准映射的「任务生命周期」内联于
  AGENTS.md 与 todo「规则」节，无 `docs/standards/task-lifecycle.md`；② 本仓守护为
  `tests/test_documentation.py`，无根侧契约守护；③ 本仓特有判据＝三层承载表与 QED-070
  滚动缺陷台账。
