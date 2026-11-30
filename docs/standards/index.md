# 规范索引

状态：Current
确认状态：已确认
最后更新：2026-11-28

QED-Tracker 工程标准固定为六份正文加本索引。Agent 路由见 [AGENTS.md](../../AGENTS.md)，
跨项目事实只链接根仓库正本。

| 标准 | 用途 | 关联测试 |
| --- | --- | --- |
| [文档治理规范](doc-governance.md) | 文档分类、确认状态、生命周期、元数据与归档 | `tests/test_documentation.py` |
| [ADR 治理规范](adr-governance.md) | ADR 准入、编号、状态、取代与归档 | `tests/test_documentation.py` |
| [代码规范](code-standards.md) | 代码风格、模块追溯、分层边界与依赖 | `tests/test_documentation.py`、`tests/test_data_layout.py` |
| [临时目录与数据存储规范](storage-conventions.md) | 运行产物、开发临时区、数据根写入与测试隔离 | `tests/test_data_layout.py`、`tests/test_download_inventory.py` |
| [测试架构与门禁](testing.md) | 测试分层、隔离、门禁组成与治理契约编写 | `tests/test_documentation.py` |
| [跨项目协作规范](cross-project-collaboration.md) | 需求承接、执行边界、诊断与验收回执 | 双方台账与回执记录 |

可重复操作步骤见[指南索引](../guides/index.md)，长期决定与理由见 [ADR 索引](../adr/index.md)。
