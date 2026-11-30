# 架构文档索引

本目录保存当前系统结构、运行拓扑、数据不变量、共享表跨项目契约、代码与设计的映射关系。
文档分类与元数据规则见[文档治理规范](../standards/doc-governance.md)。

## 文档导航

| 文档 | 内容 |
| --- | --- |
| [系统总览](overview.md) | 职责边界、运行模式（独立/组件）、模块职责、主链路组织、数据布局与系统不变量 |
| [代码与设计映射表](code-map.md) | 受管代码、设计关联与回归测试的映射 |
| [QED-Tracker API 设计文档（8901）](api-contracts.md) | 8901 服务、任务、领域与课程、探索评估与采纳、教程、书籍与渠道、论文探索契约，以及 Axiom-Flow 消费面 |
| [数据库实现与迁移说明](database-design.md) | Tracker 建表面与运行约束：`qt_*` 五表、`qed_domain`/`qed_course` 受托建表面与共享调用账；列清单/DDL 为实现镜像，全库列级设计正本在根仓库 [database-design.md](../../../docs/architecture/database-design.md) |

具体来源协议和持久化字段属于[下载管线设计](../design/download-pipeline.md)，Axiom HTTP 细节属于[架构 API](api-contracts.md)「外部接口：Axiom-Flow 消费面」。
