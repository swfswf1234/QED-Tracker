# 临时目录与数据存储规范

状态：Current
确认状态：已确认
最后更新：2026-11-28
治理对象：QED-Tracker 仓库运行产物、开发临时文件、数据根过程数据、JSON 元数据边界与测试隔离
依据：[ADR 0013](../adr/0013-governance-standards-and-trackers-convergence.md)、[ADR 0011](../history/adr/0011-artifact-placement-hygiene.md)
关联测试：`tests/test_data_layout.py`、`tests/test_download_inventory.py`、`tests/test_service_scripts.py`

## 目的与边界

本标准只规定 QED-Tracker 如何写入共享数据根和本仓库临时面。共享数据根的目录契约归根仓库
[dataset 目录约定](../../../docs/design/dataset-conventions.md)，配置变量归
[统一配置设计](../../../docs/design/project-configuration.md)，表结构归
[数据库设计总纲](../../../docs/architecture/database-design.md)。本标准只链接这些正本，不复制跨项目正文。

## 强制规则

### 数据根与元数据

- 数据文件经 `QED_DATA_ROOT` 指向共享数据根，不进入版本控制；本机当前值见
  [本地开发环境](../guides/local-dev.md)。
- 下载与导入内容按根契约先写临时区，校验通过后原子落入 `raw/`；`raw/` 文件不可变，
  改名、删除或替换前需登记并同步数据库内容身份。
- 状态、登记与留痕类元数据以数据库为唯一事实源；不在 dataset 内新建资源 JSON 岛。
  既有知识正本例外按根契约执行，状态事实仍在数据库。
- 不隐式扫描、移动或删除用户数据根内的 PDF；真实数据操作需人工窗口与明确范围。

### 仓库运行产物

| 产物类别 | 唯一落位 | 约束 |
| --- | --- | --- |
| 服务运行产物（pid、mode、stderr、应用日志） | 仓库 `logs/` | 只收服务运行面；开发临时与取证文件不得入内 |
| 开发临时文件（探针、捕获输出、一次性编辑脚本） | 仓库 `tmp/` | 已忽略且不进入门禁收集面；用完清理，不充当长期证据库 |
| 重要过程数据（用户输入件、真实模型试运行、回填举证） | `QED_DATA_ROOT/tmp/qed-tracker/` 分桶 | 按任务或用途分桶；采纳内容按 tmp→raw 原子落盘 |

- 证据结论与索引写入对应 `docs/plans/` 承载壳；`tmp/` 与数据根临时桶不替代计划、台账或审计。
- 仓库根、`scripts/` 与源码目录不得散落运行日志、pid 或一次性快照。
- 历史文档与已关闭基线保留当时落位记载；活跃文档和计划按本标准书写，不批量改写历史正文。
- ADR 0011 的存量清扫已由 QED-075 完成，本标准不保留一次性删除清单。

### 测试隔离

- 自动测试只使用临时目录，不读取或修改真实数据根，不写运行数据库。
- 默认测试不访问公网、不要求 API key、不调用外部模型；真实连通性由人工检查并记录。
- MySQL 冒烟默认 skip，仅人工显式触发且只允许测试库。

## 执行与门禁

- 数据布局、资源岛退役与 staging 行为由 `tests/test_data_layout.py`、
  `tests/test_download_inventory.py` 等定向测试守护；服务日志与 pid 落位由
  `tests/test_service_scripts.py` 守护。
- 目录或落位语义变化先按[ADR 治理规范](adr-governance.md) 立 ADR，再同步实现、设计与测试。
- 完整门禁命令见[开发指南](../guides/development.md)。

## 变更与取代

改变运行产物落点、临时区职责、数据根写入语义、JSON 元数据例外或测试隔离时，先新增 ADR。
措辞、链接和不改变语义的整理可直接修改；历史落位依据由 Git 与归档 ADR 追溯。
