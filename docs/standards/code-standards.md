# 代码规范

状态：Current
确认状态：已确认
最后更新：2026-11-28
治理对象：QED-Tracker 代码风格、模块追溯、分层边界、错误与日志、依赖声明及实现同步
依据：[ADR 0013](../adr/0013-governance-standards-and-trackers-convergence.md) 与本仓库既有实现约束
关联测试：`tests/test_documentation.py`、`tests/test_data_layout.py`

## 目的与边界

本标准只约束 QED-Tracker 仓库。代码、设计与测试映射的唯一事实源是
[code-map](../architecture/code-map.md)；测试分层与隔离归[测试架构与门禁](testing.md)，
临时目录与数据落位归[临时目录与数据存储规范](storage-conventions.md)，可复制命令归
[开发指南](../guides/development.md)。本标准不复制上述正文，也不引入根仓库前端或其他服务的代码约束。

## 强制规则

### 通用与模块追溯

- 中文交流与必要注释；标识符、API 字段和外部协议名保留英文，文件使用 UTF-8 与 LF。
- Python 模块、函数与变量使用 `snake_case`，类使用 `PascalCase`，常量使用 `UPPER_SNAKE`，
  内部符号以 `_` 开头。
- 所有受管且非豁免模块（`__init__.py`、`__main__.py` 与无业务语义的极短文件豁免）必须在
  code-map 恰好登记一次，声明层级职责、状态、设计关联与关联测试。
- 新增、移动、删除模块或改变职责时，同一变更内同步 code-map、关联设计和测试；修改前先搜索
  旧路径，确认无残余引用。本仓库不强制 Python 文件头 DesignRef。

### Python 与静态检查

- 语言基线为 `pyproject.toml` 的 `requires-python = ">=3.12"`。
- Ruff 配置以 `pyproject.toml` 为准：`target-version = "py312"`、`line-length = 120`、
  `lint.select = ["E", "F", "I", "B", "UP"]`、`ignore = ["E501"]`。
- 公开函数与路由使用类型标注；外部请求经 Pydantic 模型校验，领域输入在服务边界校验。
- 不吞异常；领域错误经既有异常映射为稳定 HTTP 状态与错误码，错误信息不得包含密钥或完整敏感载荷。
- 日志包含可定位的模块与关键参数，不打印密钥、完整模型载荷或用户数据正文。

### 分层与业务边界

- API 路由负责参数校验、任务编排和错误映射；下载、登记、探索与数据库逻辑经应用服务或仓库层执行。
- 来源适配器只搜索和解析下载地址；文件写入、重试、校验、哈希与去重必须经通用服务。
- 冻结目录自动下载保持严格匹配；不确定候选不得自动落盘。
- 模型只生成检索计划与可审阅评估，不直接下载，不把判断写入资源事实；判断只留痕于
  `qt_sources` 与 `qed_llm_calls`，下载与登记由确定性服务执行。
- Axiom-Flow 上传默认不解析，只有显式 `--parse` 才创建可能产生费用的任务。
- 密钥只存 `.env`，不下发、不进入日志、异常或响应；TLS 校验默认开启，仅用户显式配置可关闭。

### 依赖与公开契约

- 后端依赖唯一事实源为 `pyproject.toml`，不隐式 import 未声明包；构建后端与包数据配置随该文件维护。
- 修改公开 CLI、配置、目录 schema、资源 schema 或 Axiom 契约时，同一变更内同步当前设计、指南与测试。
- 变更超出已确认设计或承载计划范围时，先回文档面补设计并取得裁决，不顺手扩展实现。

## 执行与门禁

- 修改前在 code-map 定位职责、设计关联与定向测试；契约变化先完成适用 ADR 或设计，再同步实现与映射。
- 文档治理守护运行 `tests/test_documentation.py`；数据布局与运行产物边界由
  `tests/test_data_layout.py`、`tests/test_service_scripts.py` 守护。
- 完整测试、Ruff、CLI 与 catalog 冒烟命令见[开发指南](../guides/development.md)，全部通过方可声称完成。

## 变更与取代

改变语言基线、静态检查配置、分层边界、允许与禁止清单、code-map 事实源地位或受管范围时，先按
[ADR 治理规范](adr-governance.md) 新增 ADR。模块清单、DesignRef、措辞与链接的普通同步可直接修改。
