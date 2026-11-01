# QED-Tracker 文档索引

状态：Current
最后更新：2026-10-23

本文件只负责导航。项目定位和快速使用见[根 README](../README.md)，Agent 工作入口见 [AGENTS.md](../AGENTS.md)。

| 文档域 | 内容 | 入口 |
| --- | --- | --- |
| `architecture/` | 当前系统边界、模块拓扑、数据不变量与共享表跨项目契约 | [架构索引](architecture/index.md) |
| `design/` | 主链路与四条管线的能力设计（主链路/探索/知识录入/下载/论文发现）、服务运行管理中心、数据设计契约；每篇职责边界见设计索引（职责登记处，ADR 0008） | [设计索引](design/index.md) |
| `standards/` | 工程治理规则（文档治理、ADR 治理、测试门禁、跨项目协作、本地开发环境） | [规范索引](standards/index.md) |
| `adr/` | 影响长期约束的架构决策登记 | [ADR 索引](adr/index.md) |
| `guides/` | 可重复执行的用户操作和开发门禁 | [指南索引](guides/index.md) |
| `plans/` | 尚未关闭的跨模块实施计划 | [计划索引](plans/index.md) |
| `trackers/` | 有状态待办、完成台账、项目状态快照与无状态路线图 | [Tracker 索引](trackers/index.md) |
| `knowledge/` | 知识体系标准答案数据（领域/课程 JSON，QED-050）＋ 来源载体台账（人工确认队列） | [来源载体台账](knowledge/source-carriers.md)（其余为数据文件，不设导航） |
| `history/` | 旧系统与 Math-QE 的选择性历史基线，以及已承接归档 ADR（`history/adr/`） | [历史索引](history/index.md) |

跨项目契约（端口、环境变量、dataset 布局）以 QED-Engine 根仓库 `docs/` 为准。当前运行事实最终以代码和测试为准。历史文档只解释背景，不提供当前命令或实现依据。
