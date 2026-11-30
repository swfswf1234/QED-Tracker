# 系统总览

设计状态：Accepted
关联文档：[API 设计](api-contracts.md)、[数据库实现与迁移说明](database-design.md)、[服务管理设计](../design/service-management.md)、[根服务总体架构](../../../docs/architecture/four-service-architecture.md)

## 定位与边界

QED-Tracker 是运行在 **8901** 的 HTTP 服务（`/api/v1`），负责对已有书籍、论文、网页等资源做手工批量整理、检索计划、匹配评估，以及确定性的下载、校验和登记。它接受显式路径导入或登记已有资源，也按冻结目录和检索计划发现候选；不隐式扫描数据根，不移动或删除用户已有 PDF。

模型链路默认使用本地模型，API 作为备用。模型只生成检索计划和可审阅评估，不直接下载，不把判断写入资源事实；模型判断留痕与资源事实分离。冻结目录及候选匹配坚持严格门槛，不确定候选不得自动落盘。

解析、OCR、质量审阅和知识发布属于 Axiom-Flow，不属于 QED-Tracker。Tracker 直连 Axiom-Flow 的交付客户端为过渡消费面；显式交付已登记资源时默认只上传，只有显式 `--parse` 才创建可能产生费用的解析任务。两个项目不互相导入 Python 包，跨项目能力经 HTTP 契约交互。

服务在 QED-Engine 中的位置、API 边界和数据库正本分别见根文档
`../../../docs/architecture/four-service-architecture.md`、
`../../../docs/architecture/api-contracts.md` 与
`../../../docs/architecture/database-design.md`。

## 运行时结构

### 组件拓扑

```mermaid
flowchart TB
    USER["用户"] --> CLI["qed-tracker CLI"]
    USER --> FE["QED-Engine 前端 8903"]
    FE --> ROOT["QED-Engine 后端 8900"]
    ROOT -->|"HTTP /api/v1"| QT["QED-Tracker 8901"]
    CLI -->|"HTTP；serve 启停本服务"| QT
    OPS["scripts/qed_tracker_service.py"] -. "托管启停" .-> QT
    QT --> DB[("MySQL qed 库<br/>qt_* 私有表 + qed_domain/qed_course 受托建表")]
    QT --> DATA[("QED_DATA_ROOT<br/>raw 成品区 + tmp/qed-tracker/downloads 暂存区")]
    QT -->|"默认上传；显式可选解析"| AF["Axiom-Flow 8902"]
    QT -->|"本地模型默认；API 备用"| LLM["模型客户端"]
```

8903 前端只经 8900 使用本服务，不直连 8901 或数据库。8900 也不直接读写 `qt_*`，而是经 8901 HTTP API 消费。CLI 与服务共享同一能力面；长操作由 CLI 向 8901 提交并轮询。

### 运行模式

| 项目 | 组件模式 | 独立模式 |
| --- | --- | --- |
| 启停 | 8900 经 `scripts/qed_tracker_service.py` 托管 | `qed-tracker serve`，默认端口 8901 |
| 配置 | 根 `.env` 注入完整 `QED_*` 配置 | 自身 `.env` 与内置默认值 |
| 模型 | 本地模型默认；可经 8900 网关使用 API 备用链路 | 本地模型默认，API 备用 |
| 消费方 | 8900、8903 与 CLI | CLI 与直接 HTTP 调用 |

两种模式使用同一配置解析链：真实环境变量优先，其次自身 `.env`、根 `.env` 兜底，最后内置默认值；不设独立的构建或代码开关。

### 依赖与降级

- 8900 离线时，8901 使用本地默认配置继续运行；8901 离线不影响 8903 前端与 Axiom-Flow。
- MySQL 未配置或不可用时，依赖数据库的查询、登记和任务端点按契约显式报错；CLI 以非零退出码返回，不回退到 JSON 岛。来源检索与通用下载暂存仍可工作。
- 外部来源、模型或 Axiom-Flow 失败不回写已登记的资源事实。失败结果进入任务或端点错误边界，不把未验收文件提升为成品。

## 程序设计架构

### 分层组织

```mermaid
flowchart TB
    CLI["cli.py"] --> API["api/main.py"]
    API --> TASKS["api/tasks.py：后台任务"]
    API --> APP["application/：用例编排"]
    TASKS --> APP
    APP --> REPO["db/*_repository.py：仓储与状态机"]
    APP --> PROVIDER["providers/：来源适配"]
    APP --> MODEL["llm_client.py + advisor：模型客户端"]
    APP --> FILE["downloader.py / inventory.py / axiom.py"]
    REPO --> ORM["db/models.py + db/schema.py"]
    PROVIDER --> SOURCE["书籍来源 / arXiv"]
    MODEL --> LLM["本地模型 / API 备用"]
    FILE --> DATA["数据根 / Axiom-Flow"]
```

| 层 | 组成 | 职责与边界 |
| --- | --- | --- |
| 入口层 | `api/main.py`、`api/tasks.py`、`cli.py` | HTTP 参数与契约校验、任务提交和轮询、统一退出码；不直接实现下载协议。 |
| 应用服务层 | `application/books.py`、`papers.py`、`resources.py`、`book_fetch.py`、`tutorial_pool.py`、`knowledge_import.py` | 编排检索、匹配、下载、验收、登记和导入用例；业务状态迁移经仓储完成。 |
| 仓储层 | `db/knowledge_repository.py`、`selection_repository.py`、`tasks_repository.py`、`courses.py` | 维护资源、教程、报告、任务与课程数据；集中处理幂等、状态机和事务边界。 |
| 来源适配器 | `providers/books.py`、`providers/arxiv.py` 及模型顾问 | 搜索并解析候选或下载地址；不写正式 PDF，不把模型判断写成资源事实。 |
| 模型客户端 | `llm_client.py`、`providers/paper_advisor.py`、`providers/book_advisor.py`、`main_line/advisor.py` | 统一本地/API 调用与审计；只产出检索计划、检索词变体和可审阅评估。 |
| 确定性基础设施 | `downloader.py`、`inventory.py`、`axiom.py`、`config.py`、`db/engine.py` | 重试、PDF 校验、哈希、原子落盘、路径布局、HTTP 交付和配置/连接管理。 |

### 主链路组织

主链路把领域课程梳理、教材寻找、取书与复核组织为独立于渠道评估的能力面。课程体系从
`qed_course` 读取学科课程、先修关系与学习阶段；标准答案 JSON 只经确认导入，不作为运行时事实源。
教程与教材条目分别落在 `qt_knowledge` 与 `qt_books`，渠道尝试落在 `qt_sources`。

```mermaid
flowchart LR
    COURSES["qed_course 课程体系"] --> API["8901 /api/v1 主链路端点"]
    API --> ENTRIES["qt_knowledge / qt_books 教程与教材条目"]
    ENTRIES --> SEARCH["providers 候选搜索"]
    SEARCH --> FETCH["application/book_fetch.py 五阶段编排"]
    FETCH --> RAW["raw/&lt;domain_id&gt;/&lt;course_id&gt;/ 成品区"]
    RAW -->|"mark_owned 登记"| ENTRIES
    API --> UI["8903 经 8900 消费课程与评审面"]
```

| 环节 | 稳定契约 |
| --- | --- |
| 课程体系 | `courses.py` 读取共享表，提供课程清单、先修关系、学习阶段与名称映射。 |
| 教程与教材 | `qt_knowledge` 保存教程及引用，`qt_books` 保存教材选用、下载生命周期与持有事实。 |
| 取书 | `application/book_fetch.py` 统一编排检索、确认、下载、暂存验收与登记；人工导入汇入同一登记服务。 |
| 渠道记录 | `qt_sources` 保存实际来源尝试，`mainline channels` 聚合渠道有效性。 |
| 成品落位 | 验收通过的 PDF 进入 `raw/<domain_id>/<course_id>/`；不设复制移交步骤。 |
| 消费边界 | 课程、教程与书籍端点归 8901；8903 经 8900 消费，不直连 8901 或数据库。 |

### 任务状态与错误边界

长操作（下载、批量取书、评估、探索）进入后台任务，状态持久化于 `qt_tasks`：

```text
queued → running → succeeded
                  ↘ failed
```

- 执行器并发上限为 2；相同类型的活动任务按去重键拦截，重复提交返回 409。
- 服务启动时把残留的 `queued`/`running` 任务标记为 `failed`，错误码为 `ORPHANED`，不自动重试。
- 查询与轻量状态迁移同步执行；非法状态迁移、活动任务冲突和业务冲突在 API 边界返回 409。
- 参数或契约错误在入口层返回 4xx；数据库或模型配置缺失按端点契约显式返回 409，不静默切换事实源。
- 任务内的来源、模型、下载、验收或 Axiom 错误统一收敛为 `failed`，保留错误信息供轮询；未通过验收的文件留在暂存区，不进入资源登记。
- 文件提升、内容校验和仓储登记由确定性服务按顺序执行；任一步失败不破坏既有资源事实，也不把模型输出作为登记依据。

## 数据与资源边界

### 数据库所有权

| 表族 | 所有权与职责 |
| --- | --- |
| `qt_knowledge` | QED-Tracker 私有，教程与课程延展资料归类。 |
| `qt_books` | QED-Tracker 私有，书籍、论文、博客、网页等资源的选用、下载与持有事实。 |
| `qt_sources` | QED-Tracker 私有，资源渠道尝试与评估留痕。 |
| `qt_tasks` | QED-Tracker 私有，后台任务状态、进度与结果。 |
| `qt_selections` | QED-Tracker 私有，论文选择报告快照。 |
| `qed_domain`、`qed_course` | QED-Engine 所有，QED-Tracker 受托物理建表并维护行数据；形状正本在根文档。 |
| `qed_llm_calls` | QED-Engine 所有的共享调用审计表；Tracker 的本地模型调用写入该表。 |

`qt_*` 由 QED-Tracker 独占读写。8900 消费这些数据只经 8901 HTTP API，8903 再经 8900 展示；跨命名空间引用保持逻辑引用，不建跨命名空间物理外键。建表、索引、外键现状和迁移说明见
[数据库实现与迁移说明](database-design.md)；全库列级设计正本见
`../../../docs/architecture/database-design.md`。

### 文件根与正本指针

- `QED_DATA_ROOT` 默认指向根仓库 `dataset/`。Tracker 只写 `raw/` 成品区与 `tmp/qed-tracker/downloads/` 暂存区；`parsed/`、`backups/` 不归 Tracker 写入。
- 成品 PDF 位于 `raw/<domain_id>/<course_id>/`，领域通用资源与论文使用 `_general/` 分桶。下载中间态通过验收后才原子提升到 `raw/`。
- 数据库是资源元数据、内容身份、任务与报告的正本，并保存成品文件指针；PDF 字节保存在文件根。路径可变，内容身份不变，校验与交付以数据库记录和磁盘内容一致为前提。
- `meta/resources/`、`meta/selections/`、`meta/tasks/` 等 JSON 岛不作为事实源；探索与手工导入的中间 JSON 只承担确认前的工作载荷，不替代资源登记。
- 不隐式扫描数据根；显式人工导入的源 PDF 可在数据根外，落盘目标限数据根内；不移动或删除用户已有 PDF。登记只接受通过路径与内容校验的资源。

## 验证与维护

### 架构不变量

1. 来源适配器只搜索和解析下载地址；正式文件写入、重试、校验、哈希与去重经通用服务完成。
2. 不确定候选不自动落盘；严格匹配失败转人工确认。
3. 暂存文件通过 PDF 结构与内容验收后才原子提升；失败文件不登记为成品。
4. 相同内容复用已登记资源与文件指针，不保留重复成品。
5. 模型只生成检索计划和可审阅评估，不直接下载，不写资源事实。
6. 任务状态持久化并可轮询；失败、重启恢复和重复提交均有显式边界。
7. Axiom 交付默认只上传；解析任务只由显式 `--parse` 创建。
8. 8903 不直连 8901 或数据库，跨项目消费经 HTTP 契约完成。

### 维护指针

- API 端点与错误契约见 [API 设计](api-contracts.md)，主链路组织见本页「主链路组织」节，模块映射见 [code-map](code-map.md)。
- 数据库实现镜像与建表结构核对见 [数据库实现与迁移说明](database-design.md)。
- 根服务拓扑与跨服务契约见 [根服务总体架构](../../../docs/architecture/four-service-architecture.md)、[根 API 契约](../../../docs/architecture/api-contracts.md)；全库列级设计见 [根数据库设计](../../../docs/architecture/database-design.md)。
