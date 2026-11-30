<!-- HIST-SUMMARY
任务ID：QED-084
主题：2026-10-31-qed084-stage3-tutorials-contract
结论：Historical
关闭日期：2026-11-01
承接文档：探索管线设计、下载管线设计
-->

# 段3 课程教材采选契约改造（QED-084）

状态：Historical（2026-11-01 QED-084 收口；W-1/W-2/W-4~W-8 已交付并过全量门禁，W-3/W-9 与 Q84-h/i/j/l/o 转 QED-084-A 随行；关闭结果见[完成台账](../../trackers/completed.md)）
任务类型：Plan
最后更新：2026-11-01
关联 ADR：[ADR 0011 产物落位](../../adr/0011-artifact-placement-hygiene.md)
关联设计：[探索管线设计](../../design/exploration-pipeline.md)、[下载管线设计](../../design/download-pipeline.md)
关联 Tracker：[待办列表 QED-084-A 行](../../trackers/todo.md)（本壳已出 todo，关闭结果入完成台账）
归档判定：Retain（信源实测表与契约判据有独立查阅价值）

## 目标与成功标准

**目标陈述**：把段3（`course-explore/tutorials`）从「一次模型调用直接吐书单」改造为
「发现检索 → 充分性判定 → 降级补检 → 存在性核验与官方介绍采集 → 在核验过的清单内整理成套」的五步链，
使教程套装（教材 + 习题集 + 题解）满足「必有基础入门篇、必有全面型深度篇、合起来覆盖课程知识点」，
且每条书目都能按依据字段回查信源、由确定性代码证真。

成功标准判据条目见 [待办列表](../../trackers/todo.md) QED-084-A 行与[完成台账](../../trackers/completed.md) QED-084 条（本壳不复制判据，避免双事实源）。

## 已确认口径（用户裁决）

| # | 口径 | 裁决日 |
| --- | --- | --- |
| O-1 | 教程部件只三类：**教材 + 习题集 + 题解/习题讲解**。讲义（notes）与讲解/公开课（lecture）**不主动查**，本轮不新增角色、不设槽位 | 2026-10-30 |
| O-2 | 「美版百科全书类的课程书籍」**不是新的部件类型，它仍是教材**——指「像百科全书一样全面」的教材；全面性落在套的档位语义上，不新增 `reference` 角色 | 2026-10-30 |
| O-3 | 执行顺序：**先落文档 → 再做甲（恢复机器通路）→ 二者完成后总结** | 2026-10-31 |
| O-4 | 书籍字段分层：**书名与作者是硬身份**，译本再加译者；出版社、版次、年份等「可接受其他的」，降为软信号；`intro`/summary 一类描述文本非关键，**理想上应由查询到的数据汇总而来**，不必由模型自创 | 2026-10-30（承 QED-079 口径 6） |
| O-5 | 先验 1：**美版翻译过来的经典教材与习题集最详细、最适合学习、讲得最透彻**；理工科领域**经典优于最新**；因此资料检索方向优先从这个方向找 | 2026-10-30 |
| O-6 | 形状意图：设 2~4 套是为保障**各套合起来覆盖课程全部知识点**且**必有基础篇带学习者入门**——即一本通俗入门的美版教材 + 一本全面专业梳理的美版教材（O-2 的全面型），习题集配套 | 2026-10-30 |
| O-7 | 先验 2 的信源分层（维基/常青藤 → 谷歌学术/知乎/知识星球/小书虫 → 百度百科等）**须以本仓实测为准**，渠道由本轮探针确认（见「信源实测」节） | 2026-10-30 |
| O-8 | 第④ 步核验面覆盖不足时**采甲**：先恢复机器通路（维基 + OpenLibrary 回来），**不采乙**（`basis` 降级为尽力核验）**、不采丙**（把候选收到 Springer/AMS 白名单） | 2026-10-31 |
| O-9 | 2026-11-01 五步链口径：提名层 2~4 套（上限 6）宜为「基础入门 + 全面深度」组合，不够再补；`tier` 三档**只在提名层**、`position` 五档保留；题解与习题**共用 `exercise_ref`** 一个槽；`basis` 只 5 个字段；采纳口 `intro` 下限 120→100；G3 本轮只证「有这本书」，能否下载归后续链路 | 2026-11-01 |

## 范围与非目标

**范围**：段3 契约（部件、套形状、美版优先判据、依据字段）、`nominations@v4` 提名步、
存在性核验池、充分性判定件、`tutorials@v5` 整理步、下游开放获取件下载登记对接；
`book` 相发现检索件（W-3）随 Q84-h/P-2 保留为后续项。

**非目标**：
- 不做讲义与公开课的采集与建模（O-1）。
- 不改段1/段2 契约；段2 若需为「知识点覆盖」供料，另立待裁项（Q84-l）不在本轮默认范围。
- 不引入影子图书馆与聚合下载站渠道（`annas_archive`/`zlib` 维持退役；「小书虫」类实测为影子站聚合入口，只作人工参考）。
- 不改真实数据根 `raw/`，不在段3 内直接落盘 PDF——下载一律走通用服务（强制约束）。

## 前置条件

| ID | 条件 | 阻塞证据／恢复条件／责任位置 |
| --- | --- | --- |
| P-1 | **甲：机器通路恢复**（维基面与书目 API 面回来）——**2026-10-31 复测后归因改判**：阻塞方不是用户网络，而是本仓取证客户端写死 `trust_env=False` | 阻塞证据＝`tmp/q95-channel-probe/p1-path-diagnostic/`：注册表代理 `127.0.0.1:7890` 现为**启用且活**（`ProxyEnable=1`），经它出网 `en.wikipedia` REST 摘要 588 字符、`openlibrary` `docs=1`、`archive.org` `docs=2`、`scholar`/`google` 均 200；而**直连（生产取证走的那条）五域全部连接超时**，仅 `pypi.org` 直连 200。与 2026-10-27 取证（当时该代理已死、出境全 `10054`）相反，故 `fetchers.py` 模块头的「必须 `trust_env=False`」硬约束**前提已变**；`zh.wikipedia` 在 P-1 首测经代理返 403，第四轮矩阵同址复测 200/2614 字符（判为瞬时限流，不作封锁结论）；环境无 `QED_PROXY`；恢复条件＝取证客户端能按代理出网且上列五域回归 200 可用，同时**回环地址（8900/8901）必须继续绕开代理**（`llm_client` 既有教训：系统代理劫持 loopback 返假 502）；责任位置＝路由改法属本仓 `orchestration/fetchers.build_client`（随 Q84-m 裁决），`QED_PROXY` 是否写入根 `.env` 属用户侧（现未设置）；**2026-10-31 达成**（W-2 落码 + 生产客户端验收，见「过程与证据」节末条与 `tmp/q95-channel-probe/production-route/`）：显式代理路由下原阻塞四面回归、① 步四 spec 全绿；「直连全灭」按面收窄为维基／书目 API／学术面 |
| P-2 | `ALLOWED_HOSTS` 扩集须用户批准 | 该 frozenset 是只读取证的安全边界（R-16 限定权威方），新增域名属边界变更，逐条列明后才改 |
| P-3 | QED-079-A 取书扫荡轮占用渠道面 | 同批改 `providers/` 会与执行轮互相踩位；W-4 开工前先确认该轮状态 |

## 契约草案（2026-11-01 已评审，正文随 W-8 迁入 `docs/design/exploration-pipeline.md`）

### 一、五步链与每步主体

| 步 | 内容 | 主体 | 硬约束 |
| --- | --- | --- | --- |
| ① 提名 | 按课程与教材偏好成组提名「这门课用什么书」：每条 = 教材 1~3 册 + 可选习题侧 | 模型（`nominations@v4`） | 首轮 2~6 套、补提名轮 1~6 套；`tier` 三档只在本层；`language` 填原著语种；`original_title` 必填；习题侧作者可空；教材册可声明 `exercises_included`（书即教材+习题集合体） |
| ② 核验 | 书名 + 作者 + 语言逐本证真，命中即取 provider 元数据（出版社/版次/年份/介绍/页 URL） | 代码（`build_pool`，provider 只读取） | 命中成 `VerifiedLine`、命不中入 `missing` 如实归因；假书在此步暴露；provider 只经 `search()` 注入 |
| ③ 三问 | 入门档有吗／全面档有吗／习题侧有吗（覆盖判定不在此件） | 代码（`assess_shape`） | 形状可枚举，判定不交给模型；缺一门即 `sufficient=False`，题解缺位只入 `soft_gaps` |
| ④ 补提名 | 缺口回灌提名步再取一轮 | 模型（`nominations@v4` 补提名轮） | 至多 2 轮；缺口与已提名书名/姓氏回灌为 `nudge`；跨轮 `tutorial_no` 全局重编号 |
| ⑤ 整理 | 在②核验过的清单内组套、写中文说明 | 模型（`tutorials@v5`） | 模型只写 `line_id`，书目与 `basis` 由代码回填；教材与习题须同属一个教程；入门/全面硬门由代码判 |
| ⑥ 下游 | 开放获取件按接口下载落 `QED_DATA_ROOT` 子桶并登记 | 通用下载器 + 元数据表 | 严格匹配、不确定候选不自动落盘（强制约束） |

### 二、部件与套的形状

- 部件三类（O-1）：`textbook`（教材）、`exercises`（习题集）、`solutions`（题解/习题讲解）。槽位维持 `textbook_ref` / `exercise_ref`，**题解与习题共用 `exercise_ref`**（`exercises`/`solutions` 由行 roles 区分，2026-11-01 裁定）。
- 套形状（O-6）：必有 1 套**基础入门**（通俗语言带进门）+ 必有 1 套**深度全面**（百科式把知识点梳理清楚）+ 0~2 套**经典补充**；`position` 五档保留（`tier` 三档只在提名层），「必有入门 + 必有全面」由 `tutorials@v5` 代码硬门判（2026-11-01 裁定）。
- 美版优先（O-5）：机器判据＝`language` 填**原著语种**（英文原著 en，即使推荐中译本），本轮只证「有这本书」；译本与可下载性归后续链路（2026-11-01 G3 裁决）。

### 三、信源序（以实测为准，非以先验层级为准）

| 级 | 用途 | 渠道 | 直连路由（生产取证所用，2026-10-30） | 代理路由（2026-10-31 复测） |
| --- | --- | --- | --- | --- |
| T1 | 发现 | MIT Course Catalog 科目页 | 200 可用，去标签 108867 字符，含课号/简介/授课人，但**单次 72.5s** | **200，10.9s，318KB** → 发现面首选 |
| T2 | 发现 | 美校系页课程目录 | Stanford 路径 404、Princeton 路径 404 | Stanford 数学系首页 **200/87893**；Princeton／Berkeley 真实入口待定位（404 页导航已暴露 `/graduate/course-catalogue`、`web.math.princeton.edu/schedules/grad-schedule.pdf`） |
| T3 | 发现 | MIT OCW 课程页 Textbooks 区 | 页面 200 但去标签仅 1883~5361 字符且搜不到 textbook 字样；第三轮同 URL 直连 `WinError 10060` | 首页 200/895KB；**课程页数据仍不在服务端 HTML**（JS 壳），换路由不解——需走 OCW API 或转人工参考 |
| T4 | 核验 + 官方介绍 | Springer Link 书目/搜索页 | 200，386KB 服务端渲染，4.9s，内容类型分面可辨（`Book`／`Textbook (678)`） | 200/372KB/9.9s 持续可用；精确过滤参数与书目页 URL 形态待补一次定点探针 |
| T5 | 核验 + 官方介绍 | AMS 征订目录 | 200，页面内嵌 JSON 逐本给 `Title`/`CategoryTitle`/`HasDOI`/**`OpenAccessType`**（开放可得性由出版社自证），但**单次 88.3s** | **200，5.1s**（代理路由下提速约 17 倍） |
| T6 | 核验 + 开放获取 | 作者个人主页 | Axler／Tao／Teschl 200；Knuth 超时 | Axler／Tao／Teschl 200；**Knuth 经代理仍 `[SSL: UNEXPECTED_EOF_WHILE_READING]`**＝站点拒绝，非通路问题 |
| T7 | 开放获取 + 发现 | GitHub 登记面（承 QED-079 口径 7） | 200，API 2.4s 返回 `total_count`/`description`/`stargazers_count` | 200/1.6s，同字段 |
| T8 | 发现 + 核验 + 介绍 | 维基（en/zh）、OpenLibrary、Internet Archive | **全部 `ConnectTimeout`** | **全部 200 可用**：en 维基 REST 给 `extract` 588 字符；zh 维基 REST 200/2614 字符；OpenLibrary `docs` 带 `author_name`/`first_publish_year`/`publisher`；IA `advancedsearch` 200 |
| T8b | 发现（人工为主） | 谷歌学术 | 超时 | **200，178759 字符，无挑战标记** |
| T9 | 站点级反爬 | Cambridge、SIAM、Princeton Press、Harvard 数学系页、知乎、百度百科 | Cloudflare「Just a moment」403（挑战页 5.6KB）／百度安全验证 | **经代理仍 403**＝确认站点级，换路由无用，只能走元数据替代或转人工 |
| T10 | 书目 API 配额 | Google Books volumes | 探针被安全层拦下，未取数 | **经代理 429**（`error` 体）＝匿名共享配额不可依赖，**实测支持 QED-079 摘除 `google_books` 的裁决** |
| T11 | 只作人工参考 | 知识星球（登录墙）、豆瓣、CSDN（挑战标记）、小书虫（影子站聚合） | 403／404／需登录 | 豆瓣经代理 200/39118（本次命中的是错号 subject，入口形态待定位）；小书虫属影子图书馆聚合，**永不进机器链路** |

**结论（代理路由复测后改写）**：

1. 甲的地基**已在网络侧具备**——代理路由下维基、OpenLibrary、Internet Archive、谷歌学术全部回归 200。
   第④ 步的通用钥匙（OpenLibrary 按「书名 + 作者」取 `publisher`／`first_publish_year`／ISBN）复活。
2. 旧结论「美版四大出版社没有可达的核验入口」**作废**：McGraw-Hill 产品面经代理 200/240KB，Wiley／Cengage／Addison-Wesley 待补测；
   仍被站点级挡住的是 Cambridge／SIAM／Princeton Press／Harvard 系页。
3. 挡住第④ 步的**只剩我们自己写死的 `trust_env=False`**（Q84-m），不再是用户网络——**W-2 已按「显式代理优先、
   默认仍直连」落码**，生产客户端 `build_client(proxy=...)` 复测见「过程与证据」节：代理路由下维基 REST、
   OpenLibrary、Internet Archive、谷歌学术四面回归可用，① 步 `collect_evidence` 四个 spec 全绿。
4. 慢面（直连 72.5s／88.3s）在代理路由下降到 10.9s／5.1s，取证预算随之放宽。
5. 「直连全灭」须按面收窄：`catalog.mit.edu`（34.0s）、Springer（5.6s）、`pypi.org`（60.3s）直连仍 200，
   死的是维基、书目 API 面与学术面（15~30s 连接超时）；`zh.wikipedia` 摘要面经代理虽 200 但正文仅 126~127 字符，
   属**该条目摘要本身偏短**还是取法不当，待 W-3 定点复核后再定档。

## 待裁项（用户逐条给口径后才动码）

| ID | 待裁 | 备注 |
| --- | --- | --- |
| Q84-a | 套形状档位值域改法：新立三档取代现五档 `position`，还是保留五档并加「必有入门 + 必有全面」硬门 | **裁定（2026-11-01）：保留五档 `position`（整理层）；`tier` 三档（introductory/comprehensive/supplement）只在提名层；「必有入门 + 必有全面」由 `tutorials@v5` 代码硬门判。** 原备注：现五档承载不了 O-6 意图（实测落 comprehensive/intermediate，无一套被指定为入门） |
| Q84-b | 习题集与题解的强度：基础套与深度套是否**必检**习题集、题解是否为尽力项 | **裁定（2026-11-01）：题解与习题共用 `exercise_ref` 一个槽（roles 区分 `exercises`/`solutions`）；习题侧为必检项（缺位入 `missing_roles` 并补提名），题解为尽力项（缺位入 `soft_gaps`）；教材本身自含习题时视为习题侧已满足（见 Q84-n）。** 原备注：现状实测 `exercise_ref` 100% 为 null，是最大缺口 |
| Q84-c | 美版优先的机器判据形式 | **裁定（2026-11-01，G3）：`language` 填原著语种（英文原著填 en，即使推荐中译本）；本轮核验只证「有这本书」，译本与能否下载归后续链路。** 原备注：现契约只有 `language∈{zh,en}`，判不出「原版英文的中译本」 |
| Q84-d | 是否新增 `original_title`（可空）与译本表达 | **裁定（2026-11-01）：`original_title` 在提名层必填（校验器强制），作为检索第一钥匙。** 原备注：同时是检索钥匙（QED-079 H-1：中文行 `original_title` 是英文渠道第一钥匙，当前多为空） |
| Q84-e | 是否新增 `basis` 依据字段及其形状（信源 id + 核验方式 + 页 URL） | **裁定（2026-11-01）：`basis` 只 5 个字段（`provider`/`provider_id`/`url`/`verified_title`/`verified_language`），由核验池回填。** 原备注：段2 已有 `university_basis` 先例；段3 现**无任何依据字段**，选书不可回查 |
| Q84-f | `intro`（现 100~200 字硬门）改为对④取到的官方介绍做中文归纳，还是维持模型自写 | **裁定（2026-11-01）：维持模型自写 100~200 字，素材优先取核验集的 `description`；采纳口下限 120→100。** 原备注：随 O-4；决定硬门去留 |
| Q84-g | `parallel_ref`（平行读物）槽位去留 | **裁定（2026-11-01）：保留 `parallel_ref`。** 原备注：实测里它成了「原版 + 中译本挤同一套」的容身处，反制造缺陷 |
| Q84-h | `book` 相检索件登记清单与 `ALLOWED_HOSTS` 扩集（P-2） | **未裁，W-3 未动**：须你批准后实施；本轮提名由模型完成、核验走既有 OpenLibrary/Internet Archive，不受此阻塞。原备注：现 `source_specs()` 的 phase 过滤让无 phase 的 spec 泄漏到任意相，tutorials 相拿到的是**不含书目的领域页**＝零取证 |
| Q84-i | `google_books` 能否**仅在发现/核验面**单独启用（下载面维持禁用） | **未裁，本轮未启用 `google_books`**（核验面用 OpenLibrary + Internet Archive）。原备注：其 `description` 是覆盖面最广的官方介绍源；QED-079 已裁从 `DEFAULT_SOURCES` 摘除 |
| Q84-j | ⑥ 下载登记走哪条面：QED-079 口径 7 的 GitHub 登记面，还是新增「出版社/作者站开放获取」provider | **未裁，W-9 未动**（与 QED-079-A 渠道面同批评估）。原备注：后者需新适配器 + 逐跳复检与 SSRF 公网校验 + 字节硬顶 + 机器验收门槛 |
| Q84-k | 模型调用次数与预算上限（1 次 → 判定+整理 2~3 次） | **裁定（2026-11-01，实测）：每课 2~3 次模型调用（提名 1~2 轮 + 整理 1 次）；`max_tokens≥16384`、超时 300s 维持现值。** 原备注：本地 9B 单次 35~90s；G5 20000 字符、G8 6500 估算 token 是现值 |
| Q84-l | 「合起来覆盖课程全部知识点」的覆盖判据由什么供料 | **未裁，本轮只做形状三问（可枚举）、覆盖判定不实现**——段2 无知识点清单，`assess_shape` 注释与设计文档已写明。原备注：段2 只输出 `summary`，**没有知识点清单**；不解决则覆盖只能是模型自述 |
| Q84-m | **取证客户端的路由口径**：`build_client` 改按显式 `QED_PROXY` 出网、还是跟随系统注册表代理、还是维持 `trust_env=False` 直连 | **已按第一条实施（W-2），2026-11-01 追认**：只认显式 `proxy` 形参、空串即直连、绝不自动跟随环境或注册表——理由是环境代理一旦生效会把本机回环 8900/8901 打成假 502。第二、三条未采；若你要改成「注册表代理自动生效」，那是另一处差异，需另开。约束正文已按两笔取证改写并留档 |
| Q84-n | 教材本身即「教材 + 习题集」合体（自带成体系习题）如何处理 | **裁定（2026-11-01 追补）：沿用既有 `roles` 多值口径——提名层教材册声明 `exercises_included`，核验后该行 roles 落 `textbook + exercises`，三问视为习题侧已满足、`exercise_ref` 可为 null；同一本书不得同时写进 textbook 与 exercise 两槽（首轮 Abbott 题解册重复列册即此错）。** 原备注：`qt_books.roles` 与 `qt_knowledge.exercise_ref=NULL` 早已支持该类型，五步链此前未接线，致自含习题的教材仍被打回补提名 |
| Q84-o | 整理步同批**跨套复用**教材（v3 明文放行）是否应设硬门 | **未裁**：v4 真机数学课产出「第 2 套＝Stewart 上下册＋题解、第 3 套＝Stewart 上册＋同一题解」的重复套——模型用放行口凑满 3 套。两条可选：① 维持 v3 放行，重复套由采纳口人工剔除；② 升 `tutorials@v6`，加「同一批内不得一套的教材集合完全包含于另一套」硬门（仍保留中译本/原版分属两套的正当复用）。建议②，未动码待裁 |

## 工作项

| 项 | 内容 | 交付物 |
| --- | --- | --- |
| W-1 | 契约成文与待裁清零：本壳 + Q84 逐条口径（a~g/k/m 落定，h/i/j/l 留待裁） | 口径表更新（本壳「待裁项」节逐条裁文 + 「已确认口径」节） |
| W-2 | **甲（P-1）落地** ✅ **已交付**：`build_client` 与 `collect_evidence` 增显式 `proxy`（给了才改道、默认直连、`trust_env` 恒 False；回环由白名单结构性挡开），通路验收收敛成可重跑探针 `tmp/q98_production_route_check.py`（调用生产函数本身）；默认测试仍零公网 | 路由改造 + 三条守护用例（21 passed）+ 通路验收表（`tmp/q95-channel-probe/production-route/`）；本壳前置条件 P-1 与「过程与证据」节登记状态 |
| W-3 | **未动**（随 Q84-h、P-2）：`book` 相发现面检索件与 `ALLOWED_HOSTS` 扩集须你批准后实施；本轮提名改由模型完成，不依赖本项 | — |
| W-4 | **已交付**：存在性核验池 `application/tutorial_pool.py`——书名+作者+语言逐本证真（OpenLibrary / Internet Archive，按 `settings.proxy` 出网），命中取出版社/版次/年份/介绍/页 URL；缺作者走「作者缺失」短路不空搜；书名匹配收窄（配套册标记不得互相冒充、短侧容差 ≤2 词） | `build_pool` + `tests/test_tutorial_pool.py`（默认零公网 fixture）；真机核验账见 W-7 |
| W-5 | **已交付**：形状三问 `assess_shape`（入门档/全面档/习题侧；自含习题的教材行视为习题侧已满足；题解缺位入 `soft_gaps`）+ 补提名入参 `nudge_from`（缺口 + 已提名书名/姓氏） | 判定件 + 守护用例；覆盖判定随 Q84-l 不实现 |
| W-6 | **已交付**：`nominations@v4` 提名步（成组提名、补提名轮窗口 1~6、习题侧作者可空、`language` 原著语种、`original_title` 必填、教材册可声明 `exercises_included`）+ `tutorials@v5` 整理步（模型只写 `line_id`，书目与 `basis` 由池回填；教材与习题同教程；入门/全面硬门） | 两模板 + 校验器 + 注册表清单同步 + 守护测试（`tests/test_prompt_lab_course.py`、`tests/test_prompt_template_ids.py`） |
| W-7 | **已交付**：两域两课真机（数学分析 / 计算机一门，经 8900 网关、本地 9B），首轮暴露三处契约卡死后修正复跑 | 逐字请求/响应落 `tmp/q130-live/`、`tmp/q131-live/`；`qed_llm_calls` 327~336 行按 `prompt_template` 可回读 |
| W-8 | **已交付**：`design/exploration-pipeline.md` 五步链与口径晋升；`architecture/api.md` 响应字段与模板号；`code-map.md` / `system-overview.md` 模块映射（含 `application/tutorial_pool.py`）；采纳口 intro 下限随 G3 改 100 | 门禁 `test_documentation` 绿 |
| W-9 | **未动**（随 Q84-j）：⑥ 开放获取件下载登记对接 | 与 QED-079-A 渠道面同批评估，避免重复建渠道 |

## 验证与验收

- 每步真实模型调用落 `qed_llm_calls` 并可按 `prompt_template` 回读（无留痕＝未发生）。
- 默认测试零公网：W-4/W-6 一律以固定 fixture 覆盖协议，真实连通性由人工检查（强制约束）。
- 门禁：定向测试（`tests/test_prompt_lab*.py`、`tests/test_tutorial_pool.py`、`tests/test_orchestration.py`、`tests/test_book_providers.py`）+ `ruff check src tests` + 全量 `pytest -q` + `tests/test_documentation.py`，保留其他窗口的工作树改动。
- 契约验收线以台账行判据为准；探针结论变更时回写本壳「信源实测」节并附日期戳。

## 回滚

- 模板文案或输出契约变更即 version+1：提名 `nominations@v2 → @v3`（首轮三处卡死修正）、`nominations@v3 → @v4`（自含习题类型）、整理 `tutorials@v4 → @v5`；旧版留在注册表历史，回滚＝模板注册表与校验器同批回退，不回填既有 `explore_pending` 产物。
- W-4 以新增模块接入（`application/tutorial_pool.py`，复用既有 provider，不改 `DEFAULT_SOURCES`），回滚＝摘除模块与管线接线；W-3 未动，无回滚面。
- 零库内写：本轮不新增列、不动 `qt_*` 形状；⑥ 的登记复用既有下载与清单服务。

## 过程与证据

- 2026-10-30 段3 现状梳理：`CoursePipeline.explore` 单步调用、输入三件（`course`／`book_preference`／`reference`）、
  生产 `mode="direct"` 时 `reference.text` 为空、`SOURCE_SPECS` 无 book/courses 之外的书目相、段3 输出无依据字段。
- 2026-10-30 既往实跑缺陷登记：`parallel_ref[0].language` 空串致整批 error；`exercise_ref` 实测全 null；
  `C Primer Plus` 配 `Stephen G. Kochan`（实为 Stephen Prata / Addison-Wesley）；数学三套以国内教材为主且把陈纪修本误称北师大团队；
  Rudin 原版与中译本挤同一套两条 ref 并误用 `part: Vol.1`。
- 2026-10-30 三轮渠道探针（脚本 `tmp/q95_channel_probe.py`、`tmp/q95_channel_probe2.py`、`tmp/q95_channel_probe3.py`；
  输出 `tmp/q95-channel-probe/{report.txt,round2/,round3/}`）：33 站可达性 + 12 站内容形态 + 7 站原始 HTML 检查，
  客户端与生产一致（`trust_env=False`、TLS 校验开、只读 GET、零下载）。要点已提炼进「信源序」表。
  其中 `mitocw.ups3.cdn.digitaloceanspaces.com` 一枚是本脚本自造的错地址（`getaddrinfo failed`），不作证据。
- 2026-10-31 **P-1 通路归因复测**（`tmp/q97_path_diagnostic.py`，输出 `tmp/q95-channel-probe/p1-path-diagnostic/`）：
  注册表代理 `ProxyEnable=1`、`ProxyServer=127.0.0.1:7890` **且已可用**——经代理 `en.wikipedia` REST 摘要 588 字符、
  `openlibrary` `docs=1`、`archive.org` `docs=2`、`scholar` 200（178759 字符）、`google` 200；同批**直连路由**（生产取证所用）
  上述五域全数连接超时，仅 `pypi.org` 直连 200。`zh.wikipedia` 经代理仍 403，单列待归因。环境无 `QED_PROXY`。
  **改判**：P-1 的阻塞方由「用户侧网络」改判为「本仓取证客户端写死 `trust_env=False`」；该硬约束写于 2026-10-27
  代理死亡之时，前提已变，改法随 Q84-m 裁决。前三轮探针的「不可达」结论均为**路由特定**，须按代理路由重测后方作数。
- 2026-10-31 **第四轮矩阵（代理路由，42 站次）**：`tmp/q95_channel_probe.py proxy`，输出
  `tmp/q95-channel-probe/route-proxy/`。维基（en/zh）、OpenLibrary、Internet Archive、谷歌学术由超时转 200；
  MIT Catalog 72.5s→10.9s、AMS 88.3s→5.1s；Cambridge／SIAM／Princeton Press／Harvard 系页／知乎／百度百科经代理**仍** 403；
  Google Books API 经代理 **429**（配额，非封锁）；Knuth 主页 SSL `UNEXPECTED_EOF`（站点拒绝）；MIT OCW 课程页换路由仍取不到书目数据。
  「信源序」表已按本次实测改写，旧「四家美版出版社无核验入口」结论作废。
- 2026-10-31 用户裁决 O-1（部件三收口）、O-2（全面型＝教材）、O-3（文档先行→甲→总结）、O-8（采甲），本壳立项。
- 2026-10-31 **W-2 落码 + 生产客户端通路验收（甲落地）**：`orchestration/fetchers.build_client` 增显式 `proxy`
  形参（空串＝直连、`trust_env` 恒 `False`、TLS 校验默认开），`collect_evidence` 同步透传；模块头「必须直连」硬约束
  按两笔取证改写为「显式代理优先、默认直连」。守护用例三条（给了代理才改道／`collect_evidence` 透传 proxy／
  回环主机进不了取源面），`tests/test_evidence_fetchers.py` 21 passed、`ruff` 干净、默认测试零公网。
  验收探针 `tmp/q98_production_route_check.py`（输出 `tmp/q95-channel-probe/production-route/`）**调用生产函数本身**
  （非手搓 httpx kwargs），代理取自注册表 `127.0.0.1:7890`（环境无 `QED_PROXY`），两路由对照：

  | 面 / ① 步 spec | 直连（改造前唯一路由） | 显式代理（改造后可选） |
  | --- | --- | --- |
  | `en.wikipedia` REST 摘要 | 连接超时 15.1s | 200／摘要 588 字符／2.0s |
  | `openlibrary` search.json | 连接超时 30.0s | 200／`docs=1`／1.4s |
  | `archive.org` advancedsearch | 连接超时 30.1s | 200／`docs=2`／2.2s |
  | `scholar` | 连接超时 15.0s | 200／178776 字符／2.8s |
  | `catalog.mit.edu` 科目页 | 200／34.0s | 200／6.2s |
  | Springer 搜索页 | 200／5.6s | 200／9.3s |
  | ① 步 `wiki-01`（`collect_evidence`） | **失败**：取源超时入账 | **ok**（正文仅 126 字符，见「信源序」结论 5） |
  | ① 步 `mit-01`／`mit-02`／`tsinghua-01` | 三条全 ok | 三条全 ok |

  **判定：P-1 恢复条件达成**——取证客户端可按显式代理出网、原阻塞四面回归、① 步四 spec 全绿，回环（8900/8901）
  由 `ALLOWED_HOSTS` 结构性挡在取源面之外故代理打不到服务自身。书目面**零改动**：`providers/books.py` 的
  `HttpProvider` 本已接收 `settings.proxy`，只待 `QED_PROXY` 落到根 `.env`（用户侧动作，本仓未收到该值）。
- 2026-11-01 **五步链落码 + 首轮真机（math/cs）暴露三处契约卡死**：补提名轮合法的 1 套被「2~6 套」门拦；
  习题侧 `authors: []` 被 ref 契约判非空失败；中译本提名把 `language` 标 `zh`，而 OL/IA 只登原著 `en`，
  按口径 6 全数判「语言不符」（Abbott/Bartle/Weiss 三例）。处置＝`nominations` 升 `@v3`（补提名轮窗口 1~6，
  经 `validate_for`）、核验池对空作者短路入 `missing`（不空搜）、`language` 口径改为**原著语种**（与 G3 只证存在一致）。
  留痕行 327～331，逐字响应 `tmp/q130_responses.json`。
- 2026-11-01 **修正后复跑（W-7 交付数字）**：数学分析 591s／3 次调用（提名 ×2 + 整理）／提名 4 教程 8 本 → 核验 3 本教材
  （Rudin 全面、Bartle 入门、Abbott 入门）、习题侧 0（2 条作者缺失 + 1 条无命中，如实入 `missing`）→ 3 套；
  计算机一课 359s／2 次调用／提名 2 教程 3 本 → 3 本全证真（含 Weiss 题解册）→ 2 套、第 1 套带 `exercise_ref`。
  留痕行 332～336；产物 `tmp/q131-live/{math,cs}/report.json` 与 `summary.json`；全量门禁 793 passed / 1 skipped、`ruff` 干净。
- 2026-11-01 **`nominations@v4` 真机复跑（数学一课，Q84-n 验收）**：802.2s／4 次模型调用（提名 ×3＝首轮 1＋校验修复 1＋补提名 1；
  整理 1）；提名 4 教程 8 本。自含习题声明生效——Rudin、Apostol 上下册、Stewart 上下册均在教材册上带
  `exercises_included: true`，核验行 roles 落 `textbook + exercises`；首轮缺口只有 `missing_tiers: ["introductory"]`
  （Apostol 两册在 OL/IA 均未命中），`missing_roles` 为空，**习题侧不再被无谓打回**；终局 shape 充分、
  `missing_roles`/`soft_gaps` 均空，3 套（position 自选 advanced/beginner/intermediate）。留痕 337～340，
  产物 `tmp/q133-live/math/{report.json,calls.jsonl}`。
- 2026-11-01 **同一轮暴露一处假证真并已修**：题解册「Student Solutions Manual for Stewart's Calculus」被书名仅为
  「Calculus」的教材记录判真，basis 回指教材＝假书证据（违反 R3）。核验池书名匹配收窄为「配套册标记不得互相冒充
  ＋书名短侧容差 ≤2 词」，补三条守护用例（`tests/test_tutorial_pool.py`，39 passed）；真机复放同一题解册
  （`tmp/q134-live/report.json`）：6 条命中全数判「书名不符」入 `missing`，两册教材仍证真。
- 2026-11-01 **同轮产物留一处待裁 Q84-o**：第 3 套是第 2 套的子集（同教材＋同题解），根因是 v3 明文放行的跨套复用口；
  未动码，待用户选「人工剔除」或「升 `tutorials@v6` 加包含关系硬门」。

## 关闭与归档

按 `qed-closeout` 两态判定，本壳判 **Retain**：信源实测表、五步链主体划分与 Q84-a~o 裁决史有长期查阅价值；
关闭后正文按 [ADR 0009](../adr/0009-closed-plan-archival.md) 归档至 `docs/history/baselines/`，
契约正文随 W-8 晋升 `docs/design/exploration-pipeline.md`。

- 2026-11-01 **收口**：W-1/W-2/W-4/W-5/W-6/W-7/W-8 交付并经全量门禁（`ruff` 干净、799 passed / 1 skipped、
  `qed-tracker --version` 0.5.0、`catalog --help` 正常）；关闭时未提交 git（工作树含其他窗口改动）。
- **随行遗留（转 QED-084-A）**：W-3（`book` 相发现件 + `ALLOWED_HOSTS` 扩集，随 Q84-h/P-2）、W-9（开放获取件
  下载登记，随 Q84-j），以及待裁项 Q84-i（`google_books` 仅核验面启用）、Q84-l（覆盖判据）、Q84-o（整理步
  跨套复用硬门）。本壳的已确认口径（Q84-a~g/k/m/n）已随 W-8 进入设计正文，不随遗留回退。
