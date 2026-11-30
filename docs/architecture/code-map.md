# 代码与设计映射表

设计状态：Accepted
关联文档：[API 设计](api-contracts.md)、[数据库实现与迁移说明](database-design.md)、[探索管线设计](../design/exploration-pipeline.md)、[下载管线设计](../design/download-pipeline.md)

本表是 QED-Tracker 代码与文档关系的唯一事实源。`__init__.py`、`__main__.py`
及无业务语义的极短文件豁免；子项目代码不进入本表。新增、移动或删除模块时同步本表与关联设计文档。

主流程按模块分块（① 服务与接口 → ② 探索线 → ③ 下载与登记线 → ④ 主链路与课程 →
⑤ 配置与数据库 → ⑥ 导入与迁移 → ⑦ 运维脚本）；测试映射分**代码测试**（行为与契约）
与**守护测试**（文档/契约/正本不变量）两块。

## 受管代码映射（主流程）

### ① 服务与接口

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/api/main.py` | FastAPI 服务入口（8901）：路由、后台任务注册、五层端点组 + ⑥ 论文探索四端点；领域 dry-run 与 domain/courses 后台 handler 显式接入定义取证工厂、任务回执及持久化快照 | Current | `docs/architecture/api-contracts.md`、`docs/design/service-management.md`、`docs/architecture/database-design.md`、`docs/design/paper-discovery.md`、`docs/design/exploration-pipeline.md` | `tests/test_api.py`、`tests/test_knowledge_api.py`、`tests/test_book_api.py`、`tests/test_paper_api.py`、`tests/test_prompt_lab_api.py`、`tests/test_task_handlers.py` | 路由分组契约见 [API 设计文档](api-contracts.md)（`KnowledgeRepository` 注入，未配置 DB 时 409 降级）；书籍下载生命周期端点 start/fail/verify/cancel；`PATCH /courses` 透传 exploration_stage/explore_pending + 课程 5 态校验（422）；论文面 `paper_recommend`/`paper_adopt` 任务 handler 注册于 `all_handlers`，全部校验在 `manager.submit` 之前（失败不建任务、不盘写）。默认工厂为 None；domain 任务导出 `{receipt, reference}` 写 domains.json，courses 任务只传 `domain_info["retrieval"]`，两任务 result 均返回 retrieval 回执。 |
| `src/qed_tracker/api/tasks.py` | 后台任务管理器与持久化（queued→running→succeeded/failed，并发上限 2，dedup 查重防同任务并发；启动时恢复 orphaned 任务）；handler 返回的 retrieval 回执原样进入 `qt_tasks.result` JSON | Current | `docs/design/service-management.md`、`docs/design/download-pipeline.md`、`docs/design/exploration-pipeline.md`、`docs/architecture/api-contracts.md` | `tests/test_api.py`、`tests/test_book_api.py`、`tests/test_task_handlers.py` | 任务记录落 `qt_tasks` 表；注册类型 `book_download`/`tutorial_fetch`/`domain_explore`/`course_explore`/`domain_explore_courses`（`all_handlers` 注册点在 `api/main.py`）。启动时 `recover_stale_tasks()` 将 running/queued 标记 failed（“服务重启，任务中断”）。 |
| `src/qed_tracker/cli.py` | 唯一用户入口：命令树、机器输出、稳定退出码、serve；论文面 `papers recommend`/`selections list|show|adopt` 转 8901 HTTP 客户端；`_serve()` 显式注入 8900 定义取证工厂 | Current | `docs/design/service-management.md`、`docs/design/main-line-curriculum.md`（courses/mainline 命令组）、`docs/design/exploration-pipeline.md`（domains explore / serve）、`docs/design/paper-discovery.md`（papers 命令组） | `tests/test_cli_architecture.py`、`tests/test_main_line_cli.py`、`tests/test_cli_domains_explore.py`、`tests/test_paper_selection_cli.py` | 主链路命令经 8901 HTTP 客户端调用；`papers search/get`（单条手动直写）仍本地直调 `PaperService`，落盘必须显式 `--domain`（⑤′）；论文下载唯一路径＝`books fetch <book_id>`。 |
| `src/qed_tracker/axiom.py` | Axiom-Flow HTTP 客户端（健康检查/上传/可选解析） | Current | `docs/architecture/api-contracts.md`（外部接口：Axiom-Flow 消费面） | `tests/test_axiom.py` | 默认不解析，不自动重试。 |
| `src/qed_tracker/profiles.py` | 论文目标档案加载与校验 | Current | `docs/design/paper-discovery.md` | `tests/test_profiles_and_selections.py` | 内置 + 自定义 JSON。 |
| `src/qed_tracker/paper_profiles/`（llm-engineering.json、math-research.json） | 内置论文目标档案 | Current | `docs/design/paper-discovery.md` | `tests/test_profiles_and_selections.py` | 包数据。 |


### ② 探索线（prompt_lab）

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/llm_client.py` | 模型调用兼容层：`local` 直连 / `qed-engine` 经 8900 网关（不接触密钥） | Current | `docs/design/service-management.md`、`docs/architecture/database-design.md`（qed_llm_calls 写入路径） | `tests/test_llm_client.py`、`tests/test_prompt_template_ids.py` | 调用记录写 `qed_llm_calls`，失败静默降级。 |
| `src/qed_tracker/llm_json.py` | 模型回复 JSON 形态容错（`loads_model_json`：直解→剥 ``` 围栏→最外层 `{}`/`[]` 引号感知切片，三档全失败抛 `ValueError`） | Current | `docs/design/paper-discovery.md` | `tests/test_llm_json.py`、`tests/test_paper_advisor.py` | 只治形态不改契约：校验仍由调用方模板 validator 把关。 |
| `src/qed_tracker/prompt_lab/pipeline.py` | 探索管线：DomainPipeline（领域→课程两步，courses@v9 输出含 stage/prerequisites，交叉校验 track⊆classic_tracks；domain 取证一次，domain/courses 单步经 `{receipt, reference}` 快照跨任务复用，courses 不调用检索工厂）/ CoursePipeline（五步链：nominations@v4 成组提名 → 核验池 → 三问 → 补提名 → tutorials@v5 整理；proposal_id 前缀，evidence 携核验账） | Current | `docs/design/exploration-pipeline.md` | `tests/test_prompt_lab.py`、`tests/test_prompt_lab_course.py`、`tests/test_prompt_lab_api.py`、`tests/test_task_handlers.py`、`tests/test_definition_retrieval.py` | dry-run 模式不写任何表（engine 置 None）；核验集为空抛 `POOL_EMPTY`。默认工厂 None 时 disabled/零公网；快照缺失或损坏时 courses 降级 `snapshot_missing`/`invalid_snapshot`，不补发检索。 |
| `src/qed_tracker/prompt_lab/templates.py` | 模板注册表核心（REGISTRY + `register`/`get_template` + 版本单调拒绝）与探索族文案：domain-explore domain@v9/courses@v9（path@v5 已并入）+ course-explore nominations@v4（教程成组提名；教材册可声明 exercises_included；补提名轮经 `validate_for` 放宽到 1~6 套）/tutorials@v5（只在核验集内取舍，书目与 basis 由池回填）、教程契约校验 `_validate_tutorials_v5`/`_nominations_validator`；`PromptTemplate` 提供 `validate_for` 工厂契约位（校验器随 payload 生成） | Current | `docs/design/exploration-pipeline.md` | `tests/test_prompt_template_ids.py`、`tests/test_prompt_lab.py`（学科中立守护）、`tests/test_prompt_lab_course.py` | prompt 文案唯一事实源 = `prompt_lab` 包（`__init__.py` 导入两族模块即完成注册，不承载业务规则）；编号格式 `{task}/{step}@v{n}`，落 `qed_llm_calls.prompt_template`。 |
| `src/qed_tracker/prompt_lab/advisor_templates.py` | 顾问族文案：book-query/variants@v1、book-confirm/assess@v1、mainline-prefill/prefill@v1、paper-plan/plan@v2、paper-plan/assess@v1 与各自校验器工厂 | Current | `docs/design/download-pipeline.md`、`docs/design/main-line-curriculum.md` | `tests/test_prompt_template_ids.py`、`tests/test_book_llm_advisor.py`、`tests/test_main_line_advisor.py` | 只承载 prompt 文本与校验器，不发起模型调用。 |
| `src/qed_tracker/prompt_lab/priors.py` | 领域先验注入（DOMAIN_PRIORS：精确域名匹配，未命中不影响其它领域） | Current | `docs/design/exploration-pipeline.md` | `tests/test_prompt_lab.py`、`tests/test_prompt_lab_course.py` | 领域专属知识一律走本模块，模板保持学科中立。 |
| `src/qed_tracker/providers/explore_advisor.py` | 探索 LLM advisor 基类（ExploreAdvisorBase：严格 JSON 校验 + 一次修复重试 + 预算控制）与参考输入归一化（direct/text/doc） | Current | `docs/design/exploration-pipeline.md` | `tests/test_prompt_lab.py`、`tests/test_prompt_lab_course.py`（经管线假 advisor 驱动） | 模型调用经 `llm_client.py`；参考文本按不可信数据处理（防注入）。 |
| `src/qed_tracker/providers/definition_retrieval.py` | 8900 共享定义取证 HTTP 客户端：有界流式响应、服务端契约校验、不可信 reference 渲染、来源/耗时/缓存/截断回执；总 deadline 覆盖慢流累计读取 | Current | `docs/design/exploration-pipeline.md` | `tests/test_definition_retrieval.py`、`tests/test_prompt_lab.py` | 默认 `http://127.0.0.1:8900`、12s 总期限、128KiB 响应上限、2000 字符检索块；`trust_env=False`、TLS 开启、不跟随重定向；超时统一映射 `timeout`，传输/响应异常只降级不阻断探索。 |
| `src/qed_tracker/application/tutorial_pool.py` | 课程五步链确定性中段：`build_pool` 按书名+作者+语言逐本证真（`line_id` 编码教程号与侧别；自含习题的教材行 roles 落 `textbook+exercises`）、`assess_shape` 三问判形（入门档/全面档/习题侧）、`nudge_from` 补提名入参 | Current | `docs/design/exploration-pipeline.md` | `tests/test_tutorial_pool.py` | 只检索与证真，不写资源事实；provider 只经 `search()` 注入，默认 OpenLibrary 在前、Internet Archive 在后，出网按 `settings.proxy`。 |
| `src/qed_tracker/orchestration/config.py` | 编排声明模型与注册表：校验 YAML 步骤顺序、工具目录与输入契约 | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py` | 只声明确定性编排结构，不执行模型或工具。 |
| `src/qed_tracker/orchestration/evidence.py` | 不可信证据来源模型与预算打包：按确定性权重选择证据并控制字符预算 | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py` | 证据只作为参考输入，不提升为资源事实。 |
| `src/qed_tracker/orchestration/fetchers.py` | 只读信源取证：allowlist、显式代理、TLS 校验、摘录选择与缓存 | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py`、`tests/test_evidence_fetchers.py` | 不写业务表，不跟随未授权来源。 |
| `src/qed_tracker/orchestration/lcel.py` | LangChain 聊天模型适配器：保留 LlmClient 调用与审计边界 | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py` | 编排适配不绕过统一模型客户端。 |
| `src/qed_tracker/orchestration/pipeline.py` | 领域/课程两轮报告综合与引用校验：固定阶段、交叉事实核对、输出 PhaseResult | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py` | 与 prompt_lab 正式探索管线隔离。 |
| `src/qed_tracker/orchestration/runner.py` | 有序步骤执行器：ToolOutcome、RecordingClient、调用序列与运行产物记录 | Current | `docs/design/exploration-pipeline.md` | `tests/test_orchestration.py` | 不依赖真实 MCP 或网络，按声明顺序执行。 |
| `scripts/qed067_gateway_smoke.py` | 网关端到端检查工具：8900 探活与通道判定、两轮编排调用、`qed_llm_calls` 按 `prompt_template` 回读（id 升序即调用序）、失败轮也留痕并落运行产物 | Current | `docs/design/service-management.md`、`docs/design/exploration-pipeline.md` | 无（人工工具，不入默认门禁） | 使用 `orchestration/fixtures/067-smoke-evidence.json` 样本；不改根 `.env`、不写库、不下载。 |
| `scripts/qed072a_dual_chain.py` | 双链路同 payload 对比：`book-query`/`book-confirm`/`mainline-prefill` 三契约逐条记 ok/calls/repair/耗时/响应 sha，产 `tmp/q72a_dual_report.json` | Current | `docs/design/download-pipeline.md`、`docs/design/main-line-curriculum.md`、`docs/design/service-management.md` | 无（人工件，不入默认门禁） | 默认只跑本地 `qed-engine` 半程；API 半程需 `--allow-api` 显式授权；调用经 `llm_client.py`。 |

### ③ 下载与登记线

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/application/books.py` | 教材搜索编排与 resolve（strict 严格匹配排序 + 下载）；`catalog run` 不属于下载入口 | Current | `docs/design/download-pipeline.md` | `tests/test_services.py`、`tests/test_book_providers.py` | file_hint 选文件。 |
| `src/qed_tracker/application/papers.py` | 论文搜索/推荐编排与选择报告读写（`recommend` 按领域档案评分、`list_selections`/`get_selection` 读面；报告顶层 `duplicates` 按查重双报同口径呈现，并折 `model` JSON 入 `qt_selections`；下载统一经书行 fetch） | Current | `docs/design/paper-discovery.md` | `tests/test_paper_application.py`、`tests/test_paper_api.py` | `plan` 步骤中 `PaperAdvisorError` 走确定性 seed 兜底并记 `plan_source`；`download`（单条手动直写）保留 `domain_id` 必填校验（⑤′ 论文没有默认桶）。 |
| `src/qed_tracker/paper_recipes.py` | 论文探索配方层：`RECIPES`（`frontier`/`core` 封闭值域）→ arXiv 分类映射与缺省量（`recipe_defaults`）+ 领域档案装配（`build_profile`） | Current | `docs/design/paper-discovery.md` | `tests/test_paper_recipes.py`、`tests/test_paper_api.py` | 映射不到分类即抛 `ValueError`（端点转 422），要求显式 `categories`，不静默降级；零表结构改动（scope 折进 `qt_selections.model` JSON）。 |
| `src/qed_tracker/application/resources.py` | 资源服务：候选下载与登记编排（`stage_download` staging 落盘 + `promote_staged` 内容指纹确定性入 raw/；书侧去重读 `qt_books` owned 行，`record_from_book` 由 owned 行构造内存 DTO；`duplicate_check` 查重双报只读原语（`same_content`/`same_name`） | Current | `docs/design/download-pipeline.md` | `tests/test_download_inventory.py`、`tests/test_services.py`、`tests/test_book_fetch.py` | 统一下载/校验/哈希入口；`ResourceRecord` 纯内存 DTO，不落磁盘 JSON。 |
| `src/qed_tracker/application/book_fetch.py` | 五阶段取书编排：检索→确认（预筛→enrich→LLM）→候选级预算下载→staging 机器验收→mark_owned 登记（status=downloaded）；书级 fetch 与教程级 fetch_tutorial（refs 聚合、排除 owned、顺序逐书、部分失败不中断），全部失败转人工指引；落盘取 `domain_id`；`kind=paper` 书行走 `_fetch_paper` 分叉：不跑书名多渠道检索，按 `qt_sources(channel=arxiv)` 身份直取，内容校验＝ID 解析到的即匹配 | Current | `docs/design/download-pipeline.md`、`docs/design/paper-discovery.md` | `tests/test_book_fetch.py`、`tests/test_book_fetch_paper.py` | handler（`book_download`/`tutorial_fetch`）注册于 api/main.py；候选预算 `QED_BOOK_CANDIDATE_BUDGET`；论文分叉需注入 `paper_provider`（arXiv 来源实例归 `Application.papers` 持有），任务结果挂 `duplicates` 双报清单（两分支同构）；落盘 `raw/<domain>/_general/papers/<year>/`，领域缺失即拒（⑤′ 论文没有默认桶）。 |
| `src/qed_tracker/providers/books.py` | 教材来源适配器（internet_archive/open_library/google_books/libgen_li）与 `RETIRED_PROVIDERS` | Current | `docs/design/download-pipeline.md` | `tests/test_book_providers.py` | libgen_li 发现专用，CJK 查询策略。 |
| `src/qed_tracker/providers/arxiv.py` | arXiv 搜索适配器 | Current | `docs/design/download-pipeline.md` | `tests/test_arxiv_provider.py` | 关键词/分类/作者/ID 查询。 |
| `src/qed_tracker/providers/paper_advisor.py` | 论文模型顾问（类名 `LlmPaperAdvisor`）：检索计划与评分（不写资源事实；只组装 payload） | Current | `docs/design/paper-discovery.md` | `tests/test_paper_advisor.py` | 模型调用经 `llm_client.py` 兼容层（`API_KEY`，自身 `.env` → 根 `.env` 兜底；local 直连 / qed-engine 网关）。prompt 文案与校验器由 `prompt_lab/advisor_templates.py` 提供，本类只经 `get_template` 取用；plan 响应校验前过 `_clean_plan_value` 确定性清洗；`_structured` 解析前先经 `llm_json.loads_model_json` 形态容错。 |
| `src/qed_tracker/providers/book_advisor.py` | 书籍模型顾问（类名 `LlmBookAdvisor`）：检索词变体 `book-query/variants@v1`（≤N 条，坏 JSON 一次修复）+ 候选确认 `book-confirm/assess@v1`（两值 verdict，覆盖完整性校验），书级共享 LLM 预算 | Current | `docs/design/download-pipeline.md` | `tests/test_book_llm_advisor.py`、`tests/test_prompt_template_ids.py` | 输出可审阅评估，不写资源事实；prompt 文案与校验器由 `prompt_lab/advisor_templates.py` 提供，本类只经 `get_template` 取用。 |
| `src/qed_tracker/downloader.py` | 通用下载器：逐跳重定向复检、字节硬顶、重试、PDF 校验、SHA-256、原子落盘；`accept_pdf` 机器验收门（魔数/可解析/非加密/页数/大小硬门槛 + 文本层软信号）；`verify_content` 下载后内容校验（首页文本 vs 登记标题，软信号） | Current | `docs/design/download-pipeline.md` | `tests/test_download_inventory.py`、`tests/test_book_acceptance.py`、`tests/test_downloader.py` | `.part` 校验后原子替换。 |
| `src/qed_tracker/inventory.py` | 数据根布局访问器（`raw_course_dir`/`raw_general_dir`/`downloads_tmp_dir`）+ staging 年龄清扫（`sweep_downloads`） | Current | `docs/design/download-pipeline.md` | `tests/test_download_inventory.py`、`tests/test_data_layout.py` | 内容身份唯一事实源 = `qt_books` 三列；不写 `meta/resources/` 单资源 JSON 岛。 |
| `src/qed_tracker/application/reconcile.py` | 内容身份回填对账（`inventory reconcile`）：磁盘重算 → 三分类报告（filled/mismatch/conflict）+ `qt_sources.note` sha8 只读对账 | Current | `docs/design/download-pipeline.md`、`docs/architecture/database-design.md` | `tests/test_reconcile.py` | 不覆盖已回填列，异常只报人工裁。 |
| `src/qed_tracker/matching.py` | 冻结目录严格匹配（标题/作者/语言/版次） | Current | `docs/design/download-pipeline.md` | `tests/test_config_catalog_matching.py` | 不确定候选不自动落盘。 |
| `src/qed_tracker/catalog.py` | 冻结目录读取（包内 JSON） | Current | `docs/design/download-pipeline.md` | `tests/test_config_catalog_matching.py` | `math-qe` 永久 frozen。 |
| `src/qed_tracker/catalogs/math-qe.json` | 冻结目录数据（13 门课程 54 目标） | Current | `docs/design/download-pipeline.md` | `tests/test_config_catalog_matching.py` | 01 数学分析 13 目标含 `set_no`。课程数口径：本目录为 **catalog 线 13 门**（研究生 QE 方向），与主链路 courses 线（`docs/knowledge/` 确认导入）是两条线，勿混用。 |
| `src/qed_tracker/models.py` | 候选/目录目标/资源记录/下载方案模型 | Current | `docs/design/download-pipeline.md` | `tests/test_services.py` 等（被广泛引用） | `Candidate.links`。 |

### ④ 主链路与课程

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/courses.py` | 学科课程体系加载（`qed_domain`/`qed_course` 共享表，无 DB 显式拒绝；课程数据经 `docs/knowledge/` 确认导入，DAG 先修关系） | Current | `docs/design/main-line-curriculum.md`、`docs/architecture/database-design.md` | `tests/test_courses.py` | 主链路课程梳理；与 catalogs/ 线并行（见该行口径备注）。 |
| `src/qed_tracker/main_line/advisor.py` | 主链路 LLM 预填（参照顶尖大学 + 防总评高校准，可审阅） | Current | `docs/design/main-line-curriculum.md` | `tests/test_main_line_advisor.py`、 `tests/test_prompt_template_ids.py` | 模型不写资源事实；`mainline-prefill/prefill@v1` 文案与校验器在 `prompt_lab/advisor_templates.py`。 |


### ⑤ 配置与数据库

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/config.py` | 统一配置：真实环境变量 → 自身 `.env` → 根 `.env` → 内置默认值，缺库缺密钥时按能力降级 | Current | `docs/design/service-management.md` | `tests/test_config_catalog_matching.py` | 配置只接受 `QED_*` 与密钥变量；`QED_TRACKER_PORT`、`QED_TRACKER_URL` 为地址键。 |
| `src/qed_tracker/db/engine.py` | 数据库连接管理（队列池参数化 + session_factory + utc_now + dispose；按 `QED_DB_*`） | Current | `docs/architecture/database-design.md` | `tests/test_schema.py` | `database.py` 不属于受管模块；所有数据库操作集中于 `db/`。 |
| `src/qed_tracker/db/schema.py` | `ensure_schema` 快照自愈：Base.metadata 7 张声明表缺表补建/列不一致重建（含共享表，MySQL 挂起 FK 检查）；`qed_llm_calls` 缺失建表 + 缺列增量补齐（绝不 DROP）；幂等 | Current | `docs/architecture/database-design.md` | `tests/test_schema.py`、`tests/test_schema_mysql_smoke.py` | 建表与结构核对由 `db/models.py` + `db/schema.py` 承接。 |
| `src/qed_tracker/db/models.py` | 七表 ORM（QedDomain/QedCourse/QtKnowledge/QtBook/QtSource/QtTask/QtSelection）与状态枚举（KnowledgeStatus 两态、BookStatus 选用四态、BookKind 书目类别 book/paper） | Current | `docs/architecture/database-design.md` | `tests/test_db_models.py` | 建表实施事实源；全库列级设计正本在根仓库 database-design.md。表/列中文注释事实源 = 模型 `comment=`；`QtBook.kind`/`course_id` 承载论文书本化与落位分组，`kind` 与 `roles` 正交。 |
| `src/qed_tracker/db/knowledge_repository.py` | 五层仓库：qt_knowledge 两态（draft→confirmed）/qt_books 选用四态 + 下载生命周期（downloading/downloaded/verified/failed）+ holding 持有态 + 确定性幂等 ID + 领域/课程 CRUD | Current | `docs/architecture/database-design.md`、`docs/design/knowledge-import.md`、`docs/design/download-pipeline.md` | `tests/test_knowledge_repository.py`、`tests/test_knowledge_api.py`、`tests/test_book_fetch.py` | `adopt_tutorials` 承接课程知识采纳（建 draft + 书行 decided/parallel + refs 回填 book_id）；`mark_owned` 登记唯一写入口（同时置 status=downloaded）；`start_download`/`fail_download`/`verify_book`/`cancel_download` 生命周期迁移；`first_course_for_book` refs 反查默认桶；`add_source` 记录渠道事实；`update_course` 课程 5 态校验（拒绝「已生成」）；`set_content_identity`/`find_owned_by_sha256` 读写内容身份三列（`ix_qt_books_sha256` 普通索引，同内容多书 N:1）；`find_owned_by_titles` 查重双报标题查询面（owned + 已填身份，Python `casefold` 复核）；`adopt_paper`/`find_paper_by_arxiv`/`_paper_abbr`承接论文落位采纳——同 arXiv ID 查重并联书库、`book_id`＝领域缩写 + 域内 `-bNN`（max+1）、建 `candidate` 态 `kind=paper` 行 + `qt_sources(channel=arxiv)` 身份留痕（未下载 ok=False），落位领域/课程存在性与归属在事务内再校验一次。 |
| `src/qed_tracker/db/selection_repository.py` | qt_selections 读写层（论文选择报告；`SelectionStore`/`SelectionStoreError`） | Current | `docs/design/paper-discovery.md`、`docs/architecture/database-design.md` | `tests/test_profiles_and_selections.py`、`tests/test_paper_api.py` | `selection_store.py` 不属于受管模块；`list(domain_id=,recipe=)` 过滤读报告 `model.scope`；`downloaded_arxiv_ids` 派生已有下载留痕，供 adopt 查重。 |
| `src/qed_tracker/db/tasks_repository.py` | qt_tasks 读写层（`TaskRecord`/`TaskStore`/`ActiveTaskExists`） | Current | `docs/design/service-management.md`、`docs/architecture/database-design.md` | `tests/test_task_handlers.py` | `api/tasks.py` 仅保留调度器 TaskManager。 |

### ⑥ 导入与迁移

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `src/qed_tracker/application/knowledge_import.py` | 手动知识录入校验器：`validate_domain`（manual@v1：slug/方向 kind/stages 值域/track∈已列方向/前置引用与无环/一句话契约）与 `validate_course`（数据文件版课程契约：顶层 domain_id/course_id/course_name + set_no/position 五档/intro ≥100 字/refs 数组 + original_title 可选） | Current | `docs/design/knowledge-import.md` | `tests/test_knowledge_import.py` | 正本 = `docs/knowledge/*.json`（契约守护，见守护测试块）。 |
| `src/qed_tracker/application/domain_file.py` | 领域/课程探索 JSON 文件读写层：`raw/<domain_id>/domains.json`（领域知识，retrieval 快照随未知顶层字段保留）、`raw/<domain_id>/courses.json`（领域课程探索/手动导入暂存）、`raw/<domain_id>/<course_id>/tutorials.json`（课程知识定稿）的幂等写入、合并与读取 | Current | `docs/design/knowledge-import.md`、`docs/design/exploration-pipeline.md`、`docs/architecture/api-contracts.md`（confirm 双分支） | `tests/test_task_handlers.py`、`tests/test_knowledge_api.py` | `POST /domains/import` 落盘、`GET /domains/{id}`/`GET /courses/{domain_id}` 确认视图与探索结果暂存的共用文件层；快照由既有 domains.json 跨任务传递，不新增文件层 schema。 |

`migrations/` 不属于 schema 演进链；建表形状由 `db/models.py` 与 `db/schema.py` 承接。

### ⑦ 运维脚本

| 代码路径 | 层级/职责 | 状态 | 设计关联 | 关联测试 | 备注 |
| --- | --- | --- | --- | --- | --- |
| `scripts/qed_tracker_service.py` | 8901 服务生命周期托管（start/stop/restart/status，`--mode`；PID/日志落 `logs/`） | Current | `docs/design/service-management.md` | `tests/test_service_scripts.py` | 根仓库 8900 经此托管启停。 |

`scripts/apply_table_comments.py` 不属于建表路径；表注释由 ORM `comment=` 声明。

## 测试映射

### 代码测试（行为与契约）

| 测试路径 | 职责 | 设计关联 |
| --- | --- | --- |
| `tests/test_api.py` | API 路由、任务提交/轮询、幂等、CORS | `docs/architecture/api-contracts.md`、`docs/design/service-management.md` |
| `tests/test_orchestration.py` | 编排声明、证据预算、信源取证、阶段综合与有序执行 | `docs/design/exploration-pipeline.md` |
| `tests/test_evidence_fetchers.py` | 信源 allowlist、TLS/代理、摘录、缓存与课程索引解析 | `docs/design/exploration-pipeline.md` |
| `tests/test_computer_science_5stage.py` | 计算机领域探索状态推进与报告聚合 | `docs/design/exploration-pipeline.md`、`docs/architecture/database-design.md` |
| `tests/test_services.py` | 应用层编排 | `docs/design/download-pipeline.md` |
| `tests/test_book_providers.py` | 来源解析/CJK/libgen_li 方案 | `docs/design/download-pipeline.md` |
| `tests/test_arxiv_provider.py` | arXiv 适配器 | `docs/design/download-pipeline.md` |
| `tests/test_paper_advisor.py` | 论文模型顾问契约 | `docs/design/paper-discovery.md` |
| `tests/test_paper_api.py` | 论文探索 HTTP 端点与任务契约 | `docs/architecture/api-contracts.md`、`docs/design/paper-discovery.md` |
| `tests/test_paper_recipes.py` | 论文配方、分类映射与领域档案装配 | `docs/design/paper-discovery.md` |
| `tests/test_paper_application.py` | 论文应用层与报告重放 | `docs/design/paper-discovery.md` |
| `tests/test_paper_selection_cli.py` | 选择报告 CLI | `docs/design/paper-discovery.md` |
| `tests/test_profiles_and_selections.py` | 档案与选择存储 | `docs/design/paper-discovery.md` |
| `tests/test_download_inventory.py` | 下载器重试/原子落盘/staging 清扫 | `docs/design/download-pipeline.md` |
| `tests/test_downloader.py` | 通用下载器重试、重定向、字节上限与内容校验 | `docs/design/download-pipeline.md` |
| `tests/test_reconcile.py` | 内容身份回填对账（三分类 + sha8 只读对账 + 无归属只统计） | `docs/design/download-pipeline.md`、`docs/architecture/database-design.md` |
| `tests/test_book_fetch.py` | 五阶段取书编排（检索词规则集/渠道顺序/verdict 门控/候选预算/验收门/登记幂等/教程级批处理；假 provider + MockTransport） | `docs/design/download-pipeline.md` |
| `tests/test_book_fetch_paper.py` | 论文取书分叉与渠道身份直取 | `docs/design/download-pipeline.md`、`docs/design/paper-discovery.md` |
| `tests/test_book_acceptance.py` | 机器验收门 accept_pdf（魔数/解析/加密/页数/大小矩阵 + 文本层软信号） | `docs/design/download-pipeline.md` |
| `tests/test_book_llm_advisor.py` | 书籍 LLM 顾问契约（检索词变体/两值确认/覆盖完整性/坏 JSON 修复/预算共享） | `docs/design/download-pipeline.md` |
| `tests/test_book_api.py` | 书库化书籍 API（创建矩阵/原地登记/人工导入/书级 fetch e2e/教程级 fetch e2e/并发 409） | `docs/architecture/api-contracts.md`、`docs/design/download-pipeline.md` |
| `tests/test_config_catalog_matching.py` | 配置/目录/匹配边界 | `docs/design/download-pipeline.md`、`docs/design/service-management.md` |
| `tests/test_cli_architecture.py` | CLI 命令树与退出码 | `docs/design/service-management.md` |
| `tests/test_axiom.py` | Axiom 客户端 | `docs/architecture/api-contracts.md`（外部接口：Axiom-Flow 消费面） |
| `tests/test_db_models.py` | ORM 模型与状态枚举 | `docs/architecture/database-design.md` |
| `tests/test_knowledge_repository.py` | 五层仓库状态机/隐藏/幂等 | `docs/architecture/database-design.md` |
| `tests/test_knowledge_api.py` | 五层 API 契约（knowledge 采纳/确认/教程级 fetch + courses/domains） | `docs/architecture/database-design.md`、`docs/architecture/api-contracts.md` |
| `tests/test_exploration_stage.py` | 探索状态机（领域 6 态 / 课程 5 态）与 apply-results/re-explore 端点、课程 5 态校验 | `docs/architecture/database-design.md`、`docs/architecture/api-contracts.md` |
| `tests/test_schema.py` | ensure_schema 快照自愈（缺表补建/列不一致重建/幂等/未声明表不碰/qed_llm_calls 增量自愈） | `docs/architecture/database-design.md` |
| `tests/test_schema_mysql_smoke.py` | MySQL ensure_schema 契约（默认跳过；仅允许 qed_test 库） | `docs/architecture/database-design.md` |
| `tests/test_data_layout.py` | 数据布局与路径解析 + 全局反岛守护（禁写 `meta/resources/`、`meta/transfers/`） | `docs/design/service-management.md`、`docs/design/download-pipeline.md` |
| `tests/test_courses.py` | 课程体系加载（14 门/阶段/前置/别名） | `docs/design/main-line-curriculum.md` |
| `tests/test_main_line_advisor.py` | 主链路 LLM 预填契约（MockTransport） | `docs/design/main-line-curriculum.md` |
| `tests/test_main_line_cli.py` | mainline/books CLI 命令面（download 经 8901、books fetch 双入口、verify 只读、channels 聚合） | `docs/design/main-line-curriculum.md`、`docs/design/download-pipeline.md` |
| `tests/test_encoding_regression.py` | 来源响应强制 UTF-8 解码回归 | `docs/design/main-line-curriculum.md` |
| `tests/test_llm_client.py` | llm_client 双模式（direct/gateway）+ 调用记录 | `docs/design/service-management.md` |
| `tests/test_prompt_lab.py` | 领域探索管线契约（domain@v9/courses@v9）与 priors 注入；domain-only/courses-only 快照复用、默认 disabled、缺失/损坏快照零检索降级 | `docs/design/exploration-pipeline.md` |
| `tests/test_llm_json.py` | 模型回复 JSON 形态容错与解析边界 | `docs/design/paper-discovery.md` |
| `tests/test_prompt_lab_course.py` | 课程探索管线契约（nominations@v4 两轮窗口、authorless 习题侧与自含习题声明 + tutorials@v5 配对与形状硬门） | `docs/design/exploration-pipeline.md` |
| `tests/test_tutorial_pool.py` | 核验池与形状三问契约（书名+作者+语言证真、line_id 编码、自含习题角色、缺口语义） | `docs/design/exploration-pipeline.md` |
| `tests/test_prompt_lab_api.py` | 探索 dry-run API 契约（同步、Tracker 内唯一表痕迹 qed_llm_calls）；领域检索工厂注入、回执与名称确认分支透传 | `docs/design/exploration-pipeline.md`、`docs/architecture/api-contracts.md` |
| `tests/test_definition_retrieval.py` | 共享定义取证客户端契约（请求边界、服务端响应校验、不可信渲染、回执、失败映射、128KiB/2000 字符预算、慢流总 deadline） | `docs/design/exploration-pipeline.md` |
| `tests/test_task_handlers.py` | domain_explore/course_explore/domain_explore_courses 后台 handler 与 re-explore 端点契约；domains.json 快照跨任务持久化、任务 retrieval 回执与 courses 零检索 | `docs/design/exploration-pipeline.md` |
| `tests/test_cli_domains_explore.py` | CLI domains explore（dry-run 包装、名称确认、错误/不可达退出码） | `docs/design/exploration-pipeline.md` |
| `tests/test_knowledge_import.py` | 手动导入校验器（validate_domain/validate_course）+ `POST /domains/import` 契约 + 知识正本合规 | `docs/design/knowledge-import.md` |
| `tests/test_cli_knowledge_import.py` | CLI 链路（domains import / knowledge import） | `docs/design/knowledge-import.md` |
| `tests/test_service_scripts.py` | 服务生命周期脚本契约（PID/日志隔离） | `docs/design/service-management.md` |

### 守护测试（文档 / 契约 / 正本不变量）

| 测试路径 | 守护对象 | 备注 |
| --- | --- | --- |
| `tests/test_documentation.py` | 文档治理：入口集合、元数据、链接解析、代码引用存在性、CLI 命令、tracker 边界与索引导航 | `docs/standards/doc-governance.md`、`docs/standards/testing.md` |
| `tests/test_prompt_lab.py` | 模板文本学科中立——领域只由输入决定，专属知识一律走 priors.py | 兼领域管线行为测试（见代码测试块） |
| `tests/test_prompt_lab_course.py` | course-explore 模板学科中立守护 | 兼课程管线行为测试 |
| `tests/test_prompt_template_ids.py` | 模板编号落库契约：全部 LLM 调用点向 qed_llm_calls 传 `{task}/{step}@v{n}`；孤儿 prompt 守护要求源码/YAML 中的模板 id 已注册或在豁免清单并写明去向；在册 id 清单固定 | 共享表审计列契约 |
| `tests/test_knowledge_import.py` | 知识正本契约：`docs/knowledge/math-advanced.json` 及课程 JSON 均通过对应校验器（validate_domain / validate_course） | 兼 import 端点行为测试 |

变更规则：模块职责或 DesignRef 变化时同步本表、设计文档与关联测试；`__init__.py` 等豁免文件
不得承载业务规则。
