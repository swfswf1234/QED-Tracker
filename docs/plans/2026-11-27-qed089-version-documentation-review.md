# 大版本文档检验、整理与优化（qed089-version-documentation-review）

状态：Accepted
实现状态：In Progress
确认状态：已确认
任务类型：长期任务
最后更新：2026-11-28
需求方：用户
目标项目：QED-Tracker
评审方：用户
关联 Tracker：QED-089
归档判定：长期滚动，无终态；每轮执行证据保留

## 目标与成功标准

目标：参照 QED-Engine REQ-050，在每轮大版本收口前检验、整理和优化文档体系，使文档结构、治理、任务状态与代码事实不漂移。成功标准唯一正本见[待办列表](../trackers/todo.md)的 QED-089 行。

## 范围与非目标

- 六面梳理面：`architecture/`、`standards/`、`guides/`、`trackers/`、`design/`、`plans/`。
- 检查元数据、确认状态、ADR 承接、链接、代码映射、任务与计划索引、历史归档和临时目录边界。
- 本轮执行治理收敛：标准整理为 6+index，台账固定为 index/todo/completed/project-status/roadmap 五份，roadmap 只留未立项方向；不展开业务代码或无关文档清理。
- 不修改 QED-Engine 或 Axiom-Flow，不访问真实数据根，不提交 Git。
- 不重写历史 ADR 与已完成任务证据；发现陈旧指针时在现行文档更正并保留历史事实。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 台账重构 demo | 六列轮次台账、四枚长期任务、普通轮仅修复、本地资源前置；到用户确认后进入全量文档轮 | 已完成，用户已确认并继续执行 |
| W2 六面检验 | 按版本末期检查清单核对 architecture、standards、guides、trackers、design、plans，登记问题与归属 | 本轮 standards/trackers/ADR 治理收敛完成；architecture/design/guides/plans 随步同步，长期任务继续滚动 |
| W3 整理优化 | 修正过期指针、状态、链接、确认状态与冗余历史，运行文档和完整门禁并留存记录 | 本轮迁移、指针清理与完整门禁已完成；长期任务继续滚动 |

## 过程与证据

- 2026-11-27：用户要求先梳理台账，确认后再进行整轮文档检验、整理与优化；本主计划据此承载 W1，不提前展开 W2/W3。
- 2026-11-27：核对发现 QED-039 已于 2026-09-01 关闭，现行文档治理正文仍残留 QED-039 长期指针；新增长期任务使用 QED-089，不复用已关闭编号。历史 ADR 与完成台账不改写。
- 2026-11-27：台账迁移保持 QED-085、QED-086、QED-070、QED-087 的冻结判据不变，只调整承载轮次与六列呈现。
- 2026-11-27：W1 验证通过——文档契约定向 2 passed、`tests/test_documentation.py` 10 passed、全量 pytest 828 passed / 1 skipped、Ruff clean、CLI 版本 0.5.0 与 catalog 冒烟通过、`git diff --check` 无输出；未提交 Git。
- 2026-11-27：用户要求统一为「一个任务对应一个主计划」。先改 `tests/test_documentation.py` 守护并观察预期红灯（QED-085 同时挂主计划与支撑文档），再将 QED-085/QED-086 的台账行收敛为唯一主计划；QED-079 与 LLM 链路遗留文档转为其主计划所有的支撑材料，定向守护 2 passed。
- 2026-11-27：同步 `plans/index.md`、任务治理规则与四件套技能说辞：主计划承载任务状态，支撑材料不独立挂台账；现行文档中的「计划壳」「todo 证据列」「todo 镜像」统一为「主计划」「主计划过程与证据节」「todo 任务行」，历史 ADR 与完成台账保持原貌。
- 2026-11-28：用户批准治理收敛方案并明确“现在开始优化”。QED-089 S1 由五面正式改判为六面，增加 `standards/`；旧判据“architecture、guides、trackers、design、plans 五面梳理”，新判据“architecture、standards、guides、trackers、design、plans 六面梳理”。S2 保持不变，roadmap 保留为只含未立项方向的薄文件。
- 2026-11-28：新增 [ADR 0013](../adr/0013-governance-standards-and-trackers-convergence.md)，固定 6+index 标准、五份 trackers、no-local-goals、ADR 0011 吸收归档及 0001/0006/0010/0012 保留并补现行说明。本轮不改根仓库、Axiom-Flow 或业务代码，不执行子项目 git。
- 2026-11-28：治理收敛落地并完成红绿取证。先改 `tests/test_documentation.py` 后取得预期红灯 `5 failed, 10 passed`；迁移 standards/trackers/ADR 后修正两处测试误判（索引不要求链接自身、端口检查排除 Markdown 链接目标），最终文档契约 `15 passed`。同步 AGENTS、CLAUDE、README、docs/guides、code-map、Qoder 技能与活跃 plans 的旧指针；`local-dev.md` 迁入 guides，ADR 0011 转 Absorbed 并归档，历史正文不改写。
- 2026-11-28：完整门禁串行通过（QED_env 3.12、`PYTHONUTF8=1`、cwd=QED-Tracker）：`pytest tests -q` **833 passed / 1 skipped / 9 warnings**（68.64s，警告均为 SQLAlchemy datetime adapter deprecation）；`ruff check src tests scripts` **All checks passed!**；`python -m qed_tracker.cli --version` **qed-tracker 0.5.0**；`--json catalog list` **`["math-qe"]`**。未执行子项目 git、未访问真实数据根、未提交或推送。QED-089 为长期滚动任务，本轮不关闭。

## 验证与验收

每轮先运行 `tests/test_documentation.py`，再按[开发指南](../guides/development.md)运行完整门禁。W1 还须核对每个活跃主计划被 todo 唯一引用、支撑计划被主计划引用、长期任务只有一张表、普通轮只有修复任务、旧判据逐字保值。W2/W3 已于 2026-11-28 经用户批准执行，本轮按六面范围迁移并留存红绿证据。

## 回滚

文档变更以 Git diff 留痕；需要回退时仅撤回本轮明确修改的文件，不覆盖其他会话 WIP，不移动或删除历史文件。

## 关闭与归档

本任务为长期滚动任务，无单一终态；每轮证据保留在本主计划，版本收口时更新任务说明与计划索引，不移入完成台账。
