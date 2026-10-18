# 架构文档索引

状态：Current
最后更新：2026-10-17

本目录保存当前系统结构、运行拓扑、数据不变量、共享表跨项目契约、代码与设计的映射关系。
文档分类与元数据规则见[文档治理规范](../standards/doc-governance.md)。

## 当前文档

| 文档 | 设计状态 | 实现状态 | 内容 |
| --- | --- | --- | --- |
| [系统总览](system-overview.md) | Accepted | Implemented | 职责边界、运行模式（独立/组件）、模块职责、数据布局、系统不变量与架构符合度 |
| [代码与设计映射表](code-map.md) | Accepted | Implemented | 受管代码与测试的映射唯一事实源 |
| [主链路架构](main-line.md) | Accepted | Implemented | 领域课程梳理 → 教材寻找 → 下载 → 人工验收的主链路体系 |
| [QED-Tracker API 设计文档（8901）](api.md) | Accepted（已确认） | Implemented | FastAPI 8901 主线 31 条路由按五组业务域（服务与任务/领域与课程/探索评估与采纳/教程/书籍与渠道）六要素契约 + 非主线 7 条附录一览（代码 38 条）；另含外部接口：Axiom-Flow 消费面（8902） |
| [数据库设计](database-design.md) | Accepted | Implemented | 本项目数据库设计正本：`qt_*` 五张专用表列级 DDL 与状态机（正本）+ `qed_domain`/`qed_course` 受托建表面（镜像，形状正本归根仓 master）+ `qed_knowledge_point`/`qed_llm_calls` 交互契约；含本项目表总览、命名空间拓扑、ER 与读写矩阵（[ADR 0012](../adr/0012-database-design-doc-consolidation.md) 合并原共享/专用两文） |

具体来源协议和持久化字段属于[下载管线设计](../design/download-pipeline.md)，Axiom HTTP 细节属于[架构 API](api.md)「外部接口：Axiom-Flow 消费面」。
