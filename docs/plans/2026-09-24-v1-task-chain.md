# v1.0 后续任务链条梳理（初稿，对照根仓库 ARCH-024）

状态：Proposed（历史三主线链条已于 2026-09-24 评审；现行 QED-081 协作守则待用户确认）
实现状态：In Progress
确认状态：暂定
任务类型：长期任务（QED-081 当前承载体；原文保留历史链条证据）
最后更新：2026-11-27
需求方：用户（参照 QED-Engine 根仓库 ARCH-024「QED-Tracker（V1.0）持续优化轮」）
目标项目：QED-Tracker
评审方：用户
关联设计：[论文发现设计](../design/paper-discovery.md)、[下载管线设计](../design/download-pipeline.md)、
[探索管线设计](../design/exploration-pipeline.md)、[服务管理设计](../design/service-management.md)
关联 Tracker：QED-067 / QED-068 / QED-069 / QED-070（根侧对应 ARCH-024 滚动壳）／QED-078（REQ-128，已作废关闭）／QED-080（承接根仓库 REQ-119）／QED-081（承接根仓库 REQ-124，长期守则行）／QED-082（承接根仓库 REQ-121）／QED-083（承接根仓库 DEFECT-024，已落地关闭）
关联计划：[QED-067 计划（已归档）](../history/baselines/2026-09-14-local-llm-langchain.md)、[QED-068 计划](../history/baselines/2026-09-14-paper-pipeline-alignment.md)、
[QED-069 计划](2026-09-14-download-channel-evaluation.md)、[QED-070 台账](2026-09-14-bugfix-ledger.md)、
[DeepTutor 调研稿（已归档）](../history/baselines/2026-09-21-deeptutor-survey.md)
归档判定：待关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定

> 2026-11-27 起，本文的“三主线”内容只作历史评审证据；现行任务结构以[待办列表](../trackers/todo.md)的
> 下载链路优化轮、探索链优化轮、本地资源梳理轮、普通修复轮与长期任务表为准。QED-081 的现行守则见
> 「工具与模型共同协作守则」节。

## 目标与成功标准

**目标**：对照根仓库 ARCH-024 三线范围（本地模型链路 / 论文探索和下载 / 下载链路评估与 bug 修复），
把本仓 v1.0 的全部后续任务梳理成一条可排期的链条：明确主要任务次序、依赖关系、跨项目接口与
待裁决项，并登记进 todo 与本计划。**本计划只梳理与登记，不实现。**

**成功标准**：

1. 三线 → 本仓任务/子任务的映射无缺口（ARCH-024 滚动壳每条线都能指回本仓台账行）。
2. 任务链条的批次顺序与依赖理由经用户评审确认，作为 v1.0 排期依据。
3. 待裁决项（调研稿 §7 遗留）集中列出，一次评审可全部裁决。

**v1.0 交付口径（用户裁决 2026-09-24）**：v1.0 = **三条主线全部交付 + ARCH-024 三线优化
收口**，以本计划为口径索引；分主线口径与风险见「三主线与 v1.0 交付口径」节。

## ARCH-024 三线 → 本仓任务映射

| 根侧线 | 范围（根侧裁决 2026-09-22） | 本仓承接任务 | 缺口/备注 |
| --- | --- | --- | --- |
| 线 1 本地模型链路 | 仅限服务 LLM 检索/选书业务的模型调用：配置、稳定性与降级 | QED-067（067-1 网关冒烟 + 067-2~5 编排层）；降级面已落一半：068-2 检索计划 fallback、`llm_client` 预算/超时 | 8900 可用性与监督器归根侧 ARCH-028 稳定性轮，本仓不重复建设，只在 067-1 冒烟口径中消费；网关 `task/step` 留痕扩展是前置 REQ（见跨项目接口 ①） |
| 线 2 论文探索和下载 | arXiv/论文源适配器、批量探索与下载质量 | QED-068 全部子任务（068-1 检索参数、068-2 plan@v2+fallback、068-3 报告溯源 schema v2、068-5 8901 任务化、068-4 收口） | 068 详细方案已评审就绪（2026-09-21 裁决：fallback 接受、years_limit 默认 3），待排期 |
| 线 3 下载链路评估与 bug 修复 | 下载校验/重试/失败面复盘；8901 透传与 8903 消费面 | QED-069（qt_sources 渠道评估 + REQ-020② 找得率回执）、QED-070（缺陷台账）、QED-068-4（downloader 安全件：SSRF 逐跳/流式硬顶/重复双报）、长期 QED-054 | QED-069 现状仍是「说明 + 简要计划」，需按 068 同款方式细化后才能排期实施 |

## 三主线与 v1.0 交付口径（裁决 2026-09-24）

v1.0 判定「完成」= 下表三主线全部达到交付口径 + E 收口轮完成。任何一条不满足即 v1.0 未达
收口条件，须由用户裁决降级或顺延，**不得静默砍项**。

| 主线 | 承载 | v1.0 交付口径 | 风险/前置 |
| --- | --- | --- | --- |
| ① 本地模型接入与编排 | QED-067 | 067-1~5 全交付：网关端到端留痕、LCEL 适配层、声明式配置加载器、领域探索 mock 全链、真实 MCP 只读工具 + 人工冒烟 + 与 domain@v4 的 A/B 对照报告经用户评审 | 067-1 若确认网关不支持 `task/step` 透传，须**立即**向根仓库提 REQ（A 批次内），给根侧留排期窗口；REQ 未回填则 067-5 真实链留痕降级为 `prompt_template` 口径，降级需用户裁决。**2026-11-01 状态**：QED-067 已关闭——067-1~4 交付、067-5 由 QED-073 W-10/W-14 真实抓取件顶替（用户裁决：与 QED-073 的 Q73-m 冲突以 QED-073 为准，`langchain-core` 退役归 W-12），计划 Retain 归档 |
| ② 论文探索与下载 | QED-068 | 068-1~5 全交付并收口（检索参数、plan@v2+fallback、schema v2 溯源、8901 任务化、downloader 安全件/重复双报/文档收口）；行为变化 B-1~B-5 全部落设计文档 | 唯一完全自含的主线，先行收口；068-5 落地后须通知根侧更新 8900 透传/8903 消费面（跨项目接口 ②） |
| ③ 下载链路评估与质量闭环 | QED-069 + QED-070 | 069：细化轮通过评审（含 #4/#7 裁决）→ 找得率/成功率统计口径落地 → 基线采集完成并回填来源评估矩阵 → **REQ-020② 回执根仓库**；070：v1.0 末期条目全部闭环或经用户裁决移交下期 | 基线采集依赖 068-4 收口后的真实下载行为（顺序不可颠倒）；采集有数据窗口期，是 v1.0 时间线上的天然尾项 |
| 收口轮 E | 全部 | 本期四任务（067~070）按台账关闭；调研稿遗留裁决全部落档；v1.0 末期按根侧 REQ-050/ADR 0010 做文档体系梳理，计划按 ADR 0009 做 Retain/Delete 归档 | 前置 = ①②③ 口径齐 |

> **2026-11-18 承载改判注**（用户裁决梳理轮，v1.0 口径不变、非静默砍项）：
> 主线① QED-067 已关闭，其探索链优化遗留与长期 QED-043 并入核心任务 **QED-086**（探索链
> prompt 与链路优化）；主线③ QED-069 与 QED-079 并入核心任务 **QED-085**（渠道与找得率收口，
> 用户裁决停止，恢复须重启裁决）；QED-070 台账与批次口径不变。批次 D 的「QED-069 细化轮」
> 自本注起读作 QED-085 重启后的对应工作。滚动行 QED-054 改写为守则行、QED-043 取消，
> 详见[待办列表](../trackers/todo.md)与两份核心计划。

## 任务链条（主要任务与批次）

依赖原则：纯离线可测件先行；真实模型/网关件等 067-1 结论；收口件最后；滚动台账不入批次。

| 批次 | 任务 | 前置 | 说明 |
| --- | --- | --- | --- |
| 0 裁决轮 | ✅ 本计划链条与三主线交付口径**已评审确认（2026-09-24）**；余留：① 各批次排期指定（068/067 先行）；② 调研稿 §7 遗留裁决（#4/#7、#11~#18，见下节）；③ QED-067 设计章节评审 | 本计划评审 | 一次评审可全部完成，不写代码；#4/#7 须在 D 批次（069 细化）前、#11~#18 须在 B 批次（067 设计定稿）前裁决 |
| A（并行，无真实模型依赖） | **068-1** arXiv 检索参数（相关度排序/过量抓取/years 窗口）；**067-1** 网关端到端冒烟 + 确认 `qed_llm_calls` 留痕字段（网关不支持 `task/step` 即在本批次内提根侧 REQ，留排期窗口） | 批次 0 | 068-1 全 fixture 测试；067-1 是线 1 的事实基座，产出决定 067-5 与 068-5 的审计口径 |
| B（管线与编排） | **068-2** plan@v2 查询纪律 + 确定性 fallback；**068-3** 报告溯源与 coverage（schema v2）；**067-2~4** langchain-core 适配 + 声明式配置加载器 + 领域探索 mock 全链 | 068-1；067 设计章节通过 | 068-2→068-3 严格顺序；067-2~4 默认测试全 mock，可与 068 线并行 |
| C（任务化与真实链路） | **068-5** 8901 论文推荐/下载任务化（含根侧透传消费衔接）；**067-5** 真实 MCP 只读工具接入 + 人工冒烟 + A/B 对照 | 068-3；067-1、067-2~4 | 068-5 需要根仓库知道 8901 新增端点（跨项目接口 ②）；067-5 需 8900/8901 在线 |
| D（评估与采集） | **068-4** 总体性优化收口（downloader 安全件 + 重复双报 + 文档收口）；**QED-069 细化轮 + 实施**（统计口径落地 → 基线采集 → 回填来源评估矩阵 → REQ-020② 回执） | 068-5；批次 0 的 #4/#7 裁决 | 068-4 的 SSRF/硬顶改动是 069 评估结论可信的前置；基线采集有数据窗口期，为 v1.0 时间线尾项 |
| E（v1.0 收口轮） | 本期四任务（067~070）台账关闭；067-5 A/B 对照报告经用户评审；调研稿遗留裁决落档；按根侧 REQ-050/ADR 0010 做 v1.0 末期文档体系梳理，计划按 ADR 0009 归档 | A~D 全部 | 任一主线口径不齐则升级用户裁决（降级或顺延），不静默砍项 |
| 滚动 | **QED-070** 缺陷台账；**QED-054** 来源探索与评估；**QED-043** prompt 优化模块 | — | 不入批次，发现即登记 |

## 跨项目接口（与根侧 ARCH-024 壳的同步点）

1. **① 网关留痕 REQ（067-1 产出）**：`POST /api/v1/llm/text` 若不支持 `task/step` 透传，
   向根仓库提 REQ；未支持前 067 编排先只透传 `prompt_template`（067 计划已记为联调遗留口径）。
2. **② 8901 任务化衔接（068-5）**：新增 `paper_recommend`/`paper_download` 后台任务与
   `/api/v1/papers/*` 端点后，按[跨项目协作规范](../standards/cross-project-collaboration.md)
   通知根侧更新 8900 透传与 8903 消费面（根侧登记进 ARCH-024 线 3）。
3. **③ 根侧 ARCH-024 三线登记表回填**：根壳三线目前全部「待登记」。本仓链条确认后，
   建议回填口径（由用户或根侧会话录入，根仓库不在本工作区内直接改）：
   - 线 1：QED-067（067-1 先行）、068-2 fallback、待裁项 #11~#18；
   - 线 2：QED-068-1~5 详细方案（2026-09-21 已裁决 fallback 与 years_limit=3）；
   - 线 3：QED-068-4 下载安全件、QED-069 渠道评估、QED-070 台账、OPS-001（8900 侧，非本仓）。
4. **④ REQ-020② 找得率回执（QED-069）**：口径已定义、基线待采集，采集完成即回执根仓库。

### 承载根仓库 REQ-119（四张共享表字段定档承接，2026-10-18 根侧代登）

| 项 | 值 |
| --- | --- |
| 需求方 | QED-Engine 根仓库（REQ-118 四表逐列定档轮 → 请求稿 REQ-119） |
| 目标项目 | QED-Tracker（8901） |
| 接口面 | 共享库 `qed_domain`／`qed_course` 两表形状 ＋ 本仓 `docs/architecture/database-design.md` 的 `qed_llm_calls` 快照节 ＋ 8901 课程／领域响应字段；无端口／协议／`.env` 变量变化 |
| 评审方 | 用户 |
| 执行方 | QED-Tracker 会话（`src/qed_tracker/db/models.py` ＋ `ensure_schema` ＋ 本仓 docs 与门禁） |
| 验收标准 | R1~R6 逐条回执（落地／推后／拒绝）并附本仓门禁输出；落地项须同批通知根侧随步其读写矩阵与 `shared_tables.py` 列清单 |

| ID | 对象 | 请求 | 本仓执行位 | 兼容性 |
| --- | --- | --- | --- | --- |
| R1 | `qed_domain`、`qed_course` | 各加一枚扩展槽 `meta JSON`（未定档字段先入本列，只读不筛；定档后升实体列并清空对应键），与四表同口径 | `src/qed_tracker/db/models.py` 两表声明 | 加法；但列集不一致触发自愈＝**整表 DROP+CREATE**，清 `path_results`／`explore_pending` 探索产物 → **择窗执行并先备份**（ADR 0006） |
| R2 | `qed_domain.domain_id`（PK）、`qed_course.domain_id` | 宽度 VARCHAR(32) → **VARCHAR(64)**，与根侧 `qed_knowledge_point.domain_id` 同宽（同一逻辑引用现两档宽度） | 同上 | 放宽、无截断风险（现网最长领域标识远小于 32）；与 R1 同批重建一次即可 |
| R3 | `domain_id`／`course_id` | 把「**主键不可变**」（创建后不得改值）写进本仓文档的写权限节 | `docs/architecture/database-design.md` | 纯文档登记，零 schema 变更；根侧以两列为坐标建 `idx_kp_domain` 检索，改值即碎引用且无级联约束 |
| R4 | `qed_domain.level`、`qed_domain.scope` | 只改**注释口径**（`level`＝默认学习层级如「本科」、`scope`＝学科知识边界描述），**不改列名** | `src/qed_tracker/db/models.py` 列 comment | 注释级；现注释交叉，改列名会破坏 8901 API 面 |
| R5 | `qed_domain.path_results`、`qed_course.related_targets` | **两列删除**（用户裁决，根侧 2026-10-18 定案），须连同 8901 响应字段与本仓 `docs/architecture/api-contracts.md` 的课程／领域响应清单一批摘除 | `src/qed_tracker/db/models.py`、`src/qed_tracker/db/knowledge_repository.py`、`src/qed_tracker/api/main.py`、`src/qed_tracker/courses.py`、`docs/architecture/api-contracts.md` | 破坏性契约变更；`related_targets` 全仓无生产者写非空值（唯一写点＝建课 `[]`）、`path_results` 有写入与透出，删除前须确认无消费依赖 |
| R6 | 本仓 `docs/architecture/database-design.md` 表 `qed_llm_calls` 快照节 | 该节自称「下列 DDL 即真实建表语句」，现缺 `meta` 列与三条二级索引、`provider` 注释仍旧口径 → ① 随步更新，或 ② **改为指针**指回建表方根仓库 `backend/qed_engine/services/llm/call_log.py`（事实源唯一），本仓只登记消费语义与「绝不 DROP 重建」约束 | `docs/architecture/database-design.md` | 纯文档；根侧启动期 `ensure_columns`／`ensure_comments`／`ensure_indexes` 已把真实表补齐，快照不改即漂移 |

- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红。
- `meta` 使用守则（随请求一并登记）：不进 `WHERE`、不建函数索引；不放密钥与个人信息；不放跨项目契约字段——
  需要过滤或参与唯一键即为该字段**定档**之时。
- **2026-11-01 本仓收敛（用户裁＝「拆成两半：形状归根侧、本仓只剩择窗执行」）**：R1~R4／R6 的落地事实与根侧
  2026-10-23 只读取证一致，本节不复述。**归属口径按本仓 [ADR 0012](../adr/0012-database-design-doc-consolidation.md)
  与[数据库设计](../architecture/database-design.md) R1／R3 更正**＝`qed_*` 结构所有权归根仓 master，本仓是**受托建表方**；
  形状变更须先改根仓 master 与接口契约，本仓再随 `db/models.py` 与 `ensure_schema` 落地——本仓只承担「被同步」的落地腿。
  据此，`QED-080` 行原措辞「形状变更一律走 `src/qed_tracker/db/models.py` ＋ `ensure_schema` 自愈」属**口径倒置**（把落地腿写成了决定权），
  该行已随批移出长期任务表、改列**普通任务轮**的一次性承接行，剩余只有两件＝① R5 两列摘除的本仓落地腿（须双仓同批，本仓不单方面删列）
  ② R1~R6 的逐条回执由本仓复核署名重出（现存回执系根侧 2026-10-23 代出、执行身份已披露在案）。长期任务表此后只留守则行与计划指针。
- **2026-11-18 R5 取消改判（用户裁＝「取消（撤销都删定档）」，本仓与根仓同批对齐）**：撤销 2026-10-18／10-23「两列都删」定档，
  `qed_domain.path_results` 与 `qed_course.related_targets` **长期保留**，R5 的「双仓同批改面清单」整体作废，根侧
  `shared_tables.py` 两枚离线腿**永久 dormant**（不再摘除）。必要性取证（本仓只读复核）＝两列现网零信息增量：
  `related_targets` 唯一写点＝建课 `[]`（`db/knowledge_repository.py:271`），全仓无生产者写非空值；`path_results` **DB 列**
  唯一可写通路＝`PATCH /api/v1/domains/{domain_id}`（`api/main.py:895`）→ `update_domain` 条件 setter
  （`knowledge_repository.py:304-305`），无任何客户端调用该通路；真实学习路径图 `{notes,edges,graph_td}` 落
  **courses.json 的 `path` 键**（confirm 处理器 `api/main.py:1265`）与报告响应（`:364`／`:824`），CLI 读 `report.path`
  （`cli.py:943`／`:949`），`orchestration/pipeline.py:137-146` 产出的是报告工件而非 DB 写。根 `web-ui/src` 零生产消费
  （仅 `stores/downloads.test.ts:308`／`:319` 的 `path_results: null` 夹具）。删除代价＝双仓破坏性契约变更＋约 13 个
  测试文件夹具翻动＋择窗备份重建，收益＝零。**原「活列」陈述更正**：根壳「遗留与移交」与本节 R5 行原称 `path_results`
  「有写入与透出」「活列…真在写（:305）」——`:305` 是仅 PATCH 可达的条件 setter 且无客户端调用，透出的是 courses.json
  `path` 工件而非 DB 列；DB 列 `path_results` 现网无生产写者。本注不改写 R5 行原文（历史请求记录），以本注为准。

## REQ-119 逐条回执（2026-11-18，本仓执行）

| 条 | 回执 | 本仓执行与证据 |
| --- | --- | --- |
| R1 | **落地** | `src/qed_tracker/db/models.py:94`（`QedDomain.meta`）／`:130`（`QedCourse.meta`）均为 `JSON` 可空扩展槽，comment 引 REQ-118/QED-076「未定档字段先入本列（只读不筛）；定档后升实体列并清对应键」。本批只读复核在位，零改动 |
| R2 | **落地** | `models.py:84` `domain_id String(64) primary_key`、`:116` `course_id String(64) primary_key`、`:117` `QedCourse.domain_id String(64)`；等价展示 DDL `docs/architecture/database-design.md:458`／`:494` 同宽。本批只读复核在位 |
| R3 | **落地** | 主键不可变条文两处＝`models.py:84`／`:116` comment「主键，创建后不可改值」＋`database-design.md:458`／`:494` DDL 同文。纯文档登记，零 schema 变更 |
| R4 | **落地** | `models.py:87` `level` comment「默认学习层级（如 本科；管线 domain@v9 输出）」、`:88` `scope` comment「学科知识边界描述（当前管线不输出，恒空）」，列名未改。管线版本由请求稿时点的 v4 演进至 v9，语义口径不变 |
| R5 | **取消（用户 2026-11-18 裁决，撤销「都删」定档）** | 两列长期保留，双仓同批改面清单作废，根侧 `shared_tables.py` 离线腿永久 dormant。必要性取证与「活列」陈述更正见上节改判注。本仓零代码改动、零 ALTER、零测试翻动 |
| R6 | **落地（字面对象＝文档快照改指针）** | `database-design.md` §5.8（`:516`）「qed_knowledge_point / qed_llm_calls（仅交互，不建表）」，`:522` 指根仓 `call_log.py` 建表维护，`:79` 指针行，`:526-527`／`:574` 特判「缺失按对齐根仓兜底 DDL、缺列增量 ALTER、绝不 DROP 重建」。**相邻尾账（不在 R6 字面对象内、不属 QED-080 冻结判据）**＝`db/schema.py:47-56` 兜底 Table 仍缺 `meta` 与三枚 `idx_llm_*`、`provider` 无注释，与 `:527`「本项目兜底 DDL 随步对齐」自陈漂移；根壳「新发现交对方」条在册，本轮不修，留后续缺陷台账窗口 |

- **本仓门禁（2026-11-18，cwd＝本仓、解释器 `D:/software/anaconda3/envs/QED_env/python.exe`、串行）**＝全量 `pytest tests -q` **799 passed／1 skipped**（49.31s，含 `tests/test_documentation.py` **9 passed**）、`ruff check src tests scripts` All checks passed!、`qed-tracker --version` 0.5.0、`--json catalog list` → `["math-qe"]`。**零代码改动、零 ALTER、零迁移、零库内写、零真实数据根读写、未提交 git**（工作树含其他窗口在途改动）。
- **根侧随步（本批经用户授权统一管理两仓，已同批执行）**＝根 `docs/design/cross-project-contracts.md` §4 的 REQ-119 ②「R5 未执行」改为「R5 取消、两列保留、消费语义照旧永久化」，REQ-122 R3「都删」随改判；根归档壳「遗留与移交」加 R5 取消改判注（改面清单作废、根腿永久 dormant、S2 回执已出）；根 `completed.md` REQ-119 Partial 行与 REQ-118 行追加改判注；根 `project-status.md` REQ-119 两条目与 `plans/index.md` 归档条随步。根侧零代码、零 DDL、零库内写。
- **台账处置（成功标准冻结，按本台账 QED-078 作废先例）**＝`QED-080` 行原判据正文不改写，改判理由登记于本注与[完成台账](../trackers/completed.md) QED-080 行；行随批移出 todo 普通任务轮。原行「未获双仓同批窗口前不单方面删列，本行停在择窗态」的择窗前提随 R5 取消而消失，②回执以本仓署名出具（本节），两件均了结。
- **执行身份**＝本回执由本仓会话出具（区别于 2026-10-23 根侧代出的取证式登记）；根侧文档面改动经用户本轮「授权统一管理两仓」明示放行，非 root-read-only 常规口径。

### 承载根仓库 REQ-121（`qt_books` 书级「简介／面向对象」两列，2026-10-23 根侧代登，与 REQ-119 残余并成一枚发函）

| 项 | 值 |
| --- | --- |
| 需求方 | QED-Engine 根仓库（REQ-117 W8 书架清单 v2 的 C10 裁决 → 请求稿 REQ-121） |
| 目标项目 | QED-Tracker（8901） |
| 接口面 | 本仓私有表 `qt_books` 的书级两列（或其 `meta` 键位替代）＋ 8901 `GET /books` 响应透传（本表原写 `GET /books/{id}` 单数详情在本仓**不存在**，见下「逐条回执」R2 更正）；无端口／协议／`.env`／数据布局变化，根侧不改本仓表与代码 |
| 评审方 | 用户 |
| 执行方 | QED-Tracker 会话（`src/qed_tracker/db/models.py` ＋ `ensure_schema` 自愈 ＋ 本仓 `docs/architecture/database-design.md` §5.2 与门禁） |
| 验收标准 | R1~R5 逐条回执（落地／推后／拒绝 ＋ 排期）并附本仓门禁输出；回执记入根侧请求稿「过程与证据」节，本仓 todo `QED-082` 行随执行推进 |

| ID | 对象 | 请求 | 本仓执行位 | 兼容性 |
| --- | --- | --- | --- | --- |
| R1 | `qt_books` | 加书级两列：`intro`（TEXT，学习者视角教材简介，一到三句，非版权页摘要）、`audience`（面向对象，建议与 `qt_knowledge.position` 同值域五档闭集 `beginner`／`intermediate`／`advanced`／`comprehensive`／`elective`）。若按四张共享表 meta 守则主张「试验字段先入 meta」，回执可改判为 `qt_books.meta` 的 `intro`／`audience` 键位并给出键名与值域 | `src/qed_tracker/db/models.py` 的 `qt_books` 声明 | 两档代价悬殊：走 `meta` 键位＝**零 ALTER**（2026-10-23 根侧实读 26 列已含 `meta JSON`）；走加列＝列集不一致触发自愈＝**整表 DROP+CREATE**，连 `qt_books` 全部登记事实与内容身份三列一起清 → 择窗并先备份（[ADR 0006](../adr/0006-database-model-as-schema-rebuild.md)） |
| R2 | 8901 书目响应 | `GET /books`（含 `GET /books/{id}`）响应透传两列（或 meta 键），字段名 `intro`／`audience` 与 R1 一致 | 其书目端点与 `docs/architecture/api-contracts.md` 响应字段清单 | 加法响应字段，不改请求参数；根侧 8900 经 `TrackerClient.list_books()` 原样取行，不做二次加工 |
| R3 | 存量行回填口径 | 请给回填来源与覆盖范围：按 `af_books.knowledge_id` → `qt_knowledge.intro`／`position` 套级派生（只覆盖已入库 17 本）或逐本人工登记（覆盖 26 本），回执写明是否含尚未进解析侧的 9 本 | 其 `db/knowledge_repository.py` 登记腿或一次性回填脚本（取值与执行方式归本仓自定） | 回填前后根侧显示均不报错（回落链已就位）；回填落地只改根侧读取优先级一处 |
| R4 | 本仓文档事实源 | `docs/architecture/database-design.md` §5.2「qt_books 详细设计」随步两列（或 meta 键）的语义与值域（根侧请求稿原写 `docs/design/database-schema.md`，该文件在本仓不存在，已按实有路径更正，见根侧 [BUGFIX-038](../../../docs/plans/design-bugfix-log.md)） | 同上文档 | 纯文档登记；根侧不双写本仓台账，落地后同步其 `api-contracts.md` §⑥ 与 `cross-project-contracts.md` §4 |
| R5 | 回执 | 逐条给出「落地／推后／拒绝」＋排期，落地项附本仓门禁输出 | 本仓会话 | 根侧据此决定其消费面「改读书级列、套级降兜底」批次的起停 |

- **现网取证（根侧 2026-10-23 只读探针，开发库 `qed_test`，零库内写，脚本与输出在根仓库 `tmp/`）**：`qt_books` 无 `intro`／`audience`／面向对象类列；`qt_knowledge` 带 `intro`（165~331 字）与 `position` 五档；`qt_books` 26 行＝17 本已进 `af_books`（17/17 命中教程套，落 10 套）＋ 9 本尚未进解析侧。教材卡现由套级派生，`kt-mathanalysis-3`（4 本）与 `kt-mathanalysis-4`（5 本）**两枚套吃掉 9 本共用两句简介**——习题集、题解与三卷本的卡面显示同一句精读叙述，根侧判定已从「已知妥协（缺字段）」升级为**现网误陈述**；排期仍归本仓，根侧不改判。
- **同一发函携带的 REQ-119 残余（本仓 `QED-080` 行；根侧 2026-10-23 按 `Partial` 收口）**：REQ-119 的 R1／R2／R3／R4 经只读取证**已落地**（`qed_domain` 15 列、`qed_course` 17 列均含 `meta JSON`，两枚主键库内实测 `varchar(64)` 且注释为「主键，创建后不可改值」，`level`／`scope` 注释为新语义），R6 字面对象达成（其文档 §5.8 已改为「仅交互，不建表」指针形态）。**未做两项**＝① **R5 两列删除**（`qed_domain.path_results` 与 `qed_course.related_targets`，用户 2026-10-18 复裁「都删」）须**双仓同批改面**，逐枚行号清单在根侧归档壳 [REQ-119 承载壳](../../../docs/history/plans/2026-10/2026-10-16-shared-tables-tracker-request.md)「遗留与移交」节（本仓码／文档／测试逐处 ＋ 根侧 `shared_tables.py` 两枚腿共 13 处 ＋ 其 `api-contracts.md:478`／`:490` ＋ 总纲四行），**根侧腿在对方落地前不得先行改**；② 本仓对 R1~R6 的**逐条回执**尚未出，`QED-080` 行仍 `Candidate／待开始`，与 R1~R4 已落地的事实自相矛盾——请随本函一并收敛（回执身份只能由本仓出，根侧不代写、不据此追认）。
- **同一发函携带的 REQ-128 取消告知（本仓 `QED-078` 行）**：根仓库「`qt_tasks`／`qt_selections` 保留期口径自定」出站请求已于 **2026-10-21 经用户裁决取消**（`Not Applicable`），需求失效依据两条＝① 根侧总纲 §7.9 的裁剪边界与「四类行不可裁剪」已成文，发函无新增约束；② 代码查证推翻原立论前提——`qt_selections` 不是流水表而是**数据源表**，`src/qed_tracker/db/selection_repository.py:183-190` 以全表 `payload.downloads` 派生论文去重集，按行裁剪即误删去重记忆。本仓 `QED-078` 行据此失去需求方，其状态改判（作废／保留备查）归本仓会话，根侧不代改。**本仓处置（2026-11-01）＝作废并移入[完成台账](../trackers/completed.md)**，理由与只读复核证据见该台账行；本仓未自设保留窗、未写清理代码（现网无容量压力，未来若需轮转属人工窗口 D 类，不由台账行承载）。
- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红（本节由根侧代登进**既有**文件，不新建 md，白名单不受影响）。
- 根侧不代改本仓代码、表结构与本仓台账状态；代登范围原止于本仓 todo `QED-082` 行与本节，执行与逐条回执归本仓会话。
- **2026-10-23 授权扩面（用户原文＝「可用授权你最小化改动qed-tracker并进行两方的收尾」）**＝根侧 agent 由「只代登文档面」
  扩到**在本仓做最小化改动并执行两方收尾**。据此本节的 R1／R2／R4 由根侧**代执行**、R3／R5 由根侧**代出回执**，
  本仓 todo `QED-082` 行随批迁入[完成台账](../trackers/completed.md)；**执行身份披露**＝以上落地与回执**非本仓会话独立出具**，
  本仓会话复核后可改判（表结构零改动、撤回路径逐条见下）。原「R1 是否收窄为只要 `intro`」的待定项同批由用户复裁＝
  **收窄落地、`audience` 推后**，故本函 R1 的两列口径按单键收口。
- **逐条回执（2026-10-23，代执行）**＝**R1 落地（取 meta 键位替代）**：键名 `qt_books.meta.intro`，值域＝学习者视角自由文本
  （一到三句），成文于 `docs/architecture/database-design.md` §5.2 的 `meta` 行；`audience` **推后**＝值域未定档、不占键位表，
  面向对象继续读套级 `qt_knowledge.position`。**零 ALTER、零表重建**（走加列则触 `ensure_schema` 自愈整表重建，代价对比见上表 R1 兼容性列）。
  **R2 落地且现网即成立、本仓零改码**：`GET /api/v1/books` 逐行返回 `QtBook.to_dict()` **全列**，而 `to_dict` 遍历
  `__table__.columns`（`src/qed_tracker/db/models.py:265-272`）⇒ `meta` 天然在响应内；本批补一枚守护用例锁死该透传。
  **两点事实更正**＝① 本表 R2 原写的 `GET /books/{id}`（单数详情）在本仓**不存在**（书目读面只有枚举与聚合两条）；
  ② `GET /knowledge/{id}` 的 `books[]` 聚合响应**不含 `meta`**（其 `books` 行只给 `book_id`／`title`／`holding`／`status`），
  故根侧读位＝`GET /books` 全列。**R3 口径回执＝判退套级派生批量回填**：把同一句套话复制进 17 行零信息增量，
  且会把「两枚套吃掉 9 本」的误陈述**固化入库**；逐本登记走本批新增写面 `PATCH /api/v1/books/{book_id}`（按键合并），
  内容来源＝人工逐本登记或解析侧产出后回写，属内容面工作、不归本承接行。只读探针另证＝现网 `qt_books` **26 行 `meta` 全 NULL**、
  在册 6 本的 `notes` 亦全空 ⇒ 现无可派生的书级描述源。**R4 落地**＝§5.2 `meta` 行成文键位／值域／写面／读方，
  `docs/architecture/api-contracts.md` 新增 `PATCH /api/v1/books/{book_id}` 端点索引行与六要素节；**全量 md 等值白名单未触**＝零新建文档。
  **R5**＝本条即逐条回执正文，门禁输出＝`pytest tests -q` **676 passed／1 skipped** ＋ `ruff check src tests` All checks passed
  （本批前基线 675 passed／1 skipped／0 failed，＋1＝新增守护用例）。
- **本仓侧改动清单（六枚文件，零新建文件、零 DDL、零 git 操作）**＝源码 2＝`db/knowledge_repository.py` 新增
  `update_book_meta()`（按键合并 `{**(row.meta or {}), **meta}`，不清已存键）＋ `api/main.py` 新增 `PATCH /api/v1/books/{book_id}`
  （只认 `meta`、非对象或缺省 422、未知书行 404 `BOOK_NOT_FOUND`）；测试 2＝`tests/test_book_api.py` 新增合并／透传／错误面用例
  ＋模块 docstring 覆盖行随步、`tests/test_data_layout.py` 一处**守护判据收窄**（原判据「src/ 不出现带引号 `"meta"` 字面量」
  把本批合法 JSON 键访问扫中，收窄到岛的路径构件，`"resources"` 判据原样保留，变异验证＝岛路径仍判红）；文档 2＝上列两处。
- **本仓可复核改判的撤回路径**＝① 删 `api/main.py` 该 handler ＋ `knowledge_repository.py::update_book_meta` ＋
  `test_book_api.py` 该用例即回原行为；② 把 `test_data_layout.py` 的判据按 2026-10-23 前原样贴回即恢复严格形态
  （届时 `PATCH` 端点需改写措辞以避免岛字面量误伤）。撤回后本仓门禁应回到 675 passed／1 skipped／0 failed 基线。
- **取证边界**＝8901 本轮未运行（`netstat` 无监听、HTTP 连接被拒 10061），故透传取证取**源码级＋本仓用例级**，
  **未做真机 HTTP 取证**；下次起服务后一条 `GET /api/v1/books` 即可复核响应含 `meta`。

### 承载根仓库 DEFECT-024（领域读面补 `scope`，2026-10-25 根侧代登）

| 项 | 值 |
| --- | --- |
| 需求方 | QED-Engine 根仓库（现网缺陷 DEFECT-024 的**乙案**腿；用户 2026-10-25 裁决原文＝「乙案要做；DEFECT-024 做todo在普通任务轮种」） |
| 目标项目 | QED-Tracker（8901） |
| 接口面 | 本仓 `src/qed_tracker/api/main.py` 的 `_domain_view()` 领域层载荷补 `scope` 一键 ⇒ 同时影响 `GET /courses`、`GET /courses/{domain_id}`、`GET /domains/{domain_id}`（数据库回退分支）三枚读面的响应字段清单；**零 ALTER、零迁移、零库内写、无端口／协议／`.env`／数据布局变化**（`qed_domain.scope` 列在册且写面已接受该字段）；根侧不改本仓代码与表 |
| 评审方 | 用户 |
| 执行方 | QED-Tracker 会话（`api/main.py` 的 `_domain_view` ＋ 其 `docs/architecture/api-contracts.md` 响应字段清单与范例 ＋ 本仓门禁；若本仓有以响应键集合为判据的用例需同批随步） |
| 验收标准 | R1~R3 逐条回执（落地／推后／拒绝 ＋ 排期）并附本仓门禁输出；回执记入根侧 todo `DEFECT-024` 行与其[普通任务轮壳](../../../docs/plans/2026-09-29-ordinary-tasks-round.md)「过程与证据」节，本仓 todo `QED-083` 行随执行推进 |

| ID | 对象 | 请求 | 本仓执行位 | 兼容性 |
| --- | --- | --- | --- | --- |
| R1 | `_domain_view()` 的领域层载荷 | 在返回字典补 `"scope": domain.scope` 一键（同文件 `_domain_view_flat()` 已有该键，本请求只是让「课程体系视图」与「扁平视图」两枚领域载荷同形） | `src/qed_tracker/api/main.py:784-809`，三处复用点＝`:818` 的 `GET /courses`、`:833` 与 `:842` 的 `GET /courses/{domain_id}`、`:893` 的 `GET /domains/{domain_id}` 数据库回退 | 加法响应字段，不改请求参数、不改列、不改数据；一处补齐即覆盖三枚读面，并消掉 `GET /domains/{domain_id}` 的分支不一致（`:882` 的 `json_file` 分支有 `scope`、`:893` 的数据库分支没有） |
| R2 | 本仓文档事实源 | `docs/architecture/api-contracts.md` 随步＝`GET /api/v1/courses` 的领域层字段清单（现 `:156-159`）与范例（`:161-187`）加 `scope`；并更正 `:270` 的「字段同 `GET /api/v1/courses` 单领域视图，无 `scope`」明文——补齐后该句即成事实错 | 同上文档 | 纯文档随步；根侧不双写本仓文档，落地后同步其 `api-contracts.md` §③ 与 `cross-project-contracts.md` §4 |
| R3 | 回执 | 逐条给出「落地／推后／拒绝」＋排期，落地项附本仓门禁输出 | 本仓会话 | 根侧据此决定其 8903「由 `GET /domains` 补齐缺键行」那条腿的退役窗口（该腿设计为对方一旦补齐即自动让位、根侧零改码） |

- **现网取证（根侧 2026-10-24／10-25 只读探针，开发库 `qed_test`，零库内写）**：`qed_domain` 的 `math-advanced` 行 `scope` 有 **185 字符**正文（数据完好，属**读面不全**非数据丢失）；`GET /api/v1/courses` 领域层实测键集合＝`classic_tracks／courses／description／domain_id／exploration_stage／level／path_results／stages`，**无 `scope`**；直连 8901 与经 8900 各取一次得同一份 8,916 B 响应 ⇒ 根侧未过滤，缺字段发生在对方载荷面。
- **后果与根侧现状**＝8903 文档下载管理「编辑领域知识」弹窗的「学科知识」初值取不到 ⇒ 落空串 ⇒ 保存即以空串经 8900 透传、在本仓 `db/knowledge_repository.py:300` 的 `if scope is not None: row.scope = scope` 处把用户正文清成空串。根侧**甲腿已先行落地**（补读 `GET /domains`、只填缺键行、`undefined` 不进提交体），现网故障面已消，判据正本见根侧 [BUGFIX-039](../../../docs/plans/design-bugfix-log.md)；本函是**源头补齐**，不阻塞现网，也不替本仓定其它口径。
- **立论形状＝读写不对称**：写面 `PATCH /api/v1/domains/{domain_id}` 收 `scope`（其 `api.md:240-241`）、`GET /api/v1/domains` 扁平视图回 `scope`（`main.py:853`）、`GET /domains/{domain_id}` 的 `json_file` 分支回 `scope`（`:882`），而 `_domain_view` 的三枚复用读面不回 ⇒ 同一字段「写得进、读不回」。故 R1 属**兑现既有承诺**，不新增契约面。
- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红（本节由根侧代登进**既有**文件，不新建 md，白名单不受影响）。
- 根侧不代改本仓代码与本仓台账状态：代登范围止于本仓 todo `QED-083` 行与本节，执行、排期与逐条回执归本仓会话（本轮授权原文＝「乙案要做」＝对**发函与代登文档面**的授权，**不含**在本仓改码）。

## DEFECT-024 逐条回执（2026-11-01，本仓执行）

| 条 | 回执 | 本仓执行与证据 |
| --- | --- | --- |
| R1 | **落地** | `src/qed_tracker/api/main.py:797` 的 `_domain_view()` 领域层载荷补 `"scope": domain.scope` 一键，一处补齐即覆盖三枚读面（`GET /courses`、`GET /courses/{domain_id}`、`GET /domains/{domain_id}` 数据库回退分支），并消掉 `:889` 的 `json_file` 分支与数据库分支的键集合不一致。新增两枚守护＝`tests/test_knowledge_api.py::test_domain_scope_read_back_by_all_three_domain_faces`（三枚读面同值）与 `::test_courses_domain_payload_shape_matches_flat_view`（扁平视图键集合 ⊆ 课程体系视图键集合，唯一允许差集为 `courses`）。红态取证＝`KeyError: 'scope'` 与差集点名 `['scope']`，先红后绿 |
| R2 | **落地** | `docs/architecture/api-contracts.md` 三处随步＝`GET /api/v1/courses` 领域层字段清单补 `scope`、范例 JSON 补 `"scope": "学科知识边界说明"`、`GET /api/v1/domains/{domain_id}` 的「字段同 `GET /api/v1/courses` 单领域视图，无 `scope`」明文更正为同形并挂守护名。`PATCH /api/v1/domains/{domain_id}` 的请求字段清单原已含 `scope`（写面本就收），未动 |
| R3 | **落地（本条即逐条回执正文）** | 门禁（cwd＝本仓、解释器 `D:/software/anaconda3/envs/QED_env/python.exe`、串行跑）＝全量 `pytest tests -q` **790 passed / 1 skipped**、`ruff check src tests scripts` All checks passed!、`qed-tracker --version` 0.5.0、`--json catalog list` `["math-qe"]`、`pytest tests/test_documentation.py -q` **9 passed**。**零 ALTER／零迁移／零库内写／零真实数据根读写** |

- **根侧随步交付（归根侧会话，本仓不代改根仓文件）**＝请据本回执在其 todo `DEFECT-024` 行与其[普通任务轮壳](../../../docs/plans/2026-09-29-ordinary-tasks-round.md)「过程与证据」节录入 S2（8901 `GET /courses` 领域层键集合含 `scope` 且与 `GET /domains` 同值）与 S3（补齐腿自动让位、`domainFields` 用例保持绿），并同步其 `api-contracts.md` §③ 与 `cross-project-contracts.md` §4 的字段清单。S4（三处领域表单真机读数为非空 `scope` 初值且保存一次不覆写库内正文）属写侧点击，须人工发令。
- **台账处置（用户 2026-11-01 裁）**＝本行不属长期任务；`QED-083` 行随批移入[完成台账](../trackers/completed.md)，长期任务表只留守则行与计划指针。
- **排序注记**＝同一枚 `_domain_view()` 的 `:800` `path_results` 与 `:810` `related_targets` 正是 REQ-119 R5 的摘除对象。若双仓同批窗口临近，宜与 R5 并批（同一段响应载荷、同一段 `api.md`、一次门禁）；本批只做加法、未连带摘列。（**2026-11-18 随 R5 取消改判，本并批建议作废**——两列长期保留，见「承载根仓库 REQ-119」节改判注；行号亦已漂移，现 `_domain_view` 两键在 `api/main.py:782`／`:792`。）

### 承载根仓库 REQ-124（技能正本治理承接，2026-10-18 根侧代登）

| 项 | 值 |
| --- | --- |
| 需求方 | QED-Engine 根仓库（工具层接线轮，2026-10-17 → 请求稿 REQ-124） |
| 目标项目 | QED-Tracker（8901） |
| 接口面 | 无端口／协议／`.env`／数据布局变化；只涉本仓 `.qoder/skills/`（L2 治理四件套 + L3 `qed-db-alter-redline-window`，即本仓技能**正本**）的版本控制状态、两枚 `description` 文案与四件套骨架一致性 |
| 评审方 | 用户 |
| 执行方 | QED-Tracker 会话（本仓 `.gitignore` ＋ 本仓技能文件 ＋ 本仓门禁） |
| 验收标准 | R1~R3 逐条回执（落地／推后／拒绝）并附本仓门禁输出；回执记入根侧请求稿「过程与证据」节，本仓 todo `QED-081` 行随执行推进 |

| ID | 对象 | 请求 | 本仓执行位 | 兼容性 |
| --- | --- | --- | --- | --- |
| R1 | `.qoder/skills/` 五枚技能正本 | **纳入版本控制**。当前只存在于工作区磁盘：`git check-ignore -v .qoder/skills/qed-intake/SKILL.md` → `.gitignore:22:.qoder/`，`git ls-files .qoder` 计数 **0** → 工作区丢失（换机、清理、误删）即不可恢复，而根仓库工具层接线后这两端（Qoder／opencode）都**直读同一正本**。形态三择一由本仓裁决：① 从 `.gitignore` 移除 `.qoder/` 整体纳入；② 改白名单只放行技能；③ 维持忽略并在本仓文档成文声明「技能离线维护」＋风险与重建口径 | `.gitignore`（现第 22 行 `.qoder/`）；②的可行写法须先把目录模式改为内容模式，否则 Git 无法重新纳入被排除目录的子项：`.qoder/*` ＋ `!.qoder/skills/` | 加法（不改任何代码行为）；代价＝`git status` 噪声与 `.gitignore` 行号变动；同目录 `.qoder/settings.json` 是否随之入库属本仓裁决 |
| R2 | `qed-db-alter-redline-window/SKILL.md` 与 `qed-intake/SKILL.md` 的 `description` | **瘦身到值长 ≤200 字符**（值长＝`description: ` 前缀之后；技能清单每次会话随可用技能表全量注入上下文，属纯常驻成本）。实测值长：db-alter **393**／intake **212** 超阈，closeout 199／implement 181／plan 181 合规 | 两枚 `SKILL.md` 的 frontmatter 一行 | 纯文案；收紧触发词面时建议 db-alter 保留「加列／ALTER／迁移脚本／生产库红线」四个主触发词 |
| R3 | 治理四件套（`qed-intake`／`qed-plan`／`qed-implement`／`qed-closeout`）骨架 | **保持「骨架相同、差异受控」**：与根仓库同名技能共享骨架（frontmatter 仅 `name` + `description`、步骤小节、`## 指针` 小节、判据只引概念不复述正文），差异只允许出现在①本仓标准映射表名、②本仓守护测试名、③本仓特有判据条目。属**对齐请求**：根侧「技能最小契约」尚未定档，本仓可先自查与声明，定档后按契约收敛 | 四枚 `SKILL.md`（现行数 50/30/29/37，根仓库 43/34/28/44；各仓自持正本属设计内，[ADR 0022](../../../docs/history/adr/v1.1/0022-task-chain-clarifications.md) 决定 6） | 纯文案对齐；不改任何判据语义 |

- **端无关防线**（后续每次技能改动均适用）：技能正文与 `description` 不得直接引用单一 agent 端的专有工具名
  （如 `AskUserQuestion`／`Agent tool`／`subagent_type`／browser-use MCP 名／`TodoWrite`），应使用概念名并按需给两端映射；
  本轮实读五枚技能命中 **0** 条，故 R1~R3 不含此项整改，仅作防线登记。
- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红
  （本节由根侧代登进**既有**文件，不新建 md，白名单不受影响）。
- 根侧不代改本仓技能文件与本仓 `.gitignore`；代登范围止于本仓 todo `QED-081` 行与本节，执行与门禁归本仓会话。
  （2026-10-20 更新：用户明示放行根侧直接操作本仓文件，本条随之改判，执行与本仓门禁见下节「REQ-124 逐条回执」。）
- **2026-11-01 台账收敛（用户裁＝「技能可以确认是长期任务，措辞再整理」）**：R1~R3 已随 `067d5b9` 落地并入库，
  本承接行不再占用在办面。`QED-081` 行改写为**长期守则行**（四条＝正本保持入库不退化／`description` 值长 ≤200 且保留主触发词／
  与根仓库同名四件套骨架相同且差异只落三类允许项／正文与 `description` 端无关），逐条落地证据留在上节「REQ-124 逐条回执」，
  表内不留正文——长期任务表此后只留守则与指向本节计划行的指针。

### 工具与模型共同协作守则（2026-11-27 用户改判）

QED-081 从“技能正本长度守则”调整为“多种工具与模型共同协作守则”：与 QED-Engine 同步分析工具/模型适配能力，持续演进并留存可复用开发能力、技能正本与工具。现行四条为：

1. 每次工具或模型适配变更与根仓库共同复盘，不把单端工具经验当成长期事实。
2. 技能正本保持入库，主触发词、端无关表达与能力沉淀不退化。
3. `description` 以表达完整为准，**不再设统一 ≤200 字符硬门禁**；历史 R2 的 393→188、212→190 与 2026-11-18 的 ≤200 实测保留为历史证据，不再是现行验收条件。
4. 差异与演进证据留存并运行本仓门禁；与根仓库同名技能的骨架差异仍只落本仓标准映射、守护测试名与本仓特有判据三类。

2026-11-01 与 2026-11-18 的旧守则记录不改写；现行口径以本节与 todo 的 QED-081 行为准。

## REQ-124 逐条回执（2026-10-20，本仓执行）

| 条 | 回执 | 本仓执行与证据 |
| --- | --- | --- |
| R1 | 落地（形态②白名单；已于 2026-10-20 随本仓 `067d5b9` 入库） | `.gitignore` 原第 22 行 `.qoder/` 改为 `.qoder/*` ＋ `!.qoder/skills/`（目录模式改内容模式，否则 Git 无法重新纳入被排除目录的子项）。实测：`git check-ignore -v .qoder/skills/qed-intake/SKILL.md` → exit 1（不再忽略）；`.qoder/settings.json` 与 `.qoder/tmp/*` 仍命中 `.gitignore:24:.qoder/*`；`git status --porcelain -uall .qoder` 列出五枚 `SKILL.md`；假想新增 `.qoder/skills/probe-new/SKILL.md` 同 exit 1（未来新技能文件不再被无声吞掉）。提交动作：先按用户裁决「只改文件，不代提交」留人工，后经用户 2026-10-20 当令「那么就 git 重新上传更新掉即可」由根侧会话**逐枚点名 stage** 代执行＝`067d5b9`，提交后 `git ls-files .qoder/skills` 实测由 0 转 **5**；本仓 `docs/trackers/todo.md` 未随批（含并行 QED-079 行，其计划正文尚未入树，整文件提交会在 HEAD 留断链） |
| R2 | 落地 | 两枚超阈 `description` 改写：db-alter 393→**188**（保留「加列／ALTER／迁移脚本／生产库红线」四枚主触发词）、intake 212→**190**（保留「接任务／任务开始／定级／立项」）。五枚值长实测 closeout 199／db-alter 188／implement 181／intake 190／plan 181，全部 ≤200 |
| R3 | 落地（对齐骨架 ＋ 自查声明） | 四枚小节与根仓库同名技能逐一对齐（下表）；frontmatter 只留 `name` + `description`；判据改为只引概念（原 intake 复述本仓「变更分级与边界」表正文的五条删除）；差异全部落在三类允许项内 |

**R3 骨架自查（小节逐枚对照）**：

| 技能 | 根仓库小节 | 本仓小节（对齐后） | 受控差异（允许类别） |
| --- | --- | --- | --- |
| `qed-intake` | 1 读必读文档／2 定级／3 立项／指针 | 同 | ① 变更分级判据＝本仓 `AGENTS.md`「变更分级与边界」，任务 schema 唯一正文＝todo「规则」节（本仓不设独立任务生命周期标准）；② 守护＝`tests/test_documentation.py`（本仓无根侧 `tests/contract/` 治理守护）；③ 三层承载表与 QED-070 滚动缺陷台账 |
| `qed-plan` | 步骤／指针 | 同（原 `## 边界` 改 `## 指针` 并并入指针项） | ③ 元数据与必需章节清单由本技能承载（根侧该正文在其 task-lifecycle），已在指针内声明为本仓事实 |
| `qed-implement` | 步骤／隔离铁律／调试 | 同（步骤补「记录过程」与步骤 1 的「文档控制代码」范围锁死句） | ③ 私有表 `qt_*` 加列先走 L3 `qed-db-alter-redline-window`；`tmp/` 落点以[存储与临时目录规范](../standards/storage-conventions.md)为正本（承接 ADR 0011），与 `qed_llm_calls` 留痕两则为本仓特有约束 |
| `qed-closeout` | 1 门禁全绿／2 逐条对照关闭／3 台账与文档同步／4 跨项目回执／5 git | 同（§2 由「计划关闭两态判定」改题「逐条对照关闭」，Retain／Delete 收为其子项；§3 补本仓守护的顺带自查） | ① 门禁节名＝本仓 `docs/guides/development.md`「验证门禁」；③ 归档口径按本仓 ADR 0009（`docs/history/baselines/`）与 `completed.md` 四列形态（ID／关闭日期／结果／验证证据） |

- 端无关防线复核（对齐后复扫）：本仓五枚技能正文与 `description` 命中 `AskUserQuestion`／`Agent tool`／
  `subagent_type`／`browser-use`／`TodoWrite` **0 条**；`qed-intake` 原「用 question 工具询问用户」改为
  概念表述「询问用户」。
- 本仓门禁（2026-10-20，解释器 `D:/software/anaconda3/envs/QED_env/python.exe`，cwd＝本仓）：
  `pytest tests/test_documentation.py -q` → 9 passed；`pytest tests -q` → 667 passed, 1 skipped in 44.11s
  （2026-10-20 提交后复跑＝**668 passed／1 skipped**：多出的一枚属并行窗口新入用例；根侧把请求稿归档到
  `docs/history/plans/2026-10/` 后本仓 `test_all_documentation_links_resolve` 曾转红，已把 todo `QED-081`
  行的请求稿链接改指新路径）；
  `ruff check src tests scripts` → All checks passed。本轮改动只涉 `.gitignore` 与五枚 `SKILL.md` 文案，
  零代码改动，其技能文件不在 `test_documentation.py` 扫描面（该测试只扫 `README.md`／`AGENTS.md`／`docs/**`）。
- 执行授权与判例例外：本仓技能文件与本仓 `.gitignore` 由根侧会话直接改动，属上文「根侧不代改本仓文件」
  常规口径的例外，依据＝用户本轮明示「当前允许你直接操作子项目」＋三项裁决（只改文件不代提交／R2 由根侧
  起草并落笔／R3 直接对齐骨架）；R1 形态由改判前提（取消 opencode 接线，只保留 Qoder 侧）收敛为形态②。

### 技能维护轮（2026-11-18，QED-081 守则执行）

用户裁决：修复 L3 红线技能两处退化（D1/D2），**不加技能守护测试**（四条守则继续以人工自查＋本仓门禁承载）。

| 项 | 退化 | 修复 |
| --- | --- | --- |
| D1 | `qed-db-alter-redline-window` 步骤 1 指 `docs/architecture/database-private-tables.md`「论文书本化列契约」节——该文件 2026-10-17 已并入 `database-design.md`（ADR 0012），指针死 | 改指 `docs/architecture/database-design.md` §7.2「私有表加列/改列红线顺序」，列契约见 §5.2 qt_books 节 |
| D2 | 步骤 8 引「ADR 0023」为根仓编号（本仓 ADR 只到 0012），且节名 `## 过程与证据` 是根仓形态 | 改指 todo「规则」节「成功标准冻结」，节名对齐本仓「过程记录节（带日期戳）」 |

**四条自查（修后）**：① 五枚正本仍在库（`git ls-files .qoder/skills` = 5），红线技能引用的
`database-design.md` §7.2/§5.2、`scripts/qed068_alter_book_kind.py`、`tests/test_schema_mysql_smoke.py`
（`BOOK_COLUMNS` 在册）、`tests/test_cli_architecture.py`（scripts 全集等值断言在册）逐一存在；
② `description` 值长未动＝closeout 199／db-alter 188／implement 181／intake 190／plan 181，全 ≤200，
主触发词齐；③ 四件套骨架未动（本轮只触 L3），差异仍全落 R3 三类允许项；④ 端无关复扫
（`AskUserQuestion`／`Agent tool`／`subagent_type`／`browser-use`／`TodoWrite` 等）0 命中。
门禁：全量 `pytest tests -q` **799 passed / 1 skipped**、`ruff check src tests scripts` All checks passed!
（与缓存根治轮同批取得）。根仓正本新增条款（demo 门／G1~G7／S 判据／DEFECT-NNN／prior-art）挂在根侧
task-lifecycle 标准上，本仓未采纳该标准，**不追改**。

同批另执行缓存与构建产物根治（build backend 换 hatchling、pytest 缓存关断、ruff 缓存落 `tmp/`），
政策注记见[开发指南](../guides/development.md)「环境速查与命令矩阵」节。

## 待裁决项（集中登记，批次 0 一次裁决）

来自 [DeepTutor 调研稿 §7（已归档）](../history/baselines/2026-09-21-deeptutor-survey.md)：

1. 落点 #4（same_content/same_name 重复双报）/#7（staging→manifest-last 原子入库）：
   并入 QED-069 评估，还是仅存档观察？（#3/#5 已并入 068-4）
2. 落点 #11~#18（知识路线/编排侧）：是否按标注并入 QED-067 设计章节
   （尤其 #16 工具参数边界与 #18 skill frontmatter 字段）？#14/#19 是否后置？
3. 调研稿与各计划关闭形态（Retain/Delete）：留待各任务收尾轮按 ADR 0009 判定。

## 范围与非目标

- 本稿不改任何代码、契约或既有计划的子任务定义；只做链条梳理与登记。
- 不新增本期任务 ID：三线全部由 QED-067~070 既有任务承接（新小任务并入已有轮次）。
- 8900 网关、模型生命周期、监督器（根侧 ARCH-028）不在本仓范围；本仓只声明消费接口。

## 验证与验收

- 文档轮门禁：`tests/test_documentation.py` 全绿（新计划已入白名单并被 todo 引用）。
- 链条经用户评审后：各批次以对应任务计划为实施承载体，本稿只作排期索引，不重复子任务细节。

## 回滚

纯登记文档：删除本文件不影响代码与其他计划；todo/index 的差异随之回收即可。

## 关闭与归档

本稿随 v1.0 本期收尾轮关闭（全部批次完成或移交后），按
[ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定。
