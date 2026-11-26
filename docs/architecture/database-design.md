# 数据库实现与迁移说明（QED-Tracker 建表面实现镜像）

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-27
确认状态：暂定
需求方：QED-Tracker（`qt_*` 五张私有表建表面；`qed_domain`/`qed_course` 受托物理建表面）
关联代码：`src/qed_tracker/db/models.py`（`Base.metadata` 七张声明表的实现形状）、`src/qed_tracker/db/schema.py`（`create_all`/`ensure_schema` 建表与自愈）、`src/qed_tracker/db/knowledge_repository.py`（两套正交状态机）、`src/qed_tracker/db/selection_repository.py`、`src/qed_tracker/db/tasks_repository.py`、`src/qed_tracker/courses.py`
关联测试：`tests/test_db_models.py`、`tests/test_schema.py`、`tests/test_schema_mysql_smoke.py`、`tests/test_knowledge_repository.py`、`tests/test_documentation.py`
关联 ADR：[ADR 0012](../adr/0012-database-design-doc-consolidation.md)、[ADR 0006](../adr/0006-database-model-as-schema-rebuild.md)、[ADR 0001](../adr/0001-tracker-service-architecture.md)、[ADR 0035](../../../docs/adr/0035-unified-sixteen-table-database-design.md)（全库设计正本集中）
取代：[数据库专用表设计](../history/database-private-tables.md)、[数据库共享表设计](../history/database-shared-tables.md)（历史文档，已由本文承接）

> 全库 16 表列级设计正本只在根文档 `../../../docs/architecture/database-design.md`。本篇只说明
> `qt_*` 建表面、运行约束、索引/外键现状、与根文档的同步方式；保留的列清单/DDL 是实现镜像。
> Tracker 无迁移链；`src/qed_tracker/db/models.py` 即 schema，`Base.metadata.create_all` 与
> `ensure_schema` 负责建表。生产 `qed` 库的 DDL 执行属人工窗口。

## 一、范围与正本边界

QED-Tracker 运行在 8901，只拥有 `qt_knowledge`、`qt_books`、`qt_sources`、`qt_tasks`、
`qt_selections` 五张私有表。`qed_domain`、`qed_course` 由 QED-Engine 所有，Tracker 只受托物理
建表并写行数据；`qed_llm_calls` 是共享调用审计表，Tracker 在本地模型直连时写入。

`Base.metadata` 声明七张表：上述五张 `qt_*` 表与两张 `qed_*` 表。`ensure_schema` 另对
`qed_llm_calls` 做缺失建表与缺列追加，但绝不重建该审计表。其他服务表不由 Tracker 定义、读取或
创建。

事实优先级如下：

| 事实 | 维护位置 |
| --- | --- |
| 全库 16 表的列级设计 | 根文档 `../../../docs/architecture/database-design.md` |
| Tracker ORM 与建表执行形状 | `src/qed_tracker/db/models.py`、`src/qed_tracker/db/schema.py` |
| 本篇列清单与 DDL | 实现镜像，随 ORM 同步，不替代根文档 |
| 服务端口与跨服务边界 | `../../../docs/architecture/four-service-architecture.md`、`../../../docs/architecture/api-contracts.md` |

镜像 DDL 对齐 ORM 的列名、列序、类型、可空性、主键、索引与外键。ORM 的 Python `default=`
属于应用层默认值，不是数据库 `server_default`，因此镜像 DDL 不写 `DEFAULT` 子句；状态枚举在
应用层校验，数据库列使用 `VARCHAR`。

## 二、实现与迁移机制

### 2.1 无迁移链，模型即 schema

Tracker 不引入 Alembic 或其他迁移链。`models.py` 的 `Base.metadata` 是 Tracker 建表形状的
实施事实源，`schema.py::ensure_schema` 在服务启动路径核对并执行建表：

| 场景 | `ensure_schema` 行为 |
| --- | --- |
| `Base.metadata` 中的表缺失 | 收集缺失表，调用 `Base.metadata.create_all` 补建。 |
| 已存在表的列名集合或主键漂移 | 先 DROP 漂移表，再 `create_all` 重建；MySQL 重建期间暂停外键检查。 |
| 仅列类型、宽度、可空性或索引漂移 | `_table_drifted` 不检测，须人工 `ALTER`，不会自动修正。 |
| `qed_llm_calls` 缺失 | 按 Tracker 的兜底定义创建。 |
| `qed_llm_calls` 已存在但缺少晚期列 | 对 `task`、`step`、`review_status`、`review_note` 执行 `ALTER ADD COLUMN`，绝不 DROP。 |
| 未声明且不是 `qed_llm_calls` 的表 | 不读取、不修改、不删除。 |

`create_all` 只创建缺失表，不会给已存在表补列或改列。列集/主键漂移触发的重建可能清空表内
数据，不能把 `ensure_schema` 当作无损迁移工具。

### 2.2 改列顺序与生产窗口

已有表加列、改列或改宽度的顺序固定为：

1. 在人工窗口备份目标表与相关数据。
2. 先对磁盘表执行经确认的 `ALTER`。
3. 再修改 `models.py`，同步本篇实现镜像与测试。
4. 启动验证 `ensure_schema` 返回 `(created, rebuilt) == (0, 0)`。

不得先提交模型、后补生产 DDL；否则下次启动可能因列集漂移重建表。`qed_domain`/`qed_course`
还必须先完成根文档登记，再执行上述顺序。

生产 `qed` 库的 DDL 放行与执行属人工窗口。自动化建面适用于开发、测试和显式验收环境；真实
MySQL 冒烟只允许 `qed_test`。本篇不安排生产 DDL，不授权隐式执行，也不把历史库读数当作当前
生产状态。

## 三、所有权与运行约束

### 3.1 表所有权

| 表 | 所有权 | Tracker 行为 |
| --- | --- | --- |
| `qt_knowledge` | Tracker 私有 | 建表、读写、维护教程两态状态机。 |
| `qt_books` | Tracker 私有 | 建表、读写、维护选用/下载/持有状态与资源文件指针。 |
| `qt_sources` | Tracker 私有 | 建表、读写渠道尝试；模型判断只留痕，不改资源事实。 |
| `qt_tasks` | Tracker 私有 | 建表、读写后台任务状态、进度、结果与错误。 |
| `qt_selections` | Tracker 私有 | 建表、读写论文选择报告快照。 |
| `qed_domain` | QED-Engine 所有 | 受托建表并写领域行数据，结构随根文档。 |
| `qed_course` | QED-Engine 所有 | 受托建表并写课程行数据，结构随根文档。 |
| `qed_llm_calls` | QED-Engine 所有 | 本地模型直连时写调用账；兜底建表与缺列追加，不重建。 |

### 3.2 消费与写入边界

- 8903 前端不直连数据库；8900 消费 `qt_*` 只经 8901 HTTP API 透传。
- Tracker 不直连其他项目私有表。跨命名空间的领域、课程坐标保持应用层逻辑引用，不建物理外键。
- `qed_domain`/`qed_course` 的列级语义归根文档；Tracker 只维护受托建表面与行数据，不自行升格为结构所有者。
- 模型输出只用于检索计划和可审阅评估；判断留痕写 `qt_sources.note` 与 `qed_llm_calls`，下载和登记由确定性服务执行。
- MySQL 未配置或不可用时，依赖数据库的端点按契约显式返回 409，不回退到 JSON 文件事实源。

### 3.3 状态与文件指针

- `qt_knowledge.status`：`draft → confirmed`，两态；人工定稿位置不由模型写入。
- `qt_books.status`：`candidate → decided/parallel/retired`，`parallel → decided/retired`，`decided → retired`；`retired` 为终态。
- `qt_books.download_state`：`none → downloading → downloaded → verified`，并允许 `downloading → failed/none`、`failed → downloading`；下载操作要求 `status=decided`。
- `qt_books.holding` 与下载态正交；`mark_owned` 是成品登记与持有态写入的确定性入口。
- `qt_tasks.status`：`queued → running → succeeded/failed`；服务启动把残留 `queued`/`running` 标为 `failed`，错误为 `ORPHANED`。
- `qt_selections.status` 是报告快照字段，不是任务状态机；当前报告形态为 `schema_version=3`，快照主体在 `payload`。
- `qt_books.file_path` 保存数据根相对路径；数据库保存资源事实与文件指针，PDF 字节保存在文件根。路径变化不改变内容身份。

## 四、索引与外键现状

以下为 ORM 与实现镜像表达的当前结构，不代表生产库已完成同步；生产状态须在人工窗口核对。

| 表 | 主键 | 二级索引 | 物理外键 |
| --- | --- | --- | --- |
| `qt_knowledge` | `knowledge_id` | `ix_qt_knowledge_course_id`、`ix_qt_knowledge_status` | 无 |
| `qt_books` | `book_id` | `ix_qt_books_kind`、`ix_qt_books_status`、`ix_qt_books_download_state`、`ix_qt_books_holding`、`ix_qt_books_priority`、`ix_qt_books_domain_id`、`ix_qt_books_course_id`、`ix_qt_books_sha256` | 无 |
| `qt_sources` | `source_id` | `ix_qt_sources_book` | `book_id → qt_books.book_id` |
| `qt_tasks` | `task_id` | `ix_qt_tasks_status`、`ix_qt_tasks_type` | 无 |
| `qt_selections` | `selection_id` | `ix_qt_selections_status`、`ix_qt_selections_created_at` | 无 |
| `qed_domain` | `domain_id` | 无额外索引 | 无 |
| `qed_course` | `course_id` | `ix_qed_course_domain_id` | 无 |
| `qed_llm_calls` | `id` | 由根文档与根服务实现维护 | Tracker 不重建、不删除 |

`qt_books.sha256` 是普通索引，不是唯一键；相同内容可被多个资源行引用。`qt_knowledge.course_id`、
`qt_books.domain_id`、`qt_books.course_id` 与 refs 中的资源引用均为逻辑引用。

> **待裁决实现偏差**：`qt_sources.book_id` 为 `VARCHAR(100)`，`qt_books.book_id` 为
> `VARCHAR(32)`，宽度不一致。当前 ORM 与镜像 DDL 原样保留该外键声明和两列宽度，不在本篇修正，
> 也不据此改 ORM 或数据库。由于 `ensure_schema` 不检测类型/宽度漂移，自动自愈不会消除此偏差。

## 五、qt_* 实现镜像

本节保留的列清单与 DDL 用于核对 Tracker 当前建表面。列语义以根文档为准，镜像随 `models.py`
同步；应用层默认值与状态校验不写成数据库默认值或数据库枚举。

### 5.1 qt_knowledge

**用途**：一套教程或一组课程延展资料归类，承载教程简介与教材、习题集、平行读物引用。

**涉及模块**：`models.py::QtKnowledge`、`knowledge_repository.py`、`api/main.py`、`main_line/`。

| 字段 | 类型 | 键 | 可空 | 说明 |
| --- | --- | --- | --- | --- |
| `knowledge_id` | VARCHAR(32) | PK | 否 | 教程标识，服务端确定性生成。 |
| `course_id` | VARCHAR(64) | IDX | 否 | 所属课程的逻辑引用。 |
| `kind` | VARCHAR(24) | – | 否 | `tutorial` 或 `other_material`。 |
| `set_no` | VARCHAR(4) | – | 否 | 套标记；应用层默认空串。 |
| `name` | VARCHAR(128) | – | 否 | 教程名或资料分类名。 |
| `position` | VARCHAR(24) | – | 否 | 学习阶段。 |
| `intro` | TEXT | – | 否 | 套级简介。 |
| `textbook_ref` | JSON | – | 否 | 教材引用数组；应用层默认空数组。 |
| `exercise_ref` | JSON | – | 是 | 习题集引用数组。 |
| `parallel_ref` | JSON | – | 是 | 平行读物引用数组。 |
| `status` | VARCHAR(24) | IDX | 否 | `draft`/`confirmed`；应用层默认 `draft`。 |
| `confirmed_at` | DATETIME | – | 是 | 人工定稿时间。 |
| `notes` | TEXT | – | 是 | 审阅备注或退役说明。 |
| `meta` | JSON | – | 是 | 扩展槽。 |
| `created_at`/`updated_at` | DATETIME | – | 否 | 创建/最后更新时间。 |

```sql
CREATE TABLE IF NOT EXISTS qt_knowledge (
  knowledge_id VARCHAR(32) NOT NULL COMMENT '教程标识（主键）：kt-{课程缩写}-{set_no}，服务端生成',
  course_id VARCHAR(64) NOT NULL COMMENT '所属课程标识（逻辑引用 qed_course.course_id）',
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
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  PRIMARY KEY (knowledge_id),
  KEY ix_qt_knowledge_course_id (course_id),
  KEY ix_qt_knowledge_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='教程表：登记一套教程或一组课程延展资料，承载套级简介与教材/习题集/平行读物引用数组';
```

不设课程与套号的数据库唯一键；应用层负责幂等查重与冲突处理。

### 5.2 qt_books

**用途**：域级资源库，一行一个书本、论文、博客或网页资源的选用、下载与持有事实。物理表名与
`book_id` 保留，资源类别由 `kind` 区分。

**涉及模块**：`models.py::QtBook`、`knowledge_repository.py`、`application/book_fetch.py`、
`application/resources.py`、`api/main.py`。

| 字段 | 类型 | 键 | 可空 | 说明 |
| --- | --- | --- | --- | --- |
| `book_id` | VARCHAR(32) | PK | 否 | 资源标识，服务端确定性生成。 |
| `title` | VARCHAR(256) | – | 否 | 资源名称。 |
| `original_title` | VARCHAR(256) | – | 是 | 原题。 |
| `part` | VARCHAR(8) | – | 否 | 卷标识；应用层默认空串。 |
| `authors` | JSON | – | 否 | 作者列表；应用层默认空数组。 |
| `publisher` | VARCHAR(128) | – | 否 | 出版社；应用层默认空串。 |
| `edition` | VARCHAR(64) | – | 否 | 版本；应用层默认空串。 |
| `year` | INT | – | 是 | 出版年份。 |
| `language` | VARCHAR(8) | – | 否 | 主要语言。 |
| `roles` | JSON | – | 否 | 资源角色；应用层默认空数组。 |
| `kind` | VARCHAR(16) | IDX | 否 | `book`/`paper`/`blog`/`webpage`；应用层默认 `book`。 |
| `status` | VARCHAR(24) | IDX | 否 | 选用状态；应用层默认 `candidate`。 |
| `download_state` | VARCHAR(16) | IDX | 否 | 下载生命周期；应用层默认 `none`。 |
| `retire_reason` | VARCHAR(500) | – | 否 | 退役原因；应用层默认空串。 |
| `holding` | VARCHAR(8) | IDX | 否 | `owned`/`missing`；应用层默认 `missing`。 |
| `file_path` | VARCHAR(512) | – | 是 | 数据根相对 PDF 路径。 |
| `sha256` | VARCHAR(64) | IDX | 是 | 内容身份，普通索引。 |
| `size_bytes` | BIGINT | – | 是 | 文件字节数。 |
| `page_count` | INT | – | 是 | PDF 页数。 |
| `priority` | INT | IDX | 是 | 人工补书优先级。 |
| `notes` | TEXT | – | 是 | 备注。 |
| `meta` | JSON | – | 是 | 扩展槽。 |
| `domain_id` | VARCHAR(64) | IDX | 否 | 所属领域逻辑引用；应用层默认空串。 |
| `course_id` | VARCHAR(64) | IDX | 否 | 落位课程逻辑引用；应用层默认空串。 |
| `created_at`/`updated_at` | DATETIME | – | 否 | 创建/最后更新时间。 |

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
  roles JSON NOT NULL COMMENT '资源角色：textbook/exercises/solutions',
  kind VARCHAR(16) NOT NULL COMMENT '资源类别（开放式）：book=书本；paper=论文；blog=博客；webpage=网页',
  status VARCHAR(24) NOT NULL COMMENT '选用状态：candidate=候选；decided=选用；parallel=平行读物；retired=退役',
  download_state VARCHAR(16) NOT NULL COMMENT '下载生命周期（与 status 正交，仅 status=decided 可操作）：none/downloading/downloaded/verified/failed',
  retire_reason VARCHAR(500) NOT NULL COMMENT '退役原因（retired 时必填）',
  holding VARCHAR(8) NOT NULL COMMENT '持有状态：owned=已到手；missing=未持有',
  file_path VARCHAR(512) COMMENT 'PDF 文件路径（数据根相对）',
  sha256 VARCHAR(64) COMMENT '文件内容 SHA-256 小写十六进制；同内容多书可重复，普通索引',
  size_bytes BIGINT COMMENT '文件字节数',
  page_count INT COMMENT 'PDF 页数',
  priority INT COMMENT '补书优先级：0=P0/1=P1/2=P2/NULL',
  notes TEXT COMMENT '备注（人读散文）',
  meta JSON COMMENT '扩展槽：未定档字段先入本列（只读不筛）；定档后升实体列并清对应键',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域标识（逻辑引用 qed_domain.domain_id）',
  course_id VARCHAR(64) NOT NULL COMMENT '落位课程标识：空串=领域级；教程归属由 qt_knowledge refs 承载',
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
  COMMENT='资源库表：登记资源（书本/论文/博客/网页）的选用状态、下载状态与持有状态；下载执行由 qt_sources 承载';
```

`status` 与 `download_state` 是两套正交状态机，非法迁移返回 409。`mark_owned` 同时完成成品登记、
`download_state=downloaded` 与 `holding=owned`；机器验收后再迁移到 `verified`。

### 5.3 qt_sources

**用途**：一次资源渠道尝试一条记录，`ok` 表达成败。模型判断与内容校验说明可写 `note` 留痕，
不覆盖 `qt_books` 的资源事实。

```sql
CREATE TABLE IF NOT EXISTS qt_sources (
  source_id VARCHAR(100) NOT NULL COMMENT '渠道标识（主键）：src_<md5>',
  book_id VARCHAR(100) NOT NULL COMMENT '所属资源（待裁决宽度偏差）',
  channel VARCHAR(24) NOT NULL COMMENT '渠道（manual/internet_archive/open_library/google_books/libgen_li/arxiv）',
  provider_id VARCHAR(200) NOT NULL COMMENT '提供方标识',
  page_url VARCHAR(1000) NOT NULL COMMENT '页面地址',
  download_url VARCHAR(1000) NOT NULL COMMENT '下载地址',
  file_keywords VARCHAR(500) NOT NULL COMMENT '检索关键词',
  ok TINYINT(1) NOT NULL COMMENT '是否成功（ORM Boolean；1=成功；0=失败）',
  note VARCHAR(1000) NOT NULL COMMENT '备注与判断留痕',
  attempted_at DATETIME NOT NULL COMMENT '尝试时间',
  PRIMARY KEY (source_id),
  KEY ix_qt_sources_book (book_id),
  CONSTRAINT qt_sources_ibfk_1 FOREIGN KEY (book_id) REFERENCES qt_books (book_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='渠道表：记录资源下载渠道尝试及成败，用于归因成功来源与评估渠道有效性';
```

`models.py::QtSource.ok` 是 SQLAlchemy `Boolean`，MySQL 镜像 DDL 使用 `TINYINT(1)`。
`book_id` 的 `VARCHAR(100)` 与 `qt_books.book_id` 的 `VARCHAR(32)` 不一致，按第四章保留为
待裁决实现偏差。

### 5.4 qt_tasks

**用途**：后台任务记录。状态、进度、结果和错误均持久化到数据库，不使用 `meta/tasks/` JSON。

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
  COMMENT='后台任务表：一行一个后台任务记录';
```

任务执行器并发上限为 2，活动任务去重冲突返回 409；失败任务不自动重试。

### 5.5 qt_selections

**用途**：论文选择报告快照。少量实体列承载过滤与排序，其余报告内容折进 `payload` JSON；
`payload` 位于 `updated_at` 之后。

```sql
CREATE TABLE IF NOT EXISTS qt_selections (
  selection_id VARCHAR(100) NOT NULL COMMENT '选择报告标识（主键）',
  schema_version INT NOT NULL COMMENT 'Schema 版本号（3=payload 形态）',
  status VARCHAR(24) NOT NULL COMMENT '状态（planning/no_candidates/ranked/no_recommendations/failed）',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '最后更新时间',
  payload JSON NOT NULL COMMENT '报告快照：profile/temporary_goal/allowed_categories/search_plan/search_failures/excluded_existing/candidates/assessments/recommendations/model/downloads/error',
  PRIMARY KEY (selection_id),
  KEY ix_qt_selections_status (status),
  KEY ix_qt_selections_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
  COMMENT='论文选择报告表：一行一个报告，实体列承载索引/排序键，报告快照折进 payload JSON';
```

`SelectionStore` 维持 dict-in/dict-out：读取时摊平 `payload`，写入时按实体列白名单折叠。

## 六、qed_* 受托建表面实现镜像

`qed_domain`、`qed_course` 的列级设计正本在根文档
`../../../docs/architecture/database-design.md`。本节 DDL 只镜像 Tracker ORM 的受托建表形状，
不复制根文档的完整语义、规则或其他表。

### 6.1 qed_domain

**涉及模块**：`models.py::QedDomain`、`schema.py::ensure_schema`、`courses.py`。

```sql
CREATE TABLE IF NOT EXISTS qed_domain (
  domain_id VARCHAR(64) NOT NULL COMMENT '领域标识（主键，创建后不可改值）',
  name VARCHAR(100) NOT NULL COMMENT '领域名称',
  description TEXT NOT NULL COMMENT '学科介绍',
  level VARCHAR(50) NOT NULL COMMENT '默认学习层级',
  scope TEXT NOT NULL COMMENT '学科知识边界描述',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  classic_tracks JSON NOT NULL COMMENT '课程方向',
  stages JSON NOT NULL COMMENT '学习阶段顺序',
  path_results JSON COMMENT '学习流程',
  explore_pending JSON COMMENT '探索待确认载荷',
  meta JSON COMMENT '扩展槽',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### 6.2 qed_course

**涉及模块**：`models.py::QedCourse`、`schema.py::ensure_schema`、`courses.py`。

```sql
CREATE TABLE IF NOT EXISTS qed_course (
  course_id VARCHAR(64) NOT NULL COMMENT '课程标识（主键，创建后不可改值）',
  domain_id VARCHAR(64) NOT NULL COMMENT '所属领域',
  sort_order INT NOT NULL COMMENT '学习顺序',
  name VARCHAR(200) NOT NULL COMMENT '课程名称',
  aliases JSON NOT NULL COMMENT '别名列表',
  track VARCHAR(50) NOT NULL COMMENT '课程所属学术方向',
  stage VARCHAR(32) NOT NULL COMMENT '所属阶段（基础/主干/分支/前沿）',
  prerequisites JSON NOT NULL COMMENT '先修课程',
  related_targets JSON NOT NULL COMMENT '已验收关联目标',
  description VARCHAR(1000) NOT NULL COMMENT '课程介绍',
  exploration_stage VARCHAR(20) NOT NULL COMMENT '流程状态',
  explore_pending JSON COMMENT '探索待确认载荷',
  meta JSON COMMENT '扩展槽',
  created_by VARCHAR(16) NOT NULL COMMENT '创建人',
  updated_by VARCHAR(16) NOT NULL COMMENT '最后更新人',
  created_at DATETIME NOT NULL COMMENT '创建时间',
  updated_at DATETIME NOT NULL COMMENT '更新时间',
  PRIMARY KEY (course_id),
  KEY ix_qed_course_domain_id (domain_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

两张表均无数据库 `server_default`，默认值由 Tracker 应用层提供。宽度、可空性或索引变化不会被
`ensure_schema` 自动识别，必须按第二章人工改列；列集或主键变化会触发重建，须先备份。

## 七、与根文档同步

1. **全库设计变化**：先改根文档 `../../../docs/architecture/database-design.md`，再同步 Tracker
   的 ORM、本篇实现镜像与测试；跨服务契约同时核对
   `../../../docs/architecture/api-contracts.md`。
2. **`qt_*` 私有表变化**：根文档登记全库列级设计，Tracker 同轮更新 `models.py`、镜像 DDL、
   仓储/状态机与测试；已有生产表按人工窗口先备份、先 ALTER、后改模型。
3. **`qed_domain`/`qed_course` 变化**：根文档先定形状并通知消费方，Tracker 再随 ORM 与
   `ensure_schema` 落地，完成后回执根文档；受托建表不转移结构所有权。
4. **`qed_llm_calls` 变化**：跟随根文档与根服务实现；Tracker 只维护缺失建表与缺列追加，不得
   DROP 重建审计历史。
5. **生产放行**：所有生产 `qed` DDL 由人工窗口备份、执行并验证；开发/测试通过不等于生产已同步。

## 八、验证

| 验证面 | 测试 | 覆盖 |
| --- | --- | --- |
| ORM 形状 | `tests/test_db_models.py` | 七张声明表的列集、类型、枚举与应用层默认值。 |
| 建表自愈 | `tests/test_schema.py` | 缺表补建、列集/主键漂移重建、幂等、未声明表不碰、`qed_llm_calls` 缺列追加且不 DROP。 |
| 状态机与仓储 | `tests/test_knowledge_repository.py` | 教程两态、资源选用/下载状态、持有登记与非法迁移。 |
| 真实 MySQL | `tests/test_schema_mysql_smoke.py` | 默认跳过；仅 `qed_test` 执行建表与幂等冒烟。 |
| 文档治理 | `tests/test_documentation.py` | 元数据、链接、代码/测试引用与实现镜像入口。 |

验证顺序为 ORM/仓储单元测试 → SQLite schema 自愈 → 显式 `qed_test` MySQL 冒烟 → 服务启动路径
核对。生产库验证只在人工窗口进行，不以测试库结果替代生产回执。
