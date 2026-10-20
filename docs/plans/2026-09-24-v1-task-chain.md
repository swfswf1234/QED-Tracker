# v1.0 后续任务链条梳理（初稿，对照根仓库 ARCH-024）

状态：评审通过（2026-09-24 用户确认三主线与批次口径；待裁项仅剩调研稿 #4/#7、#11~#18 归属）
任务类型：Plan（任务链条梳理与登记，不改代码、不改各任务契约）
最后更新：2026-10-20
需求方：用户（参照 QED-Engine 根仓库 ARCH-024「QED-Tracker（V1.0）持续优化轮」）
目标项目：QED-Tracker
评审方：用户
关联设计：[论文发现设计](../design/paper-discovery.md)、[下载管线设计](../design/download-pipeline.md)、
[探索管线设计](../design/exploration-pipeline.md)、[服务管理设计](../design/service-management.md)
关联 Tracker：QED-067 / QED-068 / QED-069 / QED-070（根侧对应 ARCH-024 滚动壳）／QED-080（承接根仓库 REQ-119）
关联计划：[QED-067 计划](2026-09-14-local-llm-langchain.md)、[QED-068 计划](../history/baselines/2026-09-14-paper-pipeline-alignment.md)、
[QED-069 计划](2026-09-14-download-channel-evaluation.md)、[QED-070 台账](2026-09-14-bugfix-ledger.md)、
[DeepTutor 调研稿](2026-09-21-deeptutor-survey.md)
归档判定：待关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定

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
| ① 本地模型接入与编排 | QED-067 | 067-1~5 全交付：网关端到端留痕、LCEL 适配层、声明式配置加载器、领域探索 mock 全链、真实 MCP 只读工具 + 人工冒烟 + 与 domain@v4 的 A/B 对照报告经用户评审 | 067-1 若确认网关不支持 `task/step` 透传，须**立即**向根仓库提 REQ（A 批次内），给根侧留排期窗口；REQ 未回填则 067-5 真实链留痕降级为 `prompt_template` 口径，降级需用户裁决 |
| ② 论文探索与下载 | QED-068 | 068-1~5 全交付并收口（检索参数、plan@v2+fallback、schema v2 溯源、8901 任务化、downloader 安全件/重复双报/文档收口）；行为变化 B-1~B-5 全部落设计文档 | 唯一完全自含的主线，先行收口；068-5 落地后须通知根侧更新 8900 透传/8903 消费面（跨项目接口 ②） |
| ③ 下载链路评估与质量闭环 | QED-069 + QED-070 | 069：细化轮通过评审（含 #4/#7 裁决）→ 找得率/成功率统计口径落地 → 基线采集完成并回填来源评估矩阵 → **REQ-020② 回执根仓库**；070：v1.0 末期条目全部闭环或经用户裁决移交下期 | 基线采集依赖 068-4 收口后的真实下载行为（顺序不可颠倒）；采集有数据窗口期，是 v1.0 时间线上的天然尾项 |
| 收口轮 E | 全部 | 本期四任务（067~070）按台账关闭；调研稿遗留裁决全部落档；v1.0 末期按根侧 REQ-050/ADR 0010 做文档体系梳理，计划按 ADR 0009 做 Retain/Delete 归档 | 前置 = ①②③ 口径齐 |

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
| R5 | `qed_domain.path_results`、`qed_course.related_targets` | **两列删除**（用户裁决，根侧 2026-10-18 定案），须连同 8901 响应字段与本仓 `docs/architecture/api.md` 的课程／领域响应清单一批摘除 | `src/qed_tracker/db/models.py`、`src/qed_tracker/db/knowledge_repository.py`、`src/qed_tracker/api/main.py`、`src/qed_tracker/courses.py`、`docs/architecture/api.md` | 破坏性契约变更；`related_targets` 全仓无生产者写非空值（唯一写点＝建课 `[]`）、`path_results` 有写入与透出，删除前须确认无消费依赖 |
| R6 | 本仓 `docs/architecture/database-design.md` 表 `qed_llm_calls` 快照节 | 该节自称「下列 DDL 即真实建表语句」，现缺 `meta` 列与三条二级索引、`provider` 注释仍旧口径 → ① 随步更新，或 ② **改为指针**指回建表方根仓库 `backend/qed_engine/services/llm/call_log.py`（事实源唯一），本仓只登记消费语义与「绝不 DROP 重建」约束 | `docs/architecture/database-design.md` | 纯文档；根侧启动期 `ensure_columns`／`ensure_comments`／`ensure_indexes` 已把真实表补齐，快照不改即漂移 |

- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红。
- `meta` 使用守则（随请求一并登记）：不进 `WHERE`、不建函数索引；不放密钥与个人信息；不放跨项目契约字段——
  需要过滤或参与唯一键即为该字段**定档**之时。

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
| R3 | 治理四件套（`qed-intake`／`qed-plan`／`qed-implement`／`qed-closeout`）骨架 | **保持「骨架相同、差异受控」**：与根仓库同名技能共享骨架（frontmatter 仅 `name` + `description`、步骤小节、`## 指针` 小节、判据只引概念不复述正文），差异只允许出现在①本仓标准映射表名、②本仓守护测试名、③本仓特有判据条目。属**对齐请求**：根侧「技能最小契约」尚未定档，本仓可先自查与声明，定档后按契约收敛 | 四枚 `SKILL.md`（现行数 50/30/29/37，根仓库 43/34/28/44；各仓自持正本属设计内，[ADR 0022](../../../docs/adr/0022-task-chain-clarifications.md) 决定 6） | 纯文案对齐；不改任何判据语义 |

- **端无关防线**（后续每次技能改动均适用）：技能正文与 `description` 不得直接引用单一 agent 端的专有工具名
  （如 `AskUserQuestion`／`Agent tool`／`subagent_type`／browser-use MCP 名／`TodoWrite`），应使用概念名并按需给两端映射；
  本轮实读五枚技能命中 **0** 条，故 R1~R3 不含此项整改，仅作防线登记。
- 本仓若为承接**新建** `docs/plans/` 专稿，第一步必须同步 `tests/test_documentation.py` 的文档清单白名单，否则文档门禁即红
  （本节由根侧代登进**既有**文件，不新建 md，白名单不受影响）。
- 根侧不代改本仓技能文件与本仓 `.gitignore`；代登范围止于本仓 todo `QED-081` 行与本节，执行与门禁归本仓会话。
  （2026-10-20 更新：用户明示放行根侧直接操作本仓文件，本条随之改判，执行与本仓门禁见下节「REQ-124 逐条回执」。）

## REQ-124 逐条回执（2026-10-20，本仓执行）

| 条 | 回执 | 本仓执行与证据 |
| --- | --- | --- |
| R1 | 落地（形态②白名单；已于 2026-10-20 随本仓 `067d5b9` 入库） | `.gitignore` 原第 22 行 `.qoder/` 改为 `.qoder/*` ＋ `!.qoder/skills/`（目录模式改内容模式，否则 Git 无法重新纳入被排除目录的子项）。实测：`git check-ignore -v .qoder/skills/qed-intake/SKILL.md` → exit 1（不再忽略）；`.qoder/settings.json` 与 `.qoder/tmp/*` 仍命中 `.gitignore:24:.qoder/*`；`git status --porcelain -uall .qoder` 列出五枚 `SKILL.md`；假想新增 `.qoder/skills/probe-new/SKILL.md` 同 exit 1（未来新技能文件不再被无声吞掉）。提交动作：先按用户裁决「只改文件，不代提交」留人工，后经用户 2026-10-20 当令「那么就 git 重新上传更新掉即可」由根侧会话**逐枚点名 stage** 代执行＝`067d5b9`，提交后 `git ls-files .qoder/skills` 实测由 0 转 **5**；本仓 `docs/trackers/todo.md` 未随批（含并行 QED-079 行，其计划正文尚未入树，整文件提交会在 HEAD 留断链） |
| R2 | 落地 | 两枚超阈 `description` 改写：db-alter 393→**188**（保留「加列／ALTER／迁移脚本／生产库红线」四枚主触发词）、intake 212→**190**（保留「接任务／任务开始／定级／立项」）。五枚值长实测 closeout 199／db-alter 188／implement 181／intake 190／plan 181，全部 ≤200 |
| R3 | 落地（对齐骨架 ＋ 自查声明） | 四枚小节与根仓库同名技能逐一对齐（下表）；frontmatter 只留 `name` + `description`；判据改为只引概念（原 intake 复述本仓「变更分级与边界」表正文的五条删除）；差异全部落在三类允许项内 |

**R3 骨架自查（小节逐枚对照）**：

| 技能 | 根仓库小节 | 本仓小节（对齐后） | 受控差异（允许类别） |
| --- | --- | --- | --- |
| `qed-intake` | 1 读必读文档／2 定级／3 立项／指针 | 同 | ① 判据正文＝本仓 `AGENTS.md`「变更分级与边界」＋ todo「规则」节（本仓暂无独立任务生命周期标准）；② 守护＝`tests/test_documentation.py`（本仓无根侧 `tests/contract/` 治理守护）；③ 三层承载表与 QED-070 滚动缺陷台账 |
| `qed-plan` | 步骤／指针 | 同（原 `## 边界` 改 `## 指针` 并并入指针项） | ③ 元数据与必需章节清单由本技能承载（根侧该正文在其 task-lifecycle），已在指针内声明为本仓事实 |
| `qed-implement` | 步骤／隔离铁律／调试 | 同（步骤补「记录过程」与步骤 1 的「文档控制代码」范围锁死句） | ③ 私有表 `qt_*` 加列先走 L3 `qed-db-alter-redline-window`；`tmp/` 落点（ADR 0011）与 `qed_llm_calls` 留痕两则为本仓特有约束 |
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

## 待裁决项（集中登记，批次 0 一次裁决）

来自 [DeepTutor 调研稿 §7](2026-09-21-deeptutor-survey.md)：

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
