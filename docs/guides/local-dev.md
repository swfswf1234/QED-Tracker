# 本地开发环境

状态：Current
最后更新：2026-11-28

本文档登记 QED-Tracker 本机开发环境的机器绑定事实，仅在 UUID 为
`2C6ECD2C-BBEE-11ED-8A95-F0D4154ABBA8` 的机器上生效；其他环境需复制并修改。
可移植配置以仓库文件为准：Python 与依赖看 `pyproject.toml`，数据库自愈看
`src/qed_tracker/db/schema.py`，服务配置看 `src/qed_tracker/config.py`。
开发产物落位归[临时目录与数据存储规范](../standards/storage-conventions.md)，可复制命令归
[开发指南](development.md)。

## 机器标识

| 项目 | 值 |
| --- | --- |
| UUID | `2C6ECD2C-BBEE-11ED-8A95-F0D4154ABBA8` |
| 主机名 | `wenfu` |
| 仓库路径 | `D:\coding\QED-Engine\QED-Tracker` |
| Shell | Git Bash（POSIX 语法，路径使用正斜杠） |

## Git 配置

| 项目 | 值 |
| --- | --- |
| 版本 | `git version 2.41.0.windows.1` |
| 用户名 | `swfswf1234` |
| 邮箱 | `812146364@qq.com` |

## Python 环境

| 项目 | 值 |
| --- | --- |
| Conda 环境 | `qed_env` |
| 环境路径 | `D:\software\anaconda3\envs\qed_env` |
| Python 版本 | 3.12（以 `pyproject.toml` 的 `requires-python` 为准） |

命令统一经 `conda run -n qed_env` 执行，避免 shell 落到缺少项目依赖的 anaconda base。
历史文档中的 `QED_env` 与 `qed_env` 在本机指向同一环境，现行文档统一写 `qed_env`。

## 服务端口

| 服务 | 端口 | 说明 |
| --- | --- | --- |
| QED-Tracker | 8901 | 本仓库 FastAPI 服务 |
| QED-Engine 后端 | 8900 | 根仓库 |
| Axiom-Flow | 8902 | 子仓库（8000 旧端口兼容保留） |
| QED-Engine 前端 | 8903 | 根仓库 |

## 常见误判

- **配置来源**：`src/qed_tracker/config.py` 的优先级为真实环境变量 > 自身 `.env` > 向上查找的
  根 `.env` > 内置最小默认值；只认 `QED_*` 与密钥变量 `API_KEY`。本地 TOML 与旧业务配置前缀
  已退役，`QED_TRACKER_PORT`、`QED_TRACKER_URL` 仍为现行地址键。排障时先确认各层实际生效值。
- **未配置 MySQL 不是故障**：相关端点按契约返回 409 降级，服务本身正常。
- **API key 兜底**：密钥先取自身 `.env`，再取根 `.env`；未配置时相关 dry-run 端点返回 409。
- **`.env` 行内注释**：值中空白加 `#` 会被视为注释；密码或库名中的 `#` 前不要留空格。

## 维护

环境或机器迁移时更新对应字段。跨项目环境事实只链接根仓库
[本地开发环境](../../../docs/guides/local-dev.md)，不复制其正文。
