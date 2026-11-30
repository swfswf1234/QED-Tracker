# 指南索引

状态：Current
最后更新：2026-11-30

- [本地开发环境](local-dev.md)：机器标识、Git/Python/端口约定与已确认的本机工具陷阱；只在指定机器生效。
- [操作指南](operations.md)：环境与本地配置、后台启动/停止服务、健康检查、知识探索（JSON 导入 / LLM 探索完整走查与冒烟实测记录）、`qed_llm_calls` 留痕回读与退出码。
- [开发指南](development.md)：事实分工与边界、环境速查与命令矩阵、开发流程（六步）、分支与提交、实现约束和验证门禁。

指南只保存当前可重复执行的步骤。稳定系统约束属于[架构](../architecture/index.md)或[设计](../design/index.md)（模型调用预算与能力包络见[探索管线设计](../design/exploration-pipeline.md)，模式语义钉见[服务管理设计](../design/service-management.md)），治理规则属于[规范](../standards/index.md)与根 [AGENTS.md](../../AGENTS.md)。

**维护契约**：`guides/` 默认由人类维护、agent 不主动整理（见[文档治理规范](../standards/doc-governance.md)）；[development.md](development.md)「开发流程」节由 `AGENTS.md` 的 AI 开发守则授权 agent 维护。
