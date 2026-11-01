# 数据库设计（QED-Tracker：qt_* 专用表正本 + 受托建表 qed_* 镜像 + 与 QED-Engine 的交互）

设计状态：Accepted
实现状态：Implemented
最后更新：2026-10-17
确认状态：暂定（待评审转正）
需求方：QED-Tracker（`qt_*` 五张私有表列级正本；`qed_domain`/`qed_course` 受托物理建表的可执行面）
关联代码：`src/qed_tracker/db/models.py`（`Base.metadata` 七张声明表形状事实源）、`src/qed_tracker/db/schema.py`（`ensure_schema` 受托建表与自愈）、`src/qed_tracker/db/knowledge_repository.py`（两套正交状态机迁移表）、`src/qed_tracker/db/selection_repository.py`、`src/qed_tracker/db/tasks_repository.py`、`src/qed_tracker/courses.py`
关联测试：`tests/test_db_models.py`、`tests/test_schema.py`、`tests/test_schema_mysql_smoke.py`、`tests/test_knowledge_repository.py`、`tests/test_documentation.py`
关联 ADR：[ADR 0012](../adr/0012-database-design-doc-consolidation.md)（本文合并两文、共享表降级为镜像）、[ADR 0006](../adr/0006-database-model-as-schema-rebuild.md)（模型即 schema + 重建式自愈）、[ADR 0001](../adr/0001-tracker-service-architecture.md)（服务架构）；根仓 `QED-Engine/docs/architecture/database-design.md`（`qed_*` 形状正本与 R1~R12 规则正本）
取代：[数据库专用表设计](../history/database-private-tables.md)、[数据库共享表设计](../history/database-shared-tables.md)（ADR 0007 按表族拆分的两文，2026-10-17 合并归档）

> 本文是 QED-Tracker 侧的数据库设计正本，负责范围三分：
> **① `qt_*` 五张私有表的列级定义（本文＝正本）**；**② `qed_domain`/`qed_course` 的受托物理建表面
> （镜像——形状正本在根仓 `database-design.md` 五章，本文只承载 ORM 建表、`ensure_schema` 自愈与
> 红线迁移）**；**③ 与 QED-Engine 的交互契约**。根私有 `qe_learn_*` 七表、Axiom-Flow `af_*` 五表
> 不在本文范围，见根仓 master 与 Axiom-Flow 文档。
> 本文是稳定文档：正文只写已确定的事实与规则，不写裁决过程与编号引用；裁决史与一次性事实落
> 承载壳（[合并计划](../history/baselines/2026-10-17-database-design-doc-consolidation.md)，已按 ADR 0009 Retain 归档）、备注列与第七章。
> 实施事实源为 ORM 模型 `src/qed_tracker/db/models.py`（ADR 0006：模型即 schema，`ensure_schema`
> 启动自愈，表/列中文注释事实源＝模型 `comment=`）；本文 DDL 为对齐 ORM 的**等价展示**，值域约束
> 在应用层（Python `StrEnum`），故 DDL 用 `VARCHAR(n)` 而非 `ENUM`。

## 一、前言

QED-Tracker（服务端口 8901）是 QED 的前置 PDF 获取组件：发现、下载、校验、登记教材、习题集与
arXiv 论文；解析、审阅与知识发布属 Axiom-Flow，学习课程与知识点属 QED-Engine 后端。三个子项目
共用同一 MySQL 实例与同一库（业务库 `qed`、工作库 `qed_test`），表命名空间严格隔离
（`qed_*` 共享 / `qt_*` 本项目私有 / `af_*` Axiom-Flow 私有 / `qe_*` 根私有）。

数据分层是第一性约束：**dataset 只放资料**（原始 PDF 与解析产物），**元数据默认进数据库**——
登记、状态、进度、评价、任务与调用账一律入库，`meta/` JSON 文件不再是事实源。

本文覆盖本项目在库内触及的 **9 张表**：`Base.metadata` 声明并受托建表/自持的 **7 张**
（`qt_knowledge`/`qt_books`/`qt_sources`/`qt_tasks`/`qt_selections` 五张私有正本 +
`qed_domain`/`qed_course` 两张受托建表镜像），以及**仅交互、不建表**的 2 张共享表
（`qed_knowledge_point` 读坐标、`qed_llm_calls` 写调用账）。

**本文不负责**：`qed_*` 共享表的列级形状定义（正本在根仓 master，本文只镜像其受托建表面）、
根私有 `qe_learn_*` 与 Axiom-Flow `af_*` 两族、端点契约与错误码（见 [API 设计](api.md)）、
下载与探索的业务状态机细则（见 [下载管线设计](../design/download-pipeline.md)、
[探索管线设计](../design/exploration-pipeline.md)）。三条硬边界恒定：8903 前端不直连数据库、
一律经 8900 API；跨命名空间不建物理外键、一律经 HTTP 透传；生产 `qed` 库的 DDL 执行属人工窗口。

## 二、遵循的规则

全库恒定约束 R1~R12 的**正本在根仓 master 二章**，本文不复述全文，只登记对 QED-Tracker 生效的
约束面：

| 编号 | 规则 | 对本项目的约束 |
| --- | --- | --- |
| R1 | 前缀即所有权 | `qt_*` 本项目私有、可自由演进；`qed_*` 共享、结构所有权归根仓，本项目仅受托建表 |
| R2 | 命名空间互不直连 | 本项目不读 `qe_*`/`af_*`；8900 消费 `qt_*` 一律经 8901 HTTP API 透传；`qed_llm_calls` 三项目可写是唯一跨项目直写例外 |
| R3 | 共享表变更先经根登记 | `qed_domain`/`qed_course` 形状变更须先改根仓 master 与接口契约，本项目再随 ORM 与 `ensure_schema` 落地 |
| R4 | 逻辑引用不建跨命名空间外键 | `qt_knowledge.course_id`→`qed_course`、`qt_books.domain_id`/`course_id`→`qed_*` 均为应用层逻辑引用；同命名空间内仅 `qt_sources.book_id`→`qt_books.book_id` 一处真实物理外键 |
| R5 | 只引用不复制 | 教程 refs、书行落位一律存 `ref_id` + 快照，不复制 `qed_*` 列 |
| R6 | 人工位机器不写 | `qt_knowledge.status=confirmed`（人工定稿）、`qt_books.priority`（人工运营）只由人工置位，LLM 不输出 |
| R7 | `meta` 扩展槽三红线 | `qt_books.meta`/`qt_knowledge.meta` 只读不筛、不放密钥与个人信息、不放跨项目契约字段；定档后升实体列并清对应键 |
| R8 | 主键不可变 | `qt_knowledge.knowledge_id`/`qt_books.book_id` 一经写入不改值（被 refs、`qt_sources.book_id`、文件路径逻辑串接）；`qed_*` 主键宽度可改、值不可改 |
| R9 | 存储与字符集 | 本项目所有表 `ENGINE=InnoDB`、`CHARSET=utf8mb4`；共享表排序规则随根仓定档，本项目不声明分裂排序规则 |
| R10 | 幂等建表 | 本项目不引入迁移框架；`ensure_schema()` 由首个端点请求懒建/自愈，启动路径 DB 不可用时软降级 |
| R11 | 敏感字段 | 数据库密码绝不下发到响应、日志或异常；`notes`/`meta`/`note` 等自由文本列不得含密钥与个人信息 |
| R12 | 固定文档去过程化 | 本文正文只写事实与规则；裁决过程落承载壳与提交历史 |

## 三、本项目表总览

`Base.metadata` 声明 7 张表（缺失补建、列集/主键漂移则重建，ADR 0006），另 2 张共享表仅交互。

| 表名 | 定性 | 一行 = | 角色 | 结构事实源指针 |
| --- | --- | --- | --- | --- |
| `qt_knowledge` | 私有正本 | 一套教程（tutorial）或一组课程延展资料归类（other_material），两态 draft→confirmed | 主数据 | 本文五章 + `models.py::QtKnowledge` |
| `qt_books` | 私有正本 | 一个资源（书本/论文/博客/网页，`kind` 区分）的选用态 + 下载态 + 持有态 + 补书优先级 | 主数据 | 本文五章 + `models.py::QtBook` |
| `qt_sources` | 私有正本 | 一次下载渠道尝试（挂 `book_id`），`ok` 标达成败 | 事务事实 | 本文五章 + `models.py::QtSource` |
| `qt_tasks` | 私有正本 | 一个后台任务记录：queued→running→succeeded/failed | 事务事实 | 本文五章 + `models.py::QtTask` |
| `qt_selections` | 私有正本 | 一个论文选择报告（实体列 + `payload` JSON 快照） | 事务事实 | 本文五章 + `models.py::QtSelection` |
| `qed_domain` | 受托建表镜像 | 一个学科领域（当前仅 math，预留扩展） | 主数据（根仓所有） | 根仓 master 五章（形状正本）；本文五章仅承载 ORM 建表面 |
| `qed_course` | 受托建表镜像 | 一门课程：阶段、先修 DAG、别名、学习顺序 | 主数据（根仓所有） | 同上 |
| `qed_knowledge_point` | 仅交互 | 一个已确认知识点或目录节点（根仓定义） | 主数据（根仓所有） | 根仓 master 五章；本文只登记读坐标口径 |
| `qed_llm_calls` | 仅交互 | 一次 LLM 调用记录（三项目可写审计账） | 审计账目（根仓建表） | 根仓 master 五章；本文只登记本项目写入路径 |

角色决定变更档位（第七章）：主数据改动波及全链、主键不可变；事务事实只追加不改写；审计账目
（`qed_llm_calls`）绝不 DROP 重建。

## 四、整体架构（本项目所需部分）

### 4.1 命名空间与访问拓扑（Tracker 视角）

```mermaid
flowchart LR
    UI["8903 QED-Engine 前端"]
    ROOT["8900 QED-Engine 后端"]
    TRK["8901 QED-Tracker（本项目）"]
    AF["8902 Axiom-Flow"]
    QT[("qt_* 私有五表（本文正本）")]
    QED2[("qed_domain/qed_course（受托建表镜像）")]
    QEDK[("qed_knowledge_point/qed_llm_calls（仅交互）")]

    UI -->|"HTTP：唯一数据入口"| ROOT
    TRK -->|"直连：所有权 + 幂等建表"| QT
    TRK -->|"直连：受托建表 + 只读坐标 + 写行数据"| QED2
    TRK -->|"local 直连：自写调用账"| QEDK
    ROOT -.->|"HTTP 透传消费 qt_*"| TRK
    ROOT -->|"结构正本 + 离线降级直写白名单"| QED2
    ROOT -->|"结构定义 + 唯一写者"| QEDK
    AF -.->|"只读坐标"| QED2
```

- **本项目直连面**：`qt_*` 五表（所有权）+ `qed_domain`/`qed_course`（受托建表 + 写行数据）+
  `qed_llm_calls`（local 模式自写调用账）。
- **跨命名空间零直连**：本项目不读 `qe_*`/`af_*`；8900 消费 `qt_*` 一律经 8901 HTTP API。
- **受托建表不改正本归属**：`qed_domain`/`qed_course` 物理建表面在本项目，形状正本在根仓 master。

### 4.2 本项目段数据主线

三项目库内单向血缘中，本项目只承载**发现与下载**一段，交给下游的引用键如下（只带 ID 与 label
快照，不复制对方列，R5）：

| 阶段 | 写入表 | 交给下游的引用键 | 只引用不复制的表现 |
| --- | --- | --- | --- |
| 课程体系坐标（受托建表） | `qed_domain`、`qed_course` | `domain_id`、`course_id` | 本项目写行数据，形状随根仓定档；下游 `qt_*` 存坐标 ID 不复制课程列 |
| 教程登记 | `qt_knowledge` | `knowledge_id`、refs 内 `book_id` | refs 数组存 `{book_id,title,...}` 快照，书行改值不回溯 |
| 资源库与下载 | `qt_books`、`qt_sources` | `qt_books.book_id`（`download_state=verified` 才算可解析资源） | 渠道尝试各自留痕，不改资源主行语义 |
| 论文发现与后台任务 | `qt_selections`、`qt_tasks` | `selection_id`、`task_id` | 报告快照折进 `payload`；任务只追加不改写 |
| 全程账目 | `qed_llm_calls` | 无入向引用（`service`/`task`/`step` 自描述） | 独立审计账，只追加 |

### 4.3 关系视图

连线＝逻辑引用（应用层维护，跨命名空间不建外键；同命名空间内仅 `qt_sources`→`qt_books` 一处
真实物理外键）。

```mermaid
erDiagram
    qed_domain ||--o{ qed_course : "domain_id"
    qed_course ||--o{ qt_knowledge : "course_id 逻辑引用"
    qed_course ||--o{ qt_books : "course_id 落位（逻辑引用）"
    qed_domain ||--o{ qt_books : "domain_id 落位（逻辑引用）"
    qt_knowledge }o--o{ qt_books : "refs 数组承载归属（多对多）"
    qt_books ||--o{ qt_sources : "book_id 物理外键"
    qed_course ||--o{ qed_knowledge_point : "course_id 坐标（根仓写）"
    qt_books {
        varchar book_id PK "资源库：kind 区分书本/论文/博客/网页"
    }
    qt_tasks {
        varchar task_id PK "后台任务，独立无入向引用"
    }
    qt_selections {
        varchar selection_id PK "论文选择报告，独立无入向引用"
    }
    qed_llm_calls {
        bigint id PK "三项目可写调用账，无入向引用"
    }
```

- `qt_books` 无 `knowledge_id` 列：教程归属由 `qt_knowledge` 的 refs 数组承载（多对多，同一本书
  可被多套教程引用）。
- `qt_tasks`/`qt_selections`/`qed_llm_calls` 独立无入向引用。
- 跨界边只有课程坐标两条（`qt_knowledge.course_id`、`qt_books.course_id`/`domain_id`）与书目同源
  消费一条（根侧经 8901 API 透传 `qt_books`），耦合面刻意压到最窄。

### 4.4 读写矩阵

R＝可读，W＝可写，–＝不直连（经对应服务 HTTP API 消费）。

| 表 | 8903 前端 | 8901 本项目 | 8900 QED-Engine | 8902 Axiom-Flow |
| --- | --- | --- | --- | --- |
| `qt_knowledge`/`qt_books`/`qt_sources`/`qt_tasks`/`qt_selections` | –（经 8900） | R/W（所有权 + 幂等建表） | –（经 8901 API 透传，R2） | – |
| `qed_domain`/`qed_course` | –（经 8900） | R/W（受托建表方 + 写行数据） | R + 离线降级直写（逐列白名单，见六章） | R（只读坐标） |
| `qed_knowledge_point` | –（经 8900） | R（只读坐标，当前无读方） | R/W（结构定义方 + 当前唯一写者） | R（同上） |
| `qed_llm_calls` | –（经 8900） | W（local 直连自写调用账） | R/W（网关统一写 + 建表维护） | W（local 直连自写） |

- `meta` 扩展槽只由该表既有写方写：`qt_books`/`qt_knowledge` 归本项目；`qed_domain`/`qed_course`
  的 `meta` 写方为受托建表侧的本项目（8900 离线降级白名单不含 `meta`）；读方一律按「键可能不存在」处理。

## 五、详细设计

`qt_*` 五表为本文**正本**，逐表四件套（用途 → 涉及模块 → 字段明细 → 建表语句）；
`qed_domain`/`qed_course` 为**受托建表面镜像**，只承载 ORM 建表形状与红线迁移，列语义指针指向
根仓 master；`qed_knowledge_point`/`qed_llm_calls` 只写交互契约。

### 5.1 qt_knowledge（教程表 · 正本）

**用途**：登记一套教程（`kind=tutorial`）或一组课程延展资料归类（`kind=other_material`），承载
套级简介与教材/习题集/平行读物引用数组，指引资源检索与补书决策。`knowledge_id` 由服务端确定性
生成（`kt-{课程缩写}-{set_no}`）。

**涉及模块**：`models.py::QtKnowledge`（形状 + `KnowledgeStatus` 枚举）、
`knowledge_repository.py`（draft→confirmed 迁移守护）、`api/main.py`
（`POST /courses/{id}/knowledge` 建 draft、`POST /knowledge/{id}/confirm` 定稿、
`POST /knowledge/{id}/fetch` 按 refs 批量取书）、`main_line/`（CLI new/review 读写）。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 |
| --- | --- | --- | --- | --- |
| `knowledge_id` | VARCHAR(32) | PK | NOT NULL | 教程标识：`kt-{课程缩写}-{set_no}`，服务端生成、幂等（R8） |
| `course_id` | VARCHAR(64) | IDX | NOT NULL | 所属课程（逻辑引用 `qed_course.course_id`，宽度对齐 64，R4） |
| `kind` | VARCHAR(24) | – | NOT NULL，默认 `tutorial`（应用层） | `tutorial`=一套教程；`other_material`=课程延展资料归类 |
| `set_no` | VARCHAR(4) | – | NOT NULL，默认 `""` | 套标记：1~4=中文套号；en=英文对照；空串=资料行 |
| `name` | VARCHAR(128) | – | NOT NULL，默认 `""` | 教程名「教程N：作者《书名》」；资料行用分类名 |
| `position` | VARCHAR(24) | – | NOT NULL | 学习阶段（套级）：beginner/intermediate/advanced/comprehensive/elective |
| `intro` | TEXT | – | NOT NULL | 套级简介（散文，120~350 字） |
| `textbook_ref` | JSON | – | NOT NULL，默认 `[]` | 教材引用数组 `[{book_id,title,part,authors,publisher,edition,year,language,roles}]` |
| `exercise_ref` | JSON | – | 可空 | 习题集引用数组；NULL=教材自含习题 |
| `parallel_ref` | JSON | – | 可空 | 平行读物引用数组；服务端据此建 `status=parallel` 书行 |
| `status` | VARCHAR(24) | IDX | NOT NULL，默认 `draft` | 审阅状态两态：draft=探索中；confirmed=定稿（R6 人工位） |
| `confirmed_at` | DATETIME | – | 可空 | 人工定稿时间（draft→confirmed 回填） |
| `notes` | TEXT | – | 可空 | 审阅备注或退役说明（人读散文） |
| `meta` | JSON | – | 可空 | 扩展槽（R7）：未定档字段先入本列（只读不筛，机读）；定档后升实体列并清键 |
| `created_at`/`updated_at` | DATETIME | – | NOT NULL | 创建/最后更新时间（UTC） |

**建表语句**（等价展示 DDL，对齐 `models.py::QtKnowledge`）：

```sql
CREATE TABLE IF NOT EXISTS qt_knowledge (
  knowledge_id VARCHAR(32) NOT NULL COMMENT '教程标识（主键）：kt-{课程缩写}-{set_no}，服务端生成',
  course_id VARCHAR(64) NOT NULL COMMENT '所属课程标识（对齐 qed_course.course_id 宽度，QED-076）',
  kind VARCHAR(24) NOT NULL COMMENT '教程类型：tutorial=一套教程；other_material=课程延展资料归类',
  set_no VARCHAR(4) NOT NULL COMMENT '套标记：1~4=中文套号；en=英文对照；空串=资料行',
  name VARCHAR(128) NOT NULL COMMENT '教程名：格式「教程N：作者《书名》」',
  position VARCHAR(24) NOT NULL COMMENT '学习阶段（套级）：beginner/intermediate/advanced/comprehensive/elective',
  intro TEXT NOT NULL COMMENT '套级简介（散文，120~350字）',
  textbook_ref JSON NOT NULL COMMENT '教材引用数组',
  exercise_ref JSON COMMENT '习题集引用数组；NULL=教材含习题',
  parallel_ref JSON COMMENT '平行读物引用数组',
  status VARCHAR(24) NOT NULL COMMENT '审阅状态：draft=探索中；confirmed=定稿',
  confirmed_at DATETIME COMMENT '人工定稿时间',
  notes TEXT COMMENT '审阅备注或退役说明（人读散文）',
  meta JSON COMMENT '扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键（REQ-118/QED-076，机读）',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (knowledge_id),
  KEY ix_qt_knowledge_course_id (course_id),
  KEY ix_qt_knowledge_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='教程表：登记一套教程或一组课程延展资料，承载套级简介与教材/习题集/平行读物引用数组，指引资源检索与补书决策';
```

**设计要点**：状态机两态 `draft→confirmed`（终态 confirmed），废弃/退役语义由 `notes` 承载，
不设 rejected/superseded 终态；不建 DB 级 `uq_course_set`（other_material 多行 `set_no=''` 会冲突），
沿用应用层幂等查重（AdoptionConflict）。

### 5.2 qt_books（资源库表 · 正本）

**用途**：域级资源库，一行 = 一个资源（书本/论文/博客/网页，`kind` 区分）的选用状态、下载状态、
持有状态与补书优先级；下载执行由 `qt_sources` 承载。物理名 `qt_books`/`book_id` 保留（FK/refs/
文件路径/API 破坏面过大），语义由「书籍」扩为「资源」（不拆表）。

**涉及模块**：`models.py::QtBook`（形状 + `BookStatus`/`BookDownloadState`/`BookKind` 枚举）、
`knowledge_repository.py`（`_SELECTION_TRANSITIONS` + `_DOWNLOAD_TRANSITIONS` 两套正交迁移表）、
`application/book_fetch.py`（取书门禁）、`api/main.py`（start/fail/verify/cancel + register/import
五端点驱动 `download_state`）。

**字段明细**：

| 字段 | 类型 | 键 | 空/默认 | 说明 |
| --- | --- | --- | --- | --- |
| `book_id` | VARCHAR(32) | PK | NOT NULL | 资源标识：`{课程缩写}-b{NN}`，服务端生成、域内唯一（R8） |
| `title` | VARCHAR(256) | – | NOT NULL | 资源名称（真实名称，支持 zh/en） |
| `original_title` | VARCHAR(256) | – | 可空 | 原题（外文原版书名，支撑原版检索；无则 NULL） |
| `part` | VARCHAR(8) | – | NOT NULL，默认 `""` | 卷标识：空串=单卷本；上册/下册/Vol.1~3 |
| `authors` | JSON | – | NOT NULL，默认 `[]` | 作者列表 `[{name,role:"author\|translator"}]` |
| `publisher` | VARCHAR(128) | – | NOT NULL，默认 `""` | 出版社名称 |
| `edition` | VARCHAR(64) | – | NOT NULL，默认 `""` | 版本/版次 |
| `year` | INT | – | 可空 | 出版年份（未知 NULL） |
| `language` | VARCHAR(8) | – | NOT NULL | 主要语言：zh/en |
| `roles` | JSON | – | NOT NULL，默认 `[]` | 书籍角色：textbook/exercises/solutions（与 `kind` 正交） |
| `kind` | VARCHAR(16) | IDX | NOT NULL，默认 `book` | 资源类别（开放式）：book/paper/blog/webpage |
| `status` | VARCHAR(24) | IDX | NOT NULL，默认 `candidate` | 选用状态四态：candidate/decided/parallel/retired |
| `download_state` | VARCHAR(16) | IDX | NOT NULL，默认 `none` | 下载生命周期（与 status 正交，仅 status=decided 可操作）：none/downloading/downloaded/verified/failed |
| `retire_reason` | VARCHAR(500) | – | NOT NULL，默认 `""` | 退役原因（status=retired 时必填） |
| `holding` | VARCHAR(8) | IDX | NOT NULL，默认 `missing` | 持有状态：owned=已到手；missing=未持有 |
| `file_path` | VARCHAR(512) | – | 可空 | PDF 文件路径（数据根相对）；holding=owned 回填 |
| `sha256` | VARCHAR(64) | IDX | 可空 | 文件内容 SHA-256 小写十六进制（内容身份；同内容多书可重复，普通索引） |
| `size_bytes` | BIGINT | – | 可空 | 文件字节数（内容身份） |
| `page_count` | INT | – | 可空 | PDF 页数（内容身份；verify 三项比较之一） |
| `priority` | INT | IDX | 可空 | 补书优先级：0=P0/1=P1/2=P2/NULL（R6 人工运营，LLM 不输出） |
| `notes` | TEXT | – | 可空 | 备注（人读散文） |
| `meta` | JSON | – | 可空 | 扩展槽（R7，机读）。**在册键位 `intro`**＝书级简介（学习者视角一到三句、自由文本；承接根仓库 REQ-121 收窄裁决，2026-10-23 定档），写面＝`PATCH /api/v1/books/{id}`（按键合并），读方＝根仓 8900 书架 sync（书级优先、缺失回落套级 `qt_knowledge.intro`）；`audience`（面向对象）**推后**，值域未定档前继续读套级 `position` |
| `domain_id` | VARCHAR(64) | IDX | NOT NULL，默认 `""` | 所属领域（逻辑引用，宽度对齐 64） |
| `course_id` | VARCHAR(64) | IDX | NOT NULL，默认 `""` | 落位课程：空串=领域级；论文 pick 逐条落位（教程归属不用本列，仍由 refs 承载） |
| `created_at`/`updated_at` | DATETIME | – | NOT NULL | 创建/最后更新时间（UTC） |

**建表语句**（等价展示 DDL，对齐 `models.py::QtBook` 列序）：

```sql
CREATE TABLE IF NOT EXISTS qt_books (
  book_id VARCHAR(32) NOT NULL COMMENT '资源标识（主键）：{课程缩写}-b{NN}，服务端生成',
  title VARCHAR(256) NOT NULL COMMENT '资源名称（真实名称，支持 zh/en）',
  original_title VARCHAR(256) COMMENT '原题（外文原版书名，支撑原版检索；无则 NULL）',
  part VARCHAR(8) NOT NULL COMMENT '卷标识：空串=单卷本；上册/下册/Vol.1~3',
  authors JSON NOT NULL COMMENT '作者列表：[{name, role:"author|translator"}]',
  publisher VARCHAR(128) NOT NULL COMMENT '出版社名称',
  edition VARCHAR(64) NOT NULL COMMENT '版本/版次',
  year INT COMMENT '出版年份（未知填 NULL）',
  language VARCHAR(8) NOT NULL COMMENT '主要语言：zh/en',
  roles JSON NOT NULL COMMENT '书籍角色：textbook/exercises/solutions',
  kind VARCHAR(16) NOT NULL COMMENT '资源类别（开放式）：book=书本；paper=发现论文（QED-068 书本化采纳）；blog=博客；webpage=网页（QED-076）',
  status VARCHAR(24) NOT NULL COMMENT '选用状态：candidate=候选；decided=选用；parallel=平行读物；retired=退役',
  download_state VARCHAR(16) NOT NULL COMMENT '下载生命周期（QED-076 拆列，与 status 正交，仅 status=decided 可操作）：none/downloading/downloaded/verified/failed',
  retire_reason VARCHAR(500) NOT NULL COMMENT '退役原因（retired 时必填）',
  holding VARCHAR(8) NOT NULL COMMENT '持有状态：owned=已到手；missing=未持有',
  file_path VARCHAR(512) COMMENT 'PDF 文件路径（数据根相对）',
  sha256 VARCHAR(64) COMMENT '文件内容 SHA-256 小写十六进制（B 轮内容身份，QED-071；同内容多书可重复，D17 普通索引）',
  size_bytes BIGINT COMMENT '文件字节数（B 轮内容身份，QED-071）',
  page_count INT COMMENT 'PDF 页数（B 轮内容身份；verify 三项比较之一，QED-071）',
  priority INT COMMENT '补书优先级：0=P0/1=P1/2=P2/NULL',
  notes TEXT COMMENT '备注（人读散文）',
  meta JSON COMMENT '扩展槽：未定档调试/优化字段先入本列（只读不筛）；定档后升实体列并清对应键（REQ-118/QED-076，机读）',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域标识（对齐 qed_domain.domain_id 宽度，QED-076）',
  course_id VARCHAR(64) NOT NULL COMMENT '落位课程标识：空串=领域级（归属见 domain_id）；论文 pick 逐条落位（QED-068 068-6b）',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (book_id),
  KEY ix_qt_books_kind (kind),
  KEY ix_qt_books_status (status),
  KEY ix_qt_books_download_state (download_state),
  KEY ix_qt_books_holding (holding),
  KEY ix_qt_books_priority (priority),
  KEY ix_qt_books_domain_id (domain_id),
  KEY ix_qt_books_course_id (course_id),
  KEY ix_qt_books_sha256 (sha256)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='资源库表：域级资源库，登记一个资源（书本/论文/博客/网页，kind 区分）的选用状态与持有状态，承载补书优先级；下载执行由 qt_sources 承载';
```

**状态机（拆列后两套正交，非法迁移 409 `INVALID_TRANSITION`）**：

```text
选用 status（_SELECTION_TRANSITIONS）：
  candidate → decided / parallel / retired
  parallel  → decided / retired
  decided   → retired
  retired   →（终态，retire_reason 必填）

下载 download_state（_DOWNLOAD_TRANSITIONS，仅 status=decided 可操作）：
  none        → downloading        （start_download）
  downloading → downloaded         （mark_owned，同时 holding=owned）
  downloading → failed             （fail_download）
  downloading → none               （cancel_download 复位）
  downloaded  → verified           （verify_book，下载终态）
  failed      → downloading        （start_download 重试）
```

下载态隐含选用=decided（下载中的书 `status` 恒为 decided）；`mark_owned` 是 `downloaded` 与
`holding=owned` 的唯一写入口；`book_fetch` 取书门禁允许 `status ∈ {candidate,decided,parallel}` 且
`download_state ∈ {none,failed}`，candidate/parallel 先 `decide_book` 再进下载。

### 5.3 qt_sources（渠道表 · 正本）

**用途**：记录为某个资源尝试的下载渠道及成败，用于归因成功来源与评估渠道有效性。一行 = 一次
渠道尝试；失败尝试留痕不展示（详情只展示 `ok=1` 来源）。无状态机，`ok` 表达成败。

**涉及模块**：`models.py::QtSource`（形状 + 唯一真实物理外键 `book_id`→`qt_books.book_id`）、
下载器与 `application/book_fetch.py`（渠道尝试落痕）、CLI `mainline channels`（全量聚合）。

**字段明细 / 建表语句**：

```sql
CREATE TABLE IF NOT EXISTS qt_sources (
  source_id VARCHAR(100) NOT NULL COMMENT '渠道标识（主键）：src_<md5>',
  book_id VARCHAR(100) NOT NULL COMMENT '所属书籍',
  channel VARCHAR(24) NOT NULL COMMENT '渠道（manual=人工；internet_archive=互联网档案馆；open_library=开放图书馆；google_books=谷歌图书；libgen_li=图书馆链接）',
  provider_id VARCHAR(200) NOT NULL COMMENT '提供方标识',
  page_url VARCHAR(1000) NOT NULL COMMENT '页面地址',
  download_url VARCHAR(1000) NOT NULL COMMENT '下载地址',
  file_keywords VARCHAR(500) NOT NULL COMMENT '检索关键词',
  ok BOOLEAN NOT NULL COMMENT '是否成功（1=成功；0=失败）',
  note VARCHAR(1000) NOT NULL COMMENT '备注',
  attempted_at DATETIME NOT NULL COMMENT '尝试时间',
  PRIMARY KEY (source_id),
  KEY ix_qt_sources_book (book_id),
  CONSTRAINT qt_sources_ibfk_1 FOREIGN KEY (book_id) REFERENCES qt_books (book_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='渠道表：记录为某本书尝试的下载渠道及成败，用于归因成功来源与评估渠道有效性';
```

> `book_id` 宽度 VARCHAR(100) 与 `qt_books.book_id` VARCHAR(32) 不匹配（FK 兼容历史遗留，
> 见第七章「库内现状」）；模型链路/LLM 的判断不写资源事实，只落本表 `note` 留痕与 `qed_llm_calls`
> 审计（AGENTS.md 强制约束）。

### 5.4 qt_tasks（后台任务表 · 正本）

**用途**：一行一个后台任务记录，替代 `meta/tasks/` JSON 文件。状态机
`queued→running→succeeded/failed`；8901 启动时 `recover_stale_tasks()` 将残留 `queued`/`running`
置 `failed`（`error=ORPHANED`）解除 dedup 占用，不自动重试。本项目唯一写权限（TaskManager）。

**涉及模块**：`models.py::QtTask`、`tasks_repository.py`、`api/tasks.py`（调度器）。

```sql
CREATE TABLE IF NOT EXISTS qt_tasks (
  task_id VARCHAR(100) NOT NULL COMMENT '任务标识（主键）',
  type VARCHAR(50) NOT NULL COMMENT '任务类型',
  status VARCHAR(24) NOT NULL COMMENT '状态（queued/running/succeeded/failed）',
  params JSON NOT NULL COMMENT '任务参数',
  progress INT NOT NULL COMMENT '进度（0-100）',
  message TEXT NOT NULL COMMENT '当前状态消息',
  result JSON COMMENT '成功结果',
  error TEXT NOT NULL COMMENT '失败错误信息',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (task_id),
  KEY ix_qt_tasks_status (status),
  KEY ix_qt_tasks_type (type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='后台任务表：一行一个后台任务记录，替代 meta/tasks/ JSON 文件';
```

### 5.5 qt_selections（论文选择报告表 · 正本）

**用途**：一行一个论文选择报告快照，替代 `meta/selections/` JSON 文件。过度列化已收敛：仅保留被
`WHERE`/排序/契约消费的实体列（`selection_id`/`schema_version`/`status`/`created_at`/`updated_at`），
其余报告快照全部折进单一 `payload` JSON。`SelectionStore` 维持 dict-in/dict-out 契约
（`to_dict()` 摊平 `payload` 回顶层，`save()` 反向折入），papers/api/cli 读到的 report 形状恒定。
本项目唯一写权限（`selection_repository.py`：`ENTITY_COLUMNS` 白名单 + `PAYLOAD_KEYS` 决定折叠边界）。

**涉及模块**：`models.py::QtSelection`、`selection_repository.py`、`application/papers.py`。

```sql
CREATE TABLE IF NOT EXISTS qt_selections (
  selection_id VARCHAR(100) NOT NULL COMMENT '选择报告标识（主键）',
  schema_version INT NOT NULL COMMENT 'Schema 版本号（3=payload 形态，QED-076）',
  status VARCHAR(24) NOT NULL COMMENT '状态（planning/no_candidates/ranked/no_recommendations/failed）',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  payload JSON NOT NULL COMMENT '报告快照：profile/temporary_goal/allowed_categories/search_plan/search_failures/excluded_existing/candidates/assessments/recommendations/model/downloads/error（QED-076 折列）',
  PRIMARY KEY (selection_id),
  KEY ix_qt_selections_status (status),
  KEY ix_qt_selections_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='论文选择报告表：一行一个报告，实体列承载索引/排序键，报告快照折进 payload JSON（QED-076 精简）';
```

> `schema_version=3`（payload 形态），`SUPPORTED_SCHEMA_VERSIONS={1,2,3}`；无状态机（status 为
> 报告快照字段，由论文管线写入）。

### 5.6 qed_domain（领域表 · 受托建表面镜像）

**形状正本指针**：列名、列序、类型、可空性、默认值语义与列注释一律以根仓
`QED-Engine/docs/architecture/database-design.md` 五章 `qed_domain` 小节为准。本文**不复述列语义**，
只承载 QED-Tracker 作为受托物理建表方拥有的三件事实：ORM 建表形状、`ensure_schema` 自愈行为、
红线迁移口径。

**涉及模块**：`models.py::QedDomain`（ORM 建表形状，跟随根仓定档）、`schema.py::ensure_schema`
（首请求懒建/自愈）、`courses.py`（只读透出）；根仓 `shared_tables.py`（8900 只读 + 离线降级直写白名单）。

**受托建表面契约**：
- 本文 DDL 为 ORM 派生的**等价展示**，守护只比对列名·列序·类型·可空性，**不比对逐字**；默认值
  全在应用层（无 `server_default`），故语句不出现 `DEFAULT` 子句。
- 结构变更须先经根仓登记（R3）：根仓改 master 与接口契约 → 本项目随 ORM 与 `ensure_schema` 落地
  → 重建自愈完成后回执根仓。
- 重建会清空 `path_results`/`explore_pending`（对方写入的活列），须择窗先 `mysqldump` 备份。
- `domain_id` 宽度 32→64 属**类型漂移**，`_table_drifted` 不检测，须手工 `ALTER MODIFY` 才真正落 64。

**建表语句**（等价展示 DDL，对齐 `models.py::QedDomain`；形状正本在根仓）：

```sql
CREATE TABLE IF NOT EXISTS qed_domain (
  domain_id VARCHAR(64) NOT NULL COMMENT '领域标识（主键，创建后不可改值）',
  name VARCHAR(100) NOT NULL COMMENT '领域名称',
  description TEXT NOT NULL COMMENT '学科介绍',
  level VARCHAR(50) NOT NULL COMMENT '默认学习层级（如 本科；管线 domain@v9 输出）',
  scope TEXT NOT NULL COMMENT '学科知识边界描述（当前管线不输出，恒空）',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  classic_tracks JSON NOT NULL COMMENT '课程方向',
  stages JSON NOT NULL COMMENT '学习阶段顺序',
  path_results JSON COMMENT '学习流程',
  explore_pending JSON COMMENT '探索待确认载荷（REQ-067-B12）',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键（REQ-118/QED-076）',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

> 领域 `exploration_stage` 6 态状态机、`explore_pending` 载荷口径、两轮审阅时序与写主体，
> 属根仓正本与本项目 [探索管线设计](../design/exploration-pipeline.md) 的交互契约，本文不复制。

### 5.7 qed_course（课程表 · 受托建表面镜像）

**形状正本指针**：同 5.6，列语义以根仓 master 五章 `qed_course` 小节为准。课程 `exploration_stage`
为 5 态（未开始/探索中/待确认/已完成/失败，**无领域专用的「已生成」**）。

**涉及模块**：`models.py::QedCourse`、`schema.py::ensure_schema`、`courses.py`
（`GET /api/v1/courses` 只读透出）、根仓 `shared_tables.py`（`set_course_stage` 等）。

**受托建表面契约**：同 5.6（等价展示、先经根登记、重建清活列须备份、宽度漂移须手工 ALTER）。

**建表语句**（等价展示 DDL，对齐 `models.py::QedCourse`）：

```sql
CREATE TABLE IF NOT EXISTS qed_course (
  course_id VARCHAR(64) NOT NULL COMMENT '课程标识（主键，创建后不可改值）',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域',
  sort_order INT NOT NULL COMMENT '学习顺序',
  name VARCHAR(200) NOT NULL COMMENT '课程名称',
  aliases JSON NOT NULL COMMENT '别名列表',
  track VARCHAR(50) NOT NULL COMMENT '课程所属学术方向',
  stage VARCHAR(32) NOT NULL COMMENT '所属阶段（基础/主干/分支/前沿，qed_domain.stages 四档）',
  prerequisites JSON NOT NULL COMMENT '先修课程',
  related_targets JSON NOT NULL COMMENT '已验收关联目标',
  description VARCHAR(1000) NOT NULL COMMENT '课程介绍',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  explore_pending JSON COMMENT '探索待确认载荷（REQ-067-B12）',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键（REQ-118/QED-076）',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (course_id),
  KEY ix_qed_course_domain_id (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### 5.8 qed_knowledge_point / qed_llm_calls（仅交互，不建表）

本项目**不定义这两表的形状、不受托建表**，只登记交互口径：

- **`qed_knowledge_point`（读坐标）**：结构与写权限归根仓（当前唯一写者＝8900）。本项目当前
  **无读方**（写入待其立项）；如消费，只读 `kp_id`/`domain_id`/`course_id` 坐标，不复制其列。
- **`qed_llm_calls`（写调用账）**：根仓 `call_log.py` 建表维护，三项目均可写（R2 唯一跨项目直写
  例外）。本项目 `llm_client.py::_record_call()` 在每次 LLM 调用后（无论成败）以 `service=qed_tracker`
  直连 INSERT，写入失败静默降级（不阻塞业务）；`prompt_template` 格式 `{task}/{step}@v{n}`，注册于
  `src/qed_tracker/prompt_lab/templates.py`。本项目 `ensure_schema` 对该表只在缺失时按对齐根仓的
  兜底 DDL 建表、缺列增量 `ALTER ADD COLUMN`，**绝不 DROP 重建**（保护三项目审计历史）。
  该表的 `meta` 与三枚二级索引以根仓 `call_log.py` 为准，本项目兜底 DDL 随步对齐。

## 六、与 QED-Engine 的交互与同步契约

### 6.1 共享表形状归正本（R2/R3）

`qed_domain`/`qed_course` 的**结构所有权归 QED-Engine 根仓库**，本项目为受托物理建表方。形状变更
顺序恒定：根仓改 master 与接口契约、通知消费方 → 本项目随 ORM 与 `ensure_schema` 落地 → 重建自愈
完成后回执根仓登记。本项目对这两表写**行数据**（API 端点 + CLI），不改其形状定义。

### 6.2 命名空间互不直连（R2）

本项目不读根私有 `qe_*` 与 Axiom-Flow `af_*`；8900 消费本项目 `qt_*` 一律经 8901 HTTP API 透传
（如 `GET /api/v1/books?kind=paper&domain_id=&course_id=` → 根仓 `GET /api/v1/papers/books` 纯透传
→ 8903 展示）。响应行必须携带 `kind`/`course_id`/`download_state`/`meta`，否则消费侧无法分桶。
`qed_llm_calls` 三项目可写是唯一跨项目直写例外（见 5.8）。

### 6.3 8900 离线降级直写白名单

根仓「服务独立性铁律」要求 8901 离线时 8903 仍可维护领域/课程，故允许 8900 降级直写下列白名单列
（逐列口径以根仓 master 4.4 读写矩阵为准，本文只登记本项目受托建表侧的知情面）：

| 表 | 8900 离线直写允许列 | 禁止列（探索产物，只归本项目写） |
| --- | --- | --- |
| `qed_domain` | description、stages、exploration_stage、explore_pending | level、scope、classic_tracks、path_results、meta |
| `qed_course` | stage、sort_order、description、aliases | track、related_targets、exploration_stage、explore_pending、meta |

> 课程 `exploration_stage`/`explore_pending` 应然只归 8901 写（经 `PATCH /courses` 透传）；根侧现状
> 仍直写属越界，登记为根仓缺陷，本白名单不因此放宽。

### 6.4 镜像承接声明

本文承接根仓 master T7「对方两份文档的唯一事实源声明改为镜像的请求」：本项目对 `qed_*` 共享表的
定性由「设计文档落点/唯一事实源」**降级为镜像**——形状正本在根仓，本文只承载受托建表面事实
（ORM 建表、自愈、红线迁移、等价展示 DDL）。旧 `database-shared-tables.md` 头部「本文件是 `qed_*`
设计文档落点」声明随本文合并归档而废止（ADR 0012）。

## 七、变更与运维

### 7.1 Schema 自愈（ADR 0006：模型即 schema）

Alembic 迁移链已退役；`ensure_schema(engine)` 启动自愈取代 `alembic upgrade head`：
- `Base.metadata` 声明的 7 张表——缺失 → `create_all` 补建；列集/主键与模型不一致 → DROP+CREATE
  全表重建（统一含受托建表的 `qed_domain`/`qed_course`）；幂等；MySQL 下重建时挂起 FK 检查，
  `qt_sources` 外键对新表自愈。
- `_table_drifted` 只比**列名集与主键**，不比列**类型/宽度/可空性/索引**——故加列（列名集漂移）
  触发重建、改宽度（类型漂移）不被检测须手工 `ALTER MODIFY`。
- `qed_llm_calls` 特判：缺失按对齐根仓的兜底 DDL 建表、缺列增量 `ALTER ADD COLUMN`，绝不 DROP 重建。

### 7.2 私有表加列/改列红线顺序（防数据丢失）

`qt_books`/`qt_knowledge`/`qt_selections` 承载人工决策与报告快照，一旦被 `ensure_schema` 重建即
不可从事实源重放。硬顺序（每表）：**① `mysqldump` 备份进 `<data_root>/backups/<日期>-<任务>/`
→ ② 先 ALTER 磁盘表 → ③ 才改 `models.py` → ④ 启动验证 `ensure_schema` 返回 `(created,rebuilt)==(0,0)`**。
三步不得拆到不同提交跨顺序落地；先提交模型、后补 DDL 会在下次启动清空表。

### 7.3 受托建表共享表的红线

`qed_domain`/`qed_course` 加列/改宽度同走 7.2 红线（重建会清 `path_results`/`explore_pending`，
须择窗先备份），且形状变更须先经根仓登记（R3/6.1）。

### 7.4 生产库窗口（D 类转人工）

生产 `qed` 库的 DDL 执行属**人工窗口**，本文不安排执行；本文与迁移脚本只在 `qed_test` 与代码侧
落地。生产迁移语句随对应设计/计划文档给出，由人工择窗备份后执行。

### 7.5 库内现状（一次性事实）

- `qt_sources.book_id` VARCHAR(100) 与 `qt_books.book_id` VARCHAR(32) 宽度不匹配（FK 兼容历史遗留，
  维持不改）。
- 生产 `qed` 库 `qt_books` 的 QED-071/068/076 迁移（内容身份三列、`kind`/`course_id`、
  `download_state`/`meta`、`domain_id` 宽度 64）尚未执行，走 1.0 收尾重建/人工窗口。
- `qt_books.meta`/`qt_knowledge.meta` 为 QED-076 新增列，`qed_test` 已 ALTER、生产 `qed` 未动。

## 八、守护与验证

| 守护面 | 测试 | 断言 |
| --- | --- | --- |
| 模型形状 | `tests/test_db_models.py` | 列集/枚举/默认值随 `models.py` |
| 自愈幂等 | `tests/test_schema.py`（SQLite） | 缺表补建 / 列不一致重建 / 幂等 / 未声明表不碰 / `qed_llm_calls` 缺列增量补齐且不 DROP |
| 状态机迁移 | `tests/test_knowledge_repository.py` | 两套迁移表合法路径 + 非法迁移 409 |
| 真实 MySQL 冒烟 | `tests/test_schema_mysql_smoke.py` | 仅 `QED_DB_NAME=qed_test` 时执行（默认 skip）：`ensure_schema` 幂等 + 7 张表契约列 + `qed_llm_calls` 扩展列 |
| 受托建表镜像 | `tests/test_schema.py` / `test_db_models.py` | `qed_domain`/`qed_course` 比对列名·列序·类型·可空性（不比对逐字），跟随 `models.py` |
| 文档治理 | `tests/test_documentation.py` | 本文登记入口白名单 + DESIGN_DOCS 元数据（实现状态/关联代码/关联测试）+ 链接可解析；旧两文转 history 白名单 |

**验证方式**：单元（models 枚举/状态机/repository CRUD，SQLite mock）→ schema 自愈（SQLite）→
真实 MySQL 冒烟（`qed_test`）→ 服务启动 `qed-tracker serve` 执行 `ensure_schema`（DB 不可用软降级）
→ 文档守护全绿。门禁解释器 `D:/software/anaconda3/envs/QED_env/python.exe -m pytest`。
