# 教材检索词与下载途径探索轮（QED-079）

状态：Accepted（2026-10-18 用户裁决口径 1~5 立项；实现状态 **In Progress**——W-0/W-1/W-3/W-4a/W-4b/W-5 已交付，
W-2 检索词实验 B 与 W-6 回填未做；2026-10-20 增补口径 6~7（版次降级、GitHub 登记面）、
`google_books` 摘除已按裁决落码、渠道集结论与拟采纳口径 8 见「渠道集结论」节）
任务类型：支撑材料（QED-085 主计划所有）
最后更新：2026-11-27
需求方：用户（本项目核心＝精准找到合适的教材与习题集，并用恰当的检索词与下载途径把书取回来；本轮先实验探索，成果收敛后再合入主链路）
目标项目：QED-Tracker
评审方：用户
关联设计：[下载管线设计](../design/download-pipeline.md)（来源协议、阶段 1 检索、阶段 2 确认、数学课程选书要求）
关联计划：[来源探索与评估](2026-09-source-discovery.md)（QED-054，本轮结论回填其来源评估矩阵）、[下载链路评估](2026-09-14-download-channel-evaluation.md)（QED-069，本轮的找得率/成功率口径与实测数据是它的输入）、[v1.0 后续任务链条梳理](2026-09-24-v1-task-chain.md)、[四门课程教材全量取书扫荡](../history/baselines/2026-10-23-qed079a-download-sweep.md)（QED-079-A 子任务，2026-11-01 关闭：对象面由 10 本基准扩至 4 门课全部 26 行、交付物由口径草案改为实落件账，属本行成功标准之外的新口径，故按「成功标准冻结」规则另立子任务承载，本行文本未改）
关联 Tracker：QED-085（本文件为支撑材料，不独立挂台账；原 QED-079 已并入）、QED-079-A（2026-11-01 关闭）
关联 ADR：[ADR 0011](../history/adr/0011-artifact-placement-hygiene.md)（探针脚本与取证产物落位）
归档判定：随 QED-085 主计划关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定

> 本文件只保存检索词与下载途径的实测证据，不单独承载任务状态；现行任务状态与成功标准以 [QED-085 主计划](2026-09-14-download-channel-evaluation.md) 和台账为准。

## 目标与成功标准

**目标**：用一组**已定稿的目标书目**做可控实验，回答两个问题——① 教材/习题集的检索词该怎么编排才能在
各渠道稳定命中目标版本；② 除现有四渠道外，还有哪些下载途径真实可用、可用到什么程度。本轮**只出证据
与口径草案**，实现留给收敛后的主链合入轮。

**成功标准**：

1. 基准对象集固定并核对完毕（含每本的持有态与 `original_title` 覆盖情况）。
2. 检索词实验 A/B 完成：每本对象 × 每渠道 × 每条检索词都有「命中档位 + 位次 + 失配原因」的实测格子，
   并据结果产出**检索词规则集 v2 草案**（含渠道适配表）。
3. 下载途径三段门槛按序产出：可达性报告 → 发现/人工指引可行性 → 自动下载接入可行性材料（第三段只出
   裁决材料，不实施）。
4. 结论回填 [来源评估矩阵](2026-09-source-discovery.md) 与 QED-069 的统计口径章节，并给出下一轮（主链合入）
   的工作清单。
5. 文档门禁 `tests/test_documentation.py` 与完整门禁绿；全程零 `src/` 改动、零数据库写入、数据根 `raw/`
   零读写（大体积实测下载中间件只落 `QED_DATA_ROOT` 的探索子桶，任务结束清理，见「探针执行规范」）。

## 已确认口径（2026-10-18 用户裁决 1~5；2026-10-20 增补 6~7；8 为拟采纳待确认）

| # | 口径 | 影响 |
| --- | --- | --- |
| 1 | 本轮独立成 QED-079 本期计划行，QED-069 已冻结的事项与成功标准不改写；QED-054 继续作滚动矩阵承载 | 计划归属与回填位置 |
| 2 | 检索词实验**不用模型**：只跑硬编码规则集与人工手写变体的对照，LLM 变体质量对照留下一轮 | W-1/W-2 不接 8900 网关，不产生 `qed_llm_calls` |
| 3 | 下载途径分三段门槛：**先出可达性报告** → 合格者按「发现 + 人工下载指引」评估 → 实测确有可用直链且评估合适，才提出接入通用下载器 | W-3/W-4/W-5 顺序不可颠倒；W-5 只能以裁决材料形态收口 |
| 4 | 探索成果收敛后才合主链路代码 | 本轮 `src/` 零改动 |
| 5 | 产物**分层落位**：探针脚本与取证 JSON 留仓库 `tmp/q079/`；大体积实测下载中间件落 `QED_DATA_ROOT/tmp/qed-tracker/evaluation/QED-079/`；结论与表格回写本计划 | 见「探针执行规范」落位表；`raw/` 仍零读写 |
| 6 | **2026-10-20 增补**：匹配判据改为**书名 + 作者 + 语言是硬约束，版次/年份降为软信号**——没有对应版次可接受其它版 | 取代 W-5 第 3 条「版次错位＝找到了但不准」的判定；替代版必须留实际版次指纹，并需要选版规则与内容级作者核验（Q79-m） |
| 7 | **2026-10-20 增补**：**登记可达且内容丰富的 GitHub 上传仓库，检索在库内进行**，后续经新链路下载；作者/出版社官网按登记线索走、不立渠道 | 收窄 Q79-h（GitHub 面可自动下载，IA 用户上传件与课程页托管待一体裁定）；GitHub 检索形态定为「登记表 → 扫树 → raw 直链」（Q79-l） |
| 8 | **拟采纳，待用户确认**（我据实测改写）：**渠道集冻结**——不再主动探测新站，剩余缺口转入登记面结构化 / 书目数据补齐 / 人工指引可执行化三条既有工作线。**注意这不等于「三渠道够了」**：三渠道自动可取只有 1/9（中文书 0/5），够不够用取决于口径 6/7 的登记面是否立起来 | 见「渠道集结论」节；确认后 W-3 的「继续逐站实测」不再排新站，探索轮重心转回 W-2 与主链合入材料 |

## 基准对象集（固定，不随轮次增删）

用户指定的实验用书目（对象 ID 取 `docs/knowledge/math-advanced/*.json` 的 `book_id`）：

| 课程 | 教程 | 对象 book_id | 书目 | 语言 | 已知检索难点（待实测验证） |
| --- | --- | --- | --- | --- | --- |
| 数学分析 | 教程2 | `mathanalysis-b02` | Apostol《Calculus》Vol.1（Wiley 2nd, 1967） | en | 书名极通用（Calculus），同名单卷书海量；卷标识 `Vol.1` 与远端 `Vol. I`/`Volume 1` 写法不一致 |
| 数学分析 | 教程2 | `mathanalysis-b03` | Apostol《Calculus》Vol.2（Wiley 2nd, 1969） | en | 同上 |
| 数学分析 | 教程2 | —（待 W-0 核对） | Apostol《Calculus》中文译本 | zh | 书行是否存在未定；若不存在，中文版只作探针对象，不建书行 |
| 高等代数 | 教程2 | `linearalgebra-b02` | Axler《线性代数应该这样学》中译（人邮 2009，对应英文第 2 版） | zh | 中译书名与原名 `Linear Algebra Done Right` 需同时可用；作者官网自第 3 版起合法公开全文（与本书行版本不同） |
| 高等代数 | 教程2 | `linearalgebra-b06` | 普罗斯库烈柯夫《线性代数习题集》中译（高教社 1981，周晓钟译） | zh | 俄文原名/英文译名（Proskuryakov, *Problems in Linear Algebra*）与 Mir 旧档形态；译者名当前被规则排除 |
| 概率论 | 教程4 | `probability-b05` | Casella & Berger《Statistical Inference》2nd | en | 无中译流通；Cengage 版权方，合法直链预期稀缺 |
| 常微分方程 | 教程1 | `ode-b01` | Boyce & DiPrima《常微分方程与边值问题》中译（机工 第11版 2019） | zh | 原名与版次组合、中译书名撞名 |
| 常微分方程 | 教程1 | `ode-b05` | Schaum's Outline《微分方程》中译（科学出版社） | zh | 丛书名（全美经典学习指导）当前不进检索词；系列名撞车多 |
| 常微分方程 | 教程2 | `ode-b02` | Hirsch-Smale-Devaney《微分方程、动力系统与混沌导论》中译（人邮 2008） | zh | 长书名、三作者、世界图书版为英文第 3 版影印 |
| 常微分方程 | 教程3 | `ode-b03` | Teschl《Ordinary Differential Equations and Dynamical Systems》（AMS GSM 140） | en | 作者主页官方免费 PDF，属最干净一环，可直接验证直链链 |
| 常微分方程 | 教程4 | `ode-b04` | Strogatz《非线性动力学与混沌》中译（机工 2017，第2版） | zh | 原名 *Nonlinear Dynamics and Chaos* 撞名课程与讲义 |

可选加测（不计入基线，仅在 W-2 需要对照时启用）：`mathanalysis-b18`（Fitzpatrick《高等微积分》）、
`mathanalysis-b12~b16`（菲赫金哥尔茨三卷 + 谢惠民上下册，已被 QED-054 第三轮实测覆盖）。

## 现状基线（本轮起点，代码事实）

- 阶段 1 规则集只有四条，且**出版社/丛书/年份不进检索词**（[book_fetch.py:112](../../src/qed_tracker/application/book_fetch.py)
  `_hardcoded_queries`，设计表 ①~④）；作者姓取 `_surname`（空格分段取末段），译者不参与检索词。
- 渠道遍历顺序＝`QED_SOURCES` 声明顺序（internet_archive → open_library → google_books → libgen_li）；
  本行为 2026-10-18 起点快照，**2026-10-20 起默认已摘除 `google_books`**（见「渠道现状与裁决」节执行状态）；
  渠道内**命中即止**，跨渠道去重键 `(provider, provider_id, title.casefold())`。
- IA 有 CJK 特判（[books.py:105](../../src/qed_tracker/providers/books.py) `_build_solr_query`：首词 `title:"精确短语"` + 其余 `AND`），
  其余渠道把 query 原样透传——**同一串检索词在不同渠道的形态适配是未验证变量**。
- `libgen_li` 恒 `metadata_only`，人工指引靠 `Candidate.links`（torrent / IPFS / ed2k）。
- **全仓无 ISBN 建模**：`qt_books` 无 ISBN 列，`_hardcoded_queries` 也拿不到 ISBN；但 `Candidate.identifiers`
  已能携带 Google Books 的 `isbn10/isbn13`——即「检索侧无钥匙、候选侧有钥匙」的不对称。
- 预筛门槛：标题相似度 < 0.82 或作者全部 < 0.72 硬跳过（语言冲突硬跳过）。
- LLM 兜底为书级全局一次（`book-query/variants@v1`），本轮按口径 2 不启用。

## 度量口径（本轮统一判据）

| 指标 | 定义 | 用途 |
| --- | --- | --- |
| 命中档位 | `exact`（目标版次命中）/ `other_edition`（同书不同版次或不同语言版）/ `noise`（只返回无关书目）/ `zero` | 找得率的分子判据 |
| 位次 | 目标候选在返回序列中的 1-based 序号（未命中记 `-`） | 规则集排序质量 |
| 元数据完整度 | 返回候选中 title/authors/year/language/publisher/page_count 五字段非空数 | 候选质量列 |
| 可达性 | 直连状态码 / 代理状态码 / 是否挑战页或登录墙 / 链接形态（HTTP 直链、torrent、IPFS、ed2k、网盘、借阅） | W-3 矩阵 |
| 下载成功率 | 仅对 HTTP 直链统计：首字节成功、稳定传输、机器验收硬门槛（魔数/可解析/非加密/页数/大小）结果 | W-5 材料 |
| 人工指引完备度 | 能否给出「来源页 + 下载方案 + 预期文件名/大小/md5」三要素 | W-4 交付判据 |

找得率分子＝`exact`；`other_edition` 单列报告（它决定「降级取英文原版」是否可行，不能混进分子）。

**口径 6 的影响（2026-10-20 起）**：版次降为软信号后，**登记式面（W-5g 起的 GitHub / 官网 / 课程页候选）的
分子判据改为「书名 + 作者 + 语言三维相符即算可用」**，`other_edition` 不再自动排除，但替代版要显式记实际版次。
注意方向是**单向放宽**：只有「同语言不同版次」被放行，原括注里「降级取英文原版」这一类**换语言降级被语言
硬约束排除**（中译行不收英文原版，英文行不收中译本）。既有 W-1 / W-3 / W-4a 各表的数字**仍按旧档位口径
报告，不追溯改数**——两套数并记，引用时须说明是哪一口径，否则「自动链成功率」会被误读
（旧口径 `ode-b01` 属 `other_edition` 不入分子，新口径入）。

## 工作项

| 项 | 内容 | 交付物 |
| --- | --- | --- |
| W-0 | 基准集核对：逐本确认 `qt_books` 持有态、`original_title` 是否填充、中文版书行是否存在；固化对象表 | 本计划「基准对象集」节勘正 + 对象清单 JSON 落 `tmp/q079/` |
| W-1 | **检索词实验 A**：现有规则集 ①~④ 逐本逐渠道跑，填「对象 × 渠道 × 检索词」命中矩阵，记录每格失配原因（标题相似度过低/语言冲突/作者缺失/零返回） | 命中矩阵 + 失败原因分类计数 |
| W-2 | **检索词实验 B**：对 A 中未达 `exact` 的格子，人工手写变体逐条实测（假设清单见下），产出**规则集 v2 草案**（含「哪条规则在哪个渠道有效」的渠道适配表与是否推翻「出版社/丛书/年份不进检索词」的证据） | 规则集 v2 草案（表格形态，只在本计划承载） |
| W-3 | **可达性报告（第一段门槛）**：渠道候选清单逐站实测连通性、反爬形态、登录/借阅限制、链接形态；现四渠道复测连通性漂移 | 渠道可达性矩阵（对齐 QED-054 矩阵列） |
| W-4 | **发现与人工指引可行性（第二段门槛）**：对 W-3 判为可达的站，实测「书目能否稳定解析 + 能否给出下载方案三要素」，与 `libgen_li` 现有形态对齐比较（**2026-10-20 W-4a 实取 + W-4b libgen 三要素/直链已收口，见证据节**） | 指引可行性评估表 + 「发现专用」候选清单 |
| W-5 | **自动下载接入可行性材料（第三段门槛）**：对实测确有可用 HTTP 直链的来源，评估接入通用下载器的适配性（含逐跳复检与 SSRF 公网校验、字节硬顶、预算、机器验收是否直接适用），**只出材料，不改 `src/`** | 接入评估材料 + 未决项结论建议 |
| W-6 | 结论回填与合入清单：来源评估矩阵（QED-054）回填、找得率口径对接 QED-069、列出主链合入轮工作项（新渠道 provider、规则集 v2 落 `_hardcoded_queries`、`original_title`/ISBN 数据补齐、`google_books` 从 `DEFAULT_SOURCES` 摘除（**2026-10-20 已执行**）、渠道契约归并进 `design/download-pipeline.md`） | 回填后的矩阵 + 主链合入工作清单 |
| W-7 | 文档收口与门禁：本计划证据节补全，运行文档门禁与完整门禁 | 门禁输出 |

## 检索词假设清单（W-2 逐条实测，不得凭印象采纳）

| # | 假设 | 证否条件 |
| --- | --- | --- |
| H-1 | 中文书行的 `original_title`（原名）是英文渠道的第一钥匙；当前多数中文行该字段为空 → 规则 ① 实际退化为 ② | 实测证明 ②/③ 已足够命中 |
| H-2 | ISBN-10/13 在 libgen 系与 Google Books 是最高精度键（多卷本与「同一书不同版」几乎无歧义） | 实测命中率不比「原名＋版次」高 |
| H-3 | 卷名规范化（`Vol.1`/`Vol. I`/`Volume 1`/`第一卷`/`上册`）是 Apostol 两卷与菲赫金哥尔茨三卷的关键差异项 | 卷名变体对位次无影响 |
| H-4 | 丛书名（GSM 140、全美经典学习指导、现代数学基础丛书）在特定渠道提精明显，应作为渠道专用可选词而非全局词 | 加丛书反而丢命中 |
| H-5 | 「出版社＋年份」当前被规则排除，但中译旧书（1981 高教社、2008 人邮）撞名严重，需实测该排除是否成立 | 排除后位次已最优 |
| H-6 | 译者名当前排除是对的（污染结果），但对 1981 类老译本可能是唯一可检标识 | 译者名命中优于原名 |
| H-7 | IA 的 CJK 短语策略需要推广为「按渠道形态适配」：同一语义 query 在 GB 应走 `intitle:`/`inauthor:` 前缀 | 原样透传在 GB 已达最好位次 |
| H-8 | 俄文原名（普罗斯库烈柯夫、Демидович 类）检索需第三语种形态，当前规则完全不覆盖 | 英文/中文名已足够 |
| H-9 | 「书名 + solutions/manual/题解」词尾只对 exercise 类有效，对 textbook 类产生噪音 | 词尾对两类都提精 |
| H-10 | 规则集的「渠道内命中即止」在低精度规则下会过早停止（首个 `other_edition` 挡住后面的 `exact`） | 位次统计显示无此现象 |

## 渠道候选清单（W-3 逐站实测）

按「优先合规开放 → 再看版权敏感」排列；版权敏感站一律止步于「发现 + 人工指引」，
自动写盘只留给合规来源（承接 QED-054 边界约束与 libgen 发现专用裁决）。
**2026-10-20 用户改判（见 Q79-h、W-5g）**：GitHub 用户上传仓库这一面按「可登记 + 可在库内检索 + 后续经新链路
自动下载」处理；上面那句「一律止步于发现＋指引」对它不再成立，其余托管面（IA 用户上传件、大学课程页）
是否与之一体对待仍待裁。

| 类别 | 候选 | 探索要点 | 预期与风险 |
| --- | --- | --- | --- |
| 现有基线 | internet_archive / open_library / ~~google_books~~（2026-10-18 裁决禁用） / libgen_li | 复测连通性漂移与**中文覆盖**；重点转向「除 libgen 外还有谁有中文货」 | GB 匿名配额按日计量、全球共享 consumer，不可依赖；IA/OL 中文覆盖实测近零 |
| 官方/作者合法全文 | Teschl 作者页（AMS GSM 140）、Axler 作者官网（第 3 版起 Springer 授权公开）、AMS/SIAM/MAA 开放条目、OpenStax/OTN 类开放教材库 | 是否存在**对象书目对应版本**的合法整书直链；版本错位（免费第 3 版 vs 书行第 2 版中译）如何处置 | 最干净的一类，但只有少数对象命中 |
| 中文官方平台 | 科学文库（sciencep，证书问题待复测）、高教社/人教社官方站点、国家图书馆/馆际借阅类 | 可下载范围是整书还是样章；证书失败根因属本地根证书还是站点 | 样章≠成品，需明确「样章不得登记为教材成品」 |
| 馆藏扫描与借阅 | IA 控制下借阅（borrow）条目、HathiTrust、WorldCat/OCLC 记录 | 只作**书目发现与定位**线索；借阅制内容不做抓取 | 不绕过登录/DRM/借阅技术措施 |
| 论文侧影子站（用户点名探索） | sci-hub 系镜像域 | 教材/习题集按 DOI/ISBN 能否命中；镜像域轮换与稳定性 | **预期低**：该站面向论文 DOI，教科书基本不收录；本轮用对象集实测证实或证否 |
| 影子书库（版权敏感） | Anna's Archive（现 `RETIRED_PROVIDERS`）、libgen 系其他镜像域与子站（含 md5/ identifiers 查询接口） | 元数据解析可行性、是否有稳定 HTTP 直链、反爬形态 | 维持「发现 + 人工指引」口径。**W-4b 已把「有没有 HTTP 直链」实测收口**（Q79-a）：libgen 页面自挂的三类 IPFS 网关 + `.onion` 全部不可自动取（TLS 中断 / Cloudflare 挑战 403 / 404-403 / 需 TOR）；指引三要素 7/9 本齐（含 ed2k 精确文件名、字节、md5） |
| 用户上传仓库（用户点名思路，W-5 + W-5g 实测） | **登记可达且丰富的仓库**（用户 2026-10-20 口径）：`apachecn/huazhang-math-book`（华章 74 PDF，**唯一对本基准集有货的**：新判据 6 本 / 9 行）、`TapXWorld/ChinaTextbook`（1905 PDF，K12 为主，0 货）、`Dujltqzv/Some-Many-Books`（109，计算机为主，0 货）、`ailyanlu1/math-1`(11)、`xitongsys/ML`(11)、`xhr0804/PDFbooks`(21) 均 0 货；`wx-chevalier/Mathematics-Notes` 等 4 库本轮被匿名配额 403 挡住 | **仓库搜索按检索词不成立**（只匹配库名/描述），成立形态＝先登记仓库再扫文件名；raw 直链可用（HEAD 200、12.5–38 MB、非 LFS）。新判据（书名+语言硬、版次软）下命中行 9/6 本，其中 **9/9 的作者名不在文件名** → 作者与语言必须下载后按内容核验 | 覆盖度取决于「该中文丛书是否有人整库上传」；同书多版是常态（线性代数 3 版、概率论基础教程 2 版）→ 需要选版规则；匿名 GitHub core 60/小时会打满（实测 4/10 库本轮未扫到）→ 规模化需 token 才能解锁 code search 去发现新库；版权类同 IA 用户上传件（Q79-h，本面已按用户口径可自动下载）；**W-5h 实测该类件为纯扫描件、无文本层**（`text_chars=0`），现成内容核验对其放行 → 找准只能靠登记指纹 + 人工目检或 OCR（Q79-m） |
| 网盘/课程资源流通 | 中文教材常见网盘链接、课程群资源 | 只评估能否作为**人工指引**记录形态（不稳定、无元数据、无校验） | 预期只进指引，不进自动化 |

## 探针执行规范

### 产物分层落位（口径 5）

| 层 | 内容 | 落位 | 生命周期 |
| --- | --- | --- | --- |
| 开发临时件 | 探针脚本、捕获输出、逐格取证 JSON/文本 | 仓库 `tmp/q079/`（[ADR 0011](../history/adr/0011-artifact-placement-hygiene.md) D-2） | 结论回写本计划后即可清理，不充当长期证据库 |
| 大体积中间件 | 实测下载的 PDF/快照原件 | `QED_DATA_ROOT/tmp/qed-tracker/evaluation/QED-079/`（数据根 `tmp/` 分桶） | 任务结束清理；**不进 `raw/`**、不自动登记 |
| 结论与表格 | 命中矩阵、可达性矩阵、规则集 v2 草案 | 本计划正文 | 随计划归档（Retain/Delete 由 ADR 0009 判定） |

- 数据根子桶命名 `tmp/qed-tracker/evaluation/<任务标识>/`，与 `tmp/qed-tracker/downloads/`（通用下载器
  staging，`sweep_downloads` 只清 `.download`/`.download.part`）**物理隔离**：探索件不得使用 staging 命名模式，
  避免被清扫或被误认为在途下载。
- 该子桶是新登记条目：根仓库 `docs/design/dataset-conventions.md` 的顶层白名单只到 `tmp/qed-tracker/` 分桶粒度，
  子桶细目需根侧承接登记。根仓文件**只读**——登记诉求由用户执行或提 REQ，本计划不代改。
- `QED_DATA_ROOT` 内**不落元数据 JSON**（ADR 0018 元数据 JSON 岛禁止）：逐格取证的结构化结论只写本计划表格；
  仓库 `tmp/q079/` 内的取证 JSON 属开发临时件，不在数据根，不受该条约束。
- 确认要保留的成品由用户走既有登记端点（tmp→`raw/` 原子落盘），本轮不自动登记、不移动数据根内任何文件。
- 用户资产：仓库 `tmp/高等数学探索-输入.txt`（手写探索发起文档）按根契约应归
  `QED_DATA_ROOT/tmp/exploration/`，待用户确认后移动，本轮不擅自处置。

### 执行边界

- 探针只实例化 provider 层（`create_book_providers` / 各 Provider 类），**不 import repository/service/API**——结构上不产生
  `qt_books`/`qt_sources`/`qt_tasks` 写入；需要持有态时用只读 CLI 查询，不写。
- 公网访问只发生在人工探索轮的探针脚本；默认测试仍零公网（本轮不新增 provider，故不新增 fixture 测试）。
- TLS 校验保持默认开启，探索不因「站点证书有问题」而全局关闭校验；代理只用现有 `QED_PROXY` 配置，不改配置文件。
- 不绕过登录墙、DRM、借阅限制或反爬挑战；这类站点只记录可达性与人工路径。
- 每个实测格子都要留下可复核证据（响应摘要/候选清单 JSON），并在本计划证据节登记索引。

## 证据（W-0 核对 + W-1 首轮渠道矩阵 2026-10-18；W-3 渠道可达性、W-4a 实取与落盘验收、W-5 登记式路径、W-5g 判据改判后重算、W-5h 替代版实落与扫描件核验实测、W-4b libgen 指引三要素与直链可行性 2026-10-20；各节按执行先后排列）

探针：`tmp/q079/w1_matrix.py`（按渠道 × 对象跑生产 `_hardcoded_queries` + `_prescreen_rejection`，
零下载、零登记、不 import service/repository）。逐格原始输出在 `tmp/q079/w1_matrix_*.txt`（易逝，
本节的表是结论正本）。

### W-0 对象集勘正

- 知识正本挂书实际有**三个桶**：`textbook_ref` / `exercise_ref` / `parallel_ref`；生产教程级批处理默认
  只取前二，`include_parallel` 才纳入第三桶。原计划把 `mathanalysis-b18` 列为「可选加测」有误——它在
  `parallel_ref` 且**已 owned**。
- 书目行字段全集仅 9 键（`book_id/title/part/authors/publisher/edition/year/language/roles`）：
  **`original_title` 与 ISBN 在 26 行中零填充**（`original_title` 列与导入链支持存在，
  [db/models.py:210](../../src/qed_tracker/db/models.py#L210)、
  [knowledge_import.py:203](../../src/qed_tracker/application/knowledge_import.py#L203)，只是从未填）。
- Apostol《Calculus》中文译本：正本与 DB 均无行 → 中文版只作探针对象，不建书行（Q79-d 维持不补）。
- 持有态（10 个基准对象）：`linearalgebra-b02` 已 owned，其余 **9 本全部 missing**。
- 本地生效配置连的是 **`qed_test`** 库（不是 `qed`）；`qt_books.sha256` 全为 null——内容身份只存在于
  文件名 sha8 与 `qt_sources.note` 文本里，按哈希去重对存量书无效（QED-071 B 轮未回填）。
- 历史留痕（`qt_sources` 27 行 / 20 本）：**20 本已持有书全部 `channel=local_import` 手工导入**；
  自动取书仅 b02/b03/b06 三次尝试，全部「零可用候选 → 转人工」，其中 LLM 变体轮同样零命中（2026-09-11）。

### 渠道详情（`providers/books.py` 代码事实）

| 渠道 | 端点与鉴权 | 检索词形态 | 返回能力 | 可用性语义 | 首轮实测 |
| --- | --- | --- | --- | --- | --- |
| internet_archive | `archive.org/advancedsearch.php`，无 key，强制 `AND mediatype:texts` | **有 CJK 特判**：含汉字→`title:"首词" AND 其余`；非 CJK 原样透传 | identifier/标题/作者前3/年/语言/出版/页数 | 有 identifier 即 `downloadable`，**search 不给直链**；`resolve` 打 `metadata/<id>` 挑最大非 private PDF + 记 md5 | 英文有返回；**中文对象 targets 6/6 零返回，owned 17/17 零返回** |
| open_library | `openlibrary.org/search.json`，无 key | 无特判，原样透传 | 九字段含 `ia`、`first_publish_year`、`number_of_pages_median` | 复用 IA 的 `resolve`（靠 `ia`）；语言为 `eng/chi/fre` 三字母码 | 英文给的都是 `other_edition`；**中文 targets 全零，owned 39 格仅 1 格有返回** |
| google_books | `googleapis.com/books/v1/volumes`，**无 key 匿名配额** | 原样透传 | **唯一给 ISBN 的渠道** | `accessInfo.pdf.downloadLink` 有→`downloadable`，无→`metadata_only` | **22/22 格全 429，整渠道当前不可用** |
| libgen_li | `libgen.li/index.php?req=`，UA 伪装 Mozilla，HTML 9 列表格解析 | 中文全字段直接命中，无需特判 | 页数/大小/版式；`resolve` 出 magnet/IPFS/ed2k + md5 | **恒 `metadata_only`**，永不进自动下载 | 中文货渠道之一（**2026-10-20 W-3 复测：并非唯一**，IA 也有）；慢查询最长 28s；作者列形态致误杀 |

### W-1 命中矩阵（基准对象 × 四渠道）

| 对象 | internet_archive | open_library | google_books | libgen_li |
| --- | --- | --- | --- | --- |
| `mathanalysis-b02` Apostol V1 | 西语 Reverte 2001 影子副本，**预筛误通过** | 1961 第1版 `other_edition` | 429 | **exact 位次1** 2nd Ed Vol.1，689页/50MB，`metadata_only` |
| `mathanalysis-b03` Apostol V2 | 同上（且是 V1） | 1961 第1版 | 429 | 位次1 给 **V1**（错卷），真 V2 在位次2 |
| `linearalgebra-b02` Axler 中译(owned) | 零返回 | 零返回 | 429 | q2 位次1 2009 人邮 **264 页 = 与已持有 PDF 页数一致** |
| `linearalgebra-b06` 普罗斯库烈柯夫 | 零 | 零 | 429 | **exact 位次1** 1981 483页（社名记人民教育，正本记高等教育） |
| `probability-b05` Casella | 1990 第1版 | 1990 第1版 | 429 | 2024 CRC 版，版次待判 |
| `ode-b01` Boyce 中译 | 零 | 零 | 429 | 零 |
| `ode-b05` Schaum 中译 | 零 | 零 | 429 | 零 |
| `ode-b02` HSD 中译 | 零 | 零 | 429 | **exact 位次1** 2008 人邮（页数=0） |
| `ode-b03` Teschl | 零→noise | **exact 位次1** AMS 2011 356页，`metadata_only` | 429 | (draft) 349页 |
| `ode-b04` Strogatz 中译 | 零 | 零 | 429 | 2017 机工 515页 **版次全对，作者 0.22 → 预筛拒** |

自动下载链成功率 **0/10**：所有 exact 命中要么落在 `metadata_only` 渠道（按裁决不许自动落盘），要么版次不符。

### W-1 验证集（已持有 17 本 × 渠道）——版次指纹法可用

`local_import` 备注留有每本真实 PDF 的**页数与字节数**，可作版次指纹直接比对候选元数据：

- 页数一致＝同版次确证：Axler 中译 264↔264、《微积分学教程》第2卷 688↔688、《概率论基础教程》430↔430、
  Artin《代数》487↔487。
- 页数接近（扫描版差异）：Rudin《数学分析原理》317↔315、《数学分析习题课讲义》下册 422↔421。
- 正确拒斥：`mathanalysis-b01`《微积分及其应用》候选 471页/2018 科学社（作者 0.39 拒）——不同书；
  `mathanalysis-b07` 吉米多维奇候选 308页/1986（作者 0.14 拒）。
- 指纹失效面：libgen 候选 `page_count=0` 常见（HSD 中译、吉米多维奇题解、概率导论），需回落 `resolve`
  取 md5 再与已导入文件比对（libgen 的 md5 只在 `edition.php` 页面，search 阶段拿不到）。

### 首轮结论（检索词侧四条 + 渠道侧三条）

1. **H-1 证实且强于原假设**：中文书名与英文原名相似度恒 0，`original_title` 缺失＝中文行在英文渠道
   必零返回或必拒；它是钥匙而非优化项。
2. **H-3 证实且方向明确**：`Vol.1/Vol.2/Vol.3` 在中文库**零命中**，而 `上册/下册/第2卷` 能命中真卷
   （菲赫金哥尔茨三卷、谢惠民上下册）→ 规则 ④ 需要按语言做卷名形态映射，不是一条通用词。
3. **规则 ②（title+作者）是 libgen 上的最强词**（17 本中 12 本首位即目标版）；规则 ③（title-only）
   常返回别版或噪音；作者串含「谢惠民 等」这类带空格/「等」的名字会把 q1 打成零返回。
4. **`_similarity` 包含即 1.0**（[matching.py:29](../../src/qed_tracker/matching.py#L29)）：期望单词书名时
   预筛形同不设防（IA 位次1 影子副本、位次5 练习册题解均判通过）——「不确定候选不得自动落盘」目前
   只有 LLM 一层在守，预筛不守。
5. **作者门槛 0.72 对影子库/中文书系统性误杀**：`ode-b04` 版次全对仅因作者列形态不同被拒。
6. **「渠道内命中即止」挡住真货**：`mathanalysis-b03` 的 Vol.2 在同 query 位次2，位次1 的 V1 已使该渠道
   停止换词。
7. **google_books 断供＝ISBN 路线当前无钥匙**（H-2 无法实测），四渠道里实际可用的是 3 个，且中文覆盖
   几乎只落在 `libgen_li` 这一个不许自动下载的来源上——新渠道探索必须转向中文教材向来源。
   **本条第 2 句与第 1 句已被 W-3 复测改判**（IA 同样有中文货且直链可下；GB 的 ISBN 钥匙可由 OL 承担），
   第 3 句「转向中文教材向来源」方向成立。

### 渠道现状与裁决（2026-10-18 用户裁决 + 复测补证）

**四渠道判定**

| 渠道 | 现状 | 依据（本轮实测） | 裁决 |
| --- | --- | --- | --- |
| internet_archive | 可用 | 英文对象有返回；中文对象经生产代码检索仍 6/6 零返回——**但 2026-10-20 W-3 复测证明是检索形态失配，渠道本身有中文货且直链可下**（见「W-3 渠道可达性」节改判） | 保留；中文路待 IA 文件级检索改造（Q79-h），不再判「无中文货」 |
| open_library | 可用 | 中文 targets 全零；owned 39 格仅 1 格有返回 | 保留，主要价值是 IA 的书目入口（`ia` 键）与 ISBN 字段候选 |
| google_books | **不可用** | 22/22 格 HTTP 429 | **禁用**（从默认渠道摘除），provider 实现保留 |
| libgen_li | 可用 | 17 本验证集 12 本首位即目标版；**唯一有中文译本的渠道**；恒 `metadata_only` | 保留为「发现 + 人工指引」；中文自动下载另找来源 |

**GB 429 根因（复测 `tmp/q079/w1_gb_recheck.py`，两发单请求同错）**：

```
Quota exceeded for quota metric 'Queries' and limit 'Queries per day' of service
'books.googleapis.com' for consumer 'project_number:624717413613'   （无 Retry-After）
```

端点与协议都正常，不是契约失效，也不是我方把配额打爆：无 API key 的请求被 Google 归到**同一个共享
匿名 consumer 身份**，按 *Queries per day* 计量，日配额由全球无 key 调用者共同消耗，恢复时点与可用量
都不受本项目控制。故在当前配置（无 key）下 GB **不具备生产可用性**，禁用判定成立。将来若配 Google
Cloud key（自有配额），GB 仍是四渠道里唯一供 ISBN 的来源，届时按 Q79-f 重新裁决。

**禁用怎么落（语义已由设计文档定死）**：[download-pipeline.md:195](../design/download-pipeline.md#L195)
「渠道遍历顺序 = `QED_SOURCES` 声明顺序；**删项即禁用，不另设渠道开关**」。本轮生效配置未被根 `.env`
的 `QED_SOURCES` 覆盖（`settings.sources` 等于 `DEFAULT_SOURCES`，已核），所以禁用面很小：

| 改动 | 位置 | 说明 |
| --- | --- | --- |
| 从默认渠道摘除 `google_books` | [config.py:17](../../src/qed_tracker/config.py#L17) `DEFAULT_SOURCES` | 一行；不改 `PROVIDER_TYPES`，保留 `--source google_books` 与复测能力 |
| 内置来源列举文案 | [download-pipeline.md:59](../design/download-pipeline.md#L59)、`:195`、`:238` | 渠道清单与顺序示例要同步，否则文档与默认值漂移 |
| GB provider 测试 | `tests/test_book_providers.py:34,141` | provider 保留 → fixture 测试保留，只是不再进默认链路 |
| `qt_sources.channel` 列注释 | [db/models.py:291](../../src/qed_tracker/db/models.py#L291) | 注释是渠道枚举说明，保留 `google_books` 词条即可（历史行仍可能是该渠道） |

**执行状态（2026-10-20 用户说「开始执行」后已落码）**：上表四项按登记实施完毕——`DEFAULT_SOURCES`
摘除 `google_books`（[config.py:17](../../src/qed_tracker/config.py#L17)）；设计文档四处文案同步
（`download-pipeline.md` 来源协议节、阶段 1 渠道顺序、enrich 渠道表，加 `service-management.md` 的
`QED_SOURCES` 默认值）；`PROVIDER_TYPES` 与 GB provider 测试原样保留（`--source google_books` 仍可显式启用）；
`qt_sources.channel` 列注释保留词条。新增守护测试
`tests/test_config_catalog_matching.py::test_default_sources_exclude_google_books`，断言「默认＝三渠道 ＋
GB 适配器仍在」。这是本轮**唯一**一处 `src/` 改动，属对已登记裁决的授权执行，不放开其它代码面。

**首要目标改判（记理由，不改成功标准）**：用户裁决本轮探索的主问题由「检索词如何编排」收敛为
「**中文翻译版教材/习题集的稳定来源**」。落点是 W-3 渠道候选清单的**优先级重排**（中文官方平台、
馆藏/馆际、libgen 系中文镜像优先；sci-hub 系论文影子站预期更低），不是新增或改写成功标准——
QED-079 表行的事项与成功标准保持冻结。若后续要把「中文渠道专项」独立推进，按生命周期规则新建
子任务行承载新口径，并在本节登记改判关联。

**稳定文档承接（用户要求）**：本轮渠道结论先在本计划证据节承载；探索收口后由 W-6/W-7 归并进
`docs/design/download-pipeline.md` 的渠道节（渠道契约的唯一事实源），计划本节的表随计划归档。

### W-3 渠道可达性与中文货实测（2026-10-20）

探针：`tmp/q079/w3_reachability.py`（16 站）、`w3_deepdive.py`（三条线索深测）、`w3_followup.py`
（IA 检索形态对照）、`w3_ia_directlink.py`（直链 HEAD 验证）。逐条原始输出同名 `.txt`。

**⚠ 改判上一节**：「渠道现状与裁决」表里 internet_archive 那行「中文零货」**只在现 provider 代码的检索形态下成立，
渠道本身有中文货且直链可下**。根因是检索形态与 IA 索引粒度不匹配，不是渠道没货——证据见下。改判由本轮实测触发，
不属口径变更（QED-079 表行的事项与成功标准不变）。

**站点可达性矩阵（探针词＝中文书名「线性代数应该这样学」）**

| 档 | 站点 | 实测证据 |
| --- | --- | --- |
| A 可 HTTP 直取、合规无疑义 | Teschl 作者页、OpenStax | 作者页 `ode.pdf` HEAD=200 / 4,133,331 B；**`Teschl_ODE_DS_Chinese.pdf` HEAD=200 / 6,769,308 B（作者本人托管的中文译本）**；OpenStax 暴露 `/apps/cms/api/books/?format=json` |
| A- 可直取、版权状态待核 | internet_archive | 见下「IA 中文货证据链」 |
| B 站点可达但取不到条目 | annas-archive.li、1lib.sk、xmsoushu、hathitrust、worldcat、sci-hub.ru/.st | AA `.li` HTTP 200 但正文只有 CSS＋"Do Not Sell…"，**结果链接 0 条**（`.org` 与 `singlelogin.re` 直接 SSL EOF）；1lib.sk HTTP 513；熊猫搜书 200 是 SPA；HathiTrust 403；WorldCat 429；sci-hub 两镜像 403 JS 挑战（`.se`→`.sg` 重定向） |
| C 登录墙/付费墙（只能作人工指引） | duxiu、chaoxing、doc88、ncpssd | duxiu 直接跳 `login.jsp`＋captcha；chaoxing/doc88 captcha；ncpssd 入口 200 但 20.7s＋JS 挑战、`/books` 404 —— 一律不尝试绕过 |
| D 中文官方平台：门户可达、书目不可直取 | hep.com.cn、**xuanshu.hep.com.cn**、pep.com.cn、ebook.hep.com.cn | 全部 HTTP 200；选书平台的 `/front/book/findBookProducts`、`findDigitizationBooks` GET 只回 SPA HTML 壳（未逆向其 POST 接口）；**未见任何整书 PDF**——官方平台是选书/购买面，不是全文面 |
| E 网络侧不可达（链路问题，非站点拒绝） | sciencep.com、book.scienceread.cn、opac.nlc.cn、codetc.com、bookskys、annas-archive.org | sciencep TLS `unable to get local issuer certificate`；scienceread/codetc 本机 DNS `gaierror`；国图 OPAC `WinError 10054` 强制断开；bookskys TLS 握手超时 —— **未为此关闭 TLS 校验**（强制约束），归因（本机根证书缺 / 链路干扰 / 站点证书链不全）待人工复测 |

**IA 中文货证据链（本轮最关键）**

1. 检索形态对照（同库同词，只换 query 语法，`numFound`）：

| query 形态 | 微积分学教程 | 线性代数应该这样学 | 概率论基础教程 | 常微分方程与边值问题 |
| --- | --- | --- | --- | --- |
| `title:"CJK"`（现 provider CJK 分支拼法） | 0 | 0 | 0 | 0 |
| `title:CJK` | 0 | 0 | 0 | 0 |
| `filetitle:"CJK"` / `filetitle:CJK AND mediatype:texts` | 0 | 0 | 0 | 0 |
| 裸短语 `"CJK"`（全字段，含 OCR 全文） | 204 | 471 | 207 | 188 |
| 裸短语 `AND mediatype:texts` | 41 | 23 | 25 | 8 |

   → `title`/`filetitle` 对中文**恒零**，只有全文能命中；而全文命中的 item 是**合集**，按 `downloads desc`
   排序还会先给《杀死一只知更鸟》《XDef 2019 slides》这类无关项。**item 级检索不足以定位一本中文书。**

2. 目录级文件名匹配才是真钥匙：`gaodengshuxue0`（collection 含 `booksbylanguage_chinese`，513 文件 / 72 PDF）
   内 12 个文件命中书名关键词，含 `[俄罗斯数学教材选译] 01.微积分学教程（第1卷）.pdf` 32,784,922 B（`Text PDF`）、
   `02.微积分学教程（第2卷）.pdf` 32,444,755 B（`Text PDF`）、`03.微积分学教程（第3卷）.pdf` 8,058,868 B
   （`Image Container PDF`）＋同名 `_text.pdf` 18,442,179 B（`Additional Text PDF`）——**三卷齐全且分卷成文件**。
   另一合集 `xiandaishuxuejichu` 内 `05-线性代数与矩阵论（第二版）-许以超-高等教育出版社-2008.pdf`：
   **文件名自带出版社与年份**，支撑 H-5（「出版社/年份不进检索词」的排除在文件名维度需要改判）。

3. 直链可用（只 HEAD、未取正文）：上述 4 个文件＋许以超那本全部 `HTTP 200 / application/pdf /
   accept-ranges: bytes`（支持 Range ⇒ 通用下载器可直接消费）；item 元数据只有 `identifier-access`，
   **无 `access-restricted-item`、无借阅字段** ⇒ 非控制借阅件。

4. **版权口径必须收紧**：IA 平台本身合规，但这批中文教材 item 是**用户上传的扫描件**，2003 年后中译本仍在
   版权期内——"公开可下载"≠"合法来源"。它与 `libgen_li` 的差别只在平台，不在内容版权状态。是否允许把
   IA 用户上传件纳入自动落盘＝新未决项 Q79-h，**不能因为直链好用就默认纳入**。

**sci-hub（用户点名项）判 Blocked**：两镜像停在 403 JS 挑战页，无浏览器条件下**既不能证实也不能证否**
「教材按书名/ISBN 能否命中」。恢复条件＝用 browser-use 或人工浏览器各试一次书名与 ISBN 查询；责任位置＝探索轮探针。

**OL 供 ISBN（Q79-f 收口）**：`search.json?q=Statistical Inference Casella&fields=…,isbn,…` 返回 3 条、
**3/3 带 isbn**（样例 `9788131503942`，并带 `ia` 键 `statisticalinfer0000case`）；中文书名两条查询各 0 条
⇒ **OL 可以替代 GB 供 ISBN**（英文原名路线成立；中文行仍必须先补 `original_title`，H-1 不变）。

**W-4 目标随之改向**：中文自动下载的第一候选不是外部新站，而是给 IA 加一跳
「全文命中 item → `metadata/<id>` 文件列表 → 文件名匹配 → `/download/` 直链」。现 provider 的 `resolve`
已经是「挑 item 内最大非 private PDF」，**缺的正是文件名匹配与 `format` 选择（`Text PDF` vs 扫描 `Image Container PDF`）**。
这属 `src/` 改造＋版权裁决（Q79-h），本轮仍不改码。

### W-4a 未下成书 × 三渠道实取清单与落盘验收（2026-10-20，用户指令「能拿的就下到数据根 tmp 让我判对错」）

口径：对象＝`qt_books` 中 `holding != owned` 的 9 本；渠道＝本轮锁定的三条 `internet_archive` / `open_library` /
`libgen_li`；判据不是「检得到书目」而是**按生产验收门 `accept_pdf` 拿得下、落得了盘**。
探针＝`tmp/q079/w4_availability.py`（零下载清单，只 HEAD）＋`tmp/q079/w4_download.py`（实取）；
证据＝`tmp/q079/w4_availability.txt`、`tmp/q079/w4_download.txt`；
落盘桶＝`QED_DATA_ROOT/tmp/qed-tracker/evaluation/QED-079/`（探索桶，不碰 `raw/`、不登记、不改 `src/`）。

| book_id | 登记书目 | internet_archive | open_library | libgen_li | 三渠道实取 |
| --- | --- | --- | --- | --- | --- |
| linearalgebra-b06 | 《线性代数习题集》zh | 生产检索词零候选；全文另路 12 item 无一文件名同时命中书名 | 零候选 | `metadata_only`×2（pid 138718424 / 143452430）| 拿不到 |
| mathanalysis-b02 | 《Calculus》 Vol.1 en | 文件名匹配 1 条，HEAD 200 / 16,793,901 B | 2 条全是 `*_encrypted.pdf` | `metadata_only`×2 | **可取（IA）→ 已落盘** |
| mathanalysis-b03 | 《Calculus》 Vol.2 en | 2 条候选文件名均不匹配（卷次定位尚未复探） | 同上加密件（其中一条 HEAD `ConnectError`） | `metadata_only`×2 | 拿不到 |
| ode-b01 | 《常微分方程与边值问题》zh | 零候选 | 零候选 | 零候选 | 拿不到 |
| ode-b02 | 《微分方程、动力系统与混沌导论》zh | 零候选 | 零候选 | `metadata_only`（同一 pid 138706125 返回两次） | 拿不到 |
| ode-b03 | 《Ordinary Differential Equations and Dynamical Systems》en | 2 条候选全是无关 item（静电学论著 / DTIC 报告） | `ProviderError`「IA 条目没有可公开下载的 PDF」（`provider_id` 为空） | `metadata_only`×2 | 三渠道拿不到（作者官网可取，见下） |
| ode-b04 | 《非线性动力学与混沌》zh | 零候选 | 零候选 | `metadata_only`×2（ed2k 链接自带「2017, 机械工业出版社」） | 拿不到 |
| ode-b05 | 《Schaum's Outline: 微分方程》zh | 零候选（全文另路 0 item） | 零候选 | 零候选 | 拿不到 |
| probability-b05 | 《Statistical Inference》en | 文件名匹配但实取 **HTTP 401**（控制借阅） | 2 条 `*_encrypted.pdf`（HEAD 200） | `metadata_only`×2 | 拿不到 |

**分档结论**：人工指引面 7/9（libgen 有书目与下载器链接），三渠道可自动落盘面 **1/9**；
5 本中文书在三渠道上**零自动可取**（IA/OL 连书目候选都是零返回，libgen 只给指引）。

**落盘验收（生产同口径 `accept_pdf` / `inspect_pdf`，全部通过）**：

| 文件（探索桶内） | 来源 | 页数 | 大小 | text_chars | sha256 | md5 一致性 |
| --- | --- | --- | --- | --- | --- | --- |
| `mathanalysis-b02__Tom_Apostol_-_Calculus_vol.1_…(1975).pdf` | IA 用户上传件 | 686 | 16,793,901 | 1,365,813 | `9d704770…6a929e27` | **实算 md5 与 IA 声明 md5 完全一致** |
| `ode-b03__Teschl_-_Ordinary_Differential_Equations_and_Dynamical_Systems.pdf` | 作者官网（非渠道） | 364 | 4,133,331 | 659,906 | `36243315…a5a9ffc36e` | 无 IA 声明可比 |
| `ode-b03__Teschl_-_常微分方程与动力系统（中文翻译版）.pdf` | 作者官网（非渠道） | 246 | 6,769,308 | 312,518 | `3fb3f501…155a5062c1` | 无 IA 声明可比 |

首页文本自证：Apostol 件首页 = 「Tom M. Apostol CALCULUS VOLUME 1 One-Variable Calculus, with an Introduction to
Linear Algebra SECOND EDITION … John Wiley & Sons」→ **书名与 `part=Vol.1` 位次都对**；
Teschl 英文件首页自述是 AMS 授权流传的 preliminary version；中文件首页 = 「常微分方程与动力系统 （奥）Gerald Teschl 著
金成桴 译 机械工业出版社」→ **正是 ode-b03 的中译本，且文本层完整**。

**判读（五条，均需主链合入轮承接）**：

1. **IA 的真实可用面 ＝ 条目内「非加密、非借阅」的公开 PDF**，且必须两道门槛：`*_encrypted.pdf` 会被
   `accept_pdf` 判「PDF 已加密」拒绝；metadata 里列出的普通文件名也可能 **HEAD/GET 401**
   （`statisticalinfer0000case.pdf` 就是「metadata 可见、下载被拒」）⇒ 文件级一跳必须带 HEAD 或 401 兜底，
   不能只看 `files[]` 有 PDF 就判可下。
2. **OL 在文件维度没有独立货**：它的 `resolve` 只是把 IA 的加密副本当直链返回；OL 的价值是书目与 ISBN 键
   （与 W-3 的 Q79-f 收口一致）。
3. **libgen 对中文书是「唯一覆盖但有指引无直链」**：5 本中文书全部 `metadata_only`，给的是 magnet/ed2k/IPFS 网关
   链接，`resolve` 无 HTTP 文件直链——与代码里「发现专用来源」的定位一致。IPFS 网关链接理论上可 HTTP 取，
   但属版权敏感来源，自动落盘需 Q79-a 裁决，本轮未取。
4. **中文可取性的正例来自作者官网，不来自三条渠道**：Teschl 在维也纳大学个人页自持英文版与机工中译本 PDF，
   两个都直接通过生产验收。这说明「作者/出版社官网自存档」是一条真实存在、且版权状态明显优于影子书库的中文路，
   但它需要逐本人工盘点、成体系性未知 ⇒ 新未决项 Q79-j。
5. **md5 闭环可用**：IA metadata 的 `md5` 与实算 md5 一致，QED-050 留 md5 的设计能直接当落盘后完整性门槛（也印证 Q79-g 的指纹思路）。

### W-5 登记式路径实测：GitHub 上传仓库 + 作者/出版社官网（2026-10-20，用户裁决「选登记式，渠道可以多样，以找到找准为目标」）

探针＝`tmp/q079/w5_github.py`（类别词 × 仓库搜索）、`w5_github2.py`（逐本书名 × 仓库搜索，**中途被一次
`SSL UNEXPECTED_EOF` 打断，未复跑，结论不依赖它**）、`w5_github3.py`（点名仓库文件名扫描）、
`w5_github4.py`（全基准集 × 仓库覆盖度）、`w5_official.py`（官网/作者页直链）；
证据＝同名 `.txt`。全程零正文下载、零登记、不碰数据根、TLS 校验未关。

1. **「仓库搜索」形态判废**：GitHub 的 repository search 只匹配库名/描述/README，10 条类别词查询里
   `数学分析 教材 pdf`/`常微分方程 教材 pdf`/`微积分 教程 pdf`/`中译本 数学 书籍`/`Apostol Calculus pdf`
   **total_count=0**，命中的是无关政治仓库（噪音）。⇒ 按检索词去 GitHub「搜书」这条路不成立，
   成立的是**先知道仓库、再扫文件名**。
2. **登记式的真形态＝整库丛书**。`apachecn/huazhang-math-book`（636★，74 个 PDF，华章数学译丛）一个仓库
   就覆盖基准集 **6/26 本**，且 raw 直链全部 `HEAD 200` + 真实体量 12.5–28 MB（**非 git-lfs 指针**）：
   `11-线性代数及其应用原书第3版.pdf`、`24-微积分及其应用原书第8版.pdf`、`01-数学分析原理第三版.pdf`、
   `37-高等微积分原书第2版.pdf`、`13-微分方程与边界值问题原书第五版.pdf`、`22-概率论基础教程原书第6版.pdf`。
   对比：`TapXWorld/ChinaTextbook`（83k★、1905 个 PDF）对本基准集 **0 命中**（它是 K12 教科书为主），
   `ailyanlu1/math-1`、`xitongsys/ML`、`Dujltqzv/Some-Many-Books` 各 0 命中。
   ⇒ **覆盖度取决于「这本中文丛书是否有人整库上传」，与书的学科无关**；命中率必须逐丛书量，不能外推。
3. **「找准」在这一路是新难点，实证两处**：① 9 本未下成的书里 GitHub 只命中 `ode-b01`，但仓库是
   「原书第 5 版」而登记行是「机械工业出版社 第 11 版 2019」→ **找到了但不准**（**此判定已被同日用户改判
   取代：版次不符不构成拒绝理由，见下节 W-5g**）；
   ② 弱匹配出现误配（`mathanalysis-b17《数学分析原理（英文版）习题完整答案》` 撞上 `01-数学分析原理第三版.pdf`）
   → 纯文件名包含式判定不可靠，**登记条目必须自带版次/印次指纹**（与 H-3、Q79-g 同一根问题）。
4. **作者/出版社官网判「零星线索，不成立渠道」**：`ode-b03` 作者页 `.../ftp/book-ode/` 目录里只有 3 个 PDF
   （`ode.pdf` 4,133,331 B、`Teschl_ODE_DS_Chinese.pdf` 6,769,308 B、`errata.pdf`）→ **一个作者页只贡献 1~2 本**；
   `book-pde/` 存在但 0 个 PDF，`book-spectral/`、`book-scattering/` 404。9 本里官网命中 1 本（≈1/9）。
   另实测到**大学课程页托管扫描**：`pages.stat.wisc.edu/~shao/stat610/Casella_Berger_Statistical_Inference.pdf`
   `HEAD=(200, 9,329,390, application/pdf)` → 对 `probability-b05` 是可用直链，但**托管人是任课教师不是作者**，
   授权状态与 IA 用户上传件同级。
5. **版权归档必须扩容**：GitHub 整库上传的中文丛书（华章、俄罗斯教材选译、ChinaTextbook）与 IA 用户上传件
   是**同一版权类**（在版权期出版物的第三方扫描），W-3 的 Q79-h 判据原来只写了 IA，现应改写为
   「用户上传的在版权期扫描件」这一类，覆盖 IA / GitHub 仓库 / 大学课程页三种托管面。
6. **登记条目落地形态待定（新未决项 Q79-k）**：已实测可登记的直链形态有三类（IA 合集内文件、
   GitHub raw 路径、作者/课程页 PDF），字段需求＝书名/卷次指纹/体量/md5 或 sha256/来源页 URL/授权状态标注。
   写在哪（`qt_sources` 人工指引行？新表？知识 JSON 键？）属主链合入轮设计，本轮只出材料。

### W-5g 用户改判版次口径后的覆盖度重算（2026-10-20，探针 `tmp/q079/w5_github5.py` → `w5_github5.txt`）

用户改判：**版次/年份不是硬约束（无对应版次可接受其它版），硬约束改为书名 + 作者 + 语言**；据此确认
「可达且比较丰富的 GitHub 上传仓库可登记、在库内检索、后续经新链路下载」，官网面按登记线索处理。
新判据把基准集 26 本 × 已点名 10 个仓库重扫一遍（判定：书名钥匙命中 **且** 文件名推语言 == 书行 `language`；
版次只记录不拒绝；作者单列一栏）。全程零正文下载、零登记、不碰数据根、TLS 校验未关。

1. **覆盖度不变但唯一候选由「不准」变「可用」**：新判据仍是基准集 **6/26 本**、未下成的 9 本里 **1 本**
   （`ode-b01`）。原因是基准集里唯一「书名对上但版次不符」的候选就是 ode-b01（仓库 `13-微分方程与边界值问题原书第五版.pdf`
   vs 书行机械工业第 11 版 2019）——它在旧口径下被上一条判为「找到了但不准」，在新口径下**可用**：
   文件名层能对的是书名（且**只靠别名表**对上：`常微分方程与边值问题` ↔ `微分方程与边界值问题`）与语言 zh，
   作者 Boyce & DiPrima 不在文件名里，**须下载后按内容核验**（见下第 3 条）。
   ⇒ 改判的收益不是「搜到更多书」，而是**把替代版从拒绝变成登记**，所以必须给「实际版次 ≠ 书行版次」留指纹。
2. **同书多版成为常态，需要选版策略**：新判据下命中 **9 行 / 6 本**，其中 `linearalgebra-b01` 一个书行
   对上库内 **3 个版次**（`11-…原书第3版` 27,959,697 B、`61-…原书第4版` 22,148,240 B、`64-…原书第五版` 37,914,772 B，
   HEAD 全 200），`probability-b02` 对上 **2 个版次**（`22-…原书第6版`、`51-…原书第九版`）。
   ⇒ 登记式检索必然返回多候选，**选版规则要写进设计**（建议：优先与书行版次一致，否则取可得的最新版次，
   并把实际版次记入登记条目），不能靠人工临场挑。
3. **作者这一维文件名基本判不了 → 必须内容级核验**：9 条命中行里 **9/9 的作者姓氏都不在文件名**
   （华章丛书的命名是「编号-书名原书第X版」）。所以「书名 + 作者 + 语言」三条硬约束里，文件名层只能保证书名，
   作者与语言都得**下载后用首页/版权页文本核验**。现成件表面够用（`first_pages_text` + `verify_content`），
   但 `verify_content` 现在只比书名，**不含作者与语言维度** → 新未决项 Q79-m。
   **（本条的「够用」已被下条 W-5h 实测限定：华章丛书件是纯扫描件、无文本层，文本层核验对其完全失效。）**
   反例也实测到：`ailyanlu1/math-1` 的 `《纯数学教程》[1].(英国)Hardy.扫描版.pdf` 是中文题名、内容语言不可判，
   `ChinaTextbook` 的 `[离散数学及其应用（英文第六版）].Discrete.Mathematics.a…` 题名同时含中英 →
   **文件名推语言只能当候选筛，不能当硬约束终判**。（旧口径下 `mathanalysis-b17` 撞 `01-数学分析原理第三版.pdf`
   的弱匹配在新判据下不再出现，因为新判据取消了弱匹配层。）
4. **规模化卡在两处数据与一处配额，都不属判据问题**：
   ① 唯一新增覆盖 `ode-b01` **完全依赖我手写的别名表**（`常微分方程与边值问题` ↔ `微分方程与边界值问题`），
   而基准集 26 本的 `original_title` **全为 None**（W-0 已证）→ 书名硬约束要规模化成立，必须先补
   原书名数据面（W-2 排队项，本轮给出硬收益证据）；
   ② 本轮 10 个库里 **4 个 `HTTP 403`** 未真正扫到（`wx-chevalier/Mathematics-Notes`、`undefinedXD/RenJiaoMathPDF`、
   `LYUGUISONG/Textbooks`、`xiaopangF/MathRAG`），归因经 `/rate_limit` 实测为**匿名 core 配额耗尽**
   （`limit=60 used=60 remaining=0`，出口 IP `85.237.206.114`）——**不是库不可达**。
   `search` 配额另有 10/分。⇒ 登记式检索规模化需要 GitHub token（同时解锁 code search，见 Q79-l）；
   这 4 库的「0 命中」只能引用 W-5c 那轮成功扫描的结果，本轮不作新增证据。

#### W-5h 新口径唯一新增可取件的实落与「内容级核验」可行性（2026-10-20，探针 `w5_github6.py` → `w5_github6.txt`）

按用户口径 6/7 与既有授权（能拿的落到探索桶供目检），实落新判据下**唯一新增的可取件** `ode-b01`
的替代版：`apachecn/huazhang-math-book/13-微分方程与边界值问题原书第五版.pdf`
→ 数据根探索桶 `tmp/qed-tracker/evaluation/QED-079/`，文件名
`ode-b01__Boyce-DiPrima 微分方程与边界值问题（原书第五版，替代书行第11版）.pdf`。
机器验收：**`accept_pdf` accepted=True，590 页 / 23,079,522 B**（raw 声明体量一致），
`sha256=3fa6f6a300c422b2028846c390fa94293049f44d3867029887ff5d33f35ecfee`、`md5=c8abcb5fa349a7b990c827d0be0f9972`；
**`text_chars=0`**。

1. **决定性发现：华章丛书件是纯扫描件，现成内容核验对其完全失效**。`verify_content` 对**两个不同题名**
   （书行「常微分方程与边值问题」与文件名「微分方程与边界值问题」）**都返回 `passed=True score=1.00`**，
   因为它按设计「首页无文本层即跳过放行」（`downloader.py:162`）。前 12 页文本层提取 **0 字** →
   语言 CJK 占比 0.00、作者 token 零命中、版次正则零命中、书名 token 零命中。
   ⇒ **扫描件上「拿错书」目前没有任何自动抵抗**：书名/作者/语言三维核验在 GitHub 面**不能只靠文本层**。
2. **与 W-4a 落盘件形成对照，核验策略必须按有无文本层分支**：Apostol（IA 用户上传，`text_chars=1,365,813`）
   与 Teschl 中英两件（作者官网，文本层完整）都能走文本核验；GitHub 丛书件走不通。⇒ Q79-m 收窄为
   **两条可组合的路**：① 只把「登记表自带的文件名指纹（编号-书名-版次）+ 人工目检」当 GitHub 面的准入门，
   自动核验降级为「页数/体量/md5 指纹一致」；② 要自动化就必须引入 **OCR 或图像指纹**（新成本，属主链合入轮
   设计，且要先量 OCR 件对中文扫描教材的准确率，不能凭印象上）。
3. **口径 6 的净收益已实证落地**：`ode-b01` 在旧口径下被拒（版次不符），新口径下**确实拿到了一本
   590 页、通过机器验收的中译本**。代价是**替代版只能靠登记指纹自证**，所以实际版次必须写进登记条目
   （本件文件名已带「原书第五版，替代书行第 11 版」）。
   **待用户目检**：这本是否是所需的 Boyce & DiPrima 中译本、以及替代版次是否接受。

### W-4b libgen 人工指引三要素完备度 + HTTP 直链可行性（2026-10-20，探针 `w4b_libgen_guide.py`、`w4b_ipfs_probe.py` → 同名 `.txt`）

第二段门槛（W-4）的收尾格：libgen_li 是 `metadata_only`，它对用户的价值不在能否自动落盘，而在**指引本身够不够格**。
对象＝9 本未下成的书，检索词用生产规则集 `_hardcoded_queries`，走生产适配器 `search + resolve`，
再对页面里所有 href 做形态归类和可达性探测（只 HEAD / Range 首字节）。零正文下载、零登记、不写数据根。

1. **三要素完备度＝7/9 齐，且质量高于预期**（7 本命中的每一条都同时给出：来源页 `edition.php?id=`、
   ≥1 个可执行下载方案、**ed2k 串里解出的完整预期文件名 + 精确字节 + md5**）。例：
   `linearalgebra-b06`（id 138718424）→ 文件名
   `线性代数习题集{И·B·普罗斯库烈柯夫; 周晓钟}(1981, 人民教育出版社){138718424}.pdf`、ed2k 5,683,375 B、
   md5 `cac41334083bb4a041ff169f057ffe24`。零候选 2 本：`ode-b01`（GitHub 面已由 W-5h 补上）、
   `ode-b05`（Schaum's 中译，三渠道 + libgen 全无货）。
   ⇒ **Q79-a 的裁决材料现在齐了**：「发现 + 人工指引」这条路对 libgen 是**成立的、且是指引形态里最完整的一种**，
   可执行性只取决于用户本机是否有 BT/ed2k 客户端或自建 IPFS 节点（属人工侧，按机器侧口径交还用户）。
2. **Q79-a 关键实证：影子书库确实挂着 HTTP 形态的文件链接，但四类全部不可自动取**（W-4b 抓 href 时发现的，
   生产适配器只挑 magnet/ed2k/IPFS 所以过去没看到）。逐条探测结果：
   | 形态 | 实测 | 判读 |
   | --- | --- | --- |
   | `cloudflare-ipfs.com/ipfs/<CID>` | `ConnectError: [SSL: UNEXPECTED_EOF_WHILE_READING]`（7/7 一致） | TLS 在域名侧中断，取不到 |
   | `gateway.ipfs.io/ipfs/<CID>` | `HEAD 429`；复测 `Range` GET → **`403` + Cloudflare「Just a moment…」挑战页**（两次一致，非瞬时限流） | 公共网关已上浏览器挑战；**不绕过** |
   | `gateway.pinata.cloud/ipfs/<CID>` | `404`×5 / `403`×2 | 该 CID 未 pin 到此服务/需账户 |
   | `http://<…>.onion/LG/…/<md5>/<文件名>.pdf` | 代理返回 `502`（本机无 TOR） | 需 TOR，不属可自动面 |
   ⇒ **既有边界维持不变**：libgen 无可用 HTTP 直链，只作发现 + 人工指引；`annas_archive`/`zlib` 保持退役（Q79-b 不改）。
   同时给出一条**修正**：不能再说「libgen 只有 torrent/ed2k/IPFS 方案」——页面里那批 https 网关链接是它自己挂的，
   只是网关侧已不可自动取，措辞要在 `design/download-pipeline.md` 收口时改准。
3. **Size 列不可作校验，指纹只能取 ed2k 字节 + md5**：适配器 `size_bytes` 全是 2 的幂
   （5,242,880＝5 MiB 等），因为它解析的是表格 Size 列的「N MB」取整值；同一条的 ed2k 精确字节是
   5,683,375 B（**差 8%**）。⇒ 登记与复验一律取 ed2k 声明字节 + md5，`size_bytes` 只作粗筛。
   这同时是 Q79-g 的一条实证：**同一来源内部就有两套体量口径**，指纹字段必须写明取自哪一层。
4. **探针自纠 + 一条省工结论**：本探针最初把候选语言标成「★不符（口径 6 硬约束拒）」**7/7 全中**，
   实为**我的脚本用裸字符串比 `Chinese` vs `zh`**；生产链早有归一 `_language()`（`src/qed_tracker/matching.py:36`）
   且在取书链作硬过滤（`src/qed_tracker/application/book_fetch.py:150`）。
   按 `_language` 归一后**7/7 语言全部相符**。⇒ 两条结论：① 口径 6 的「语言硬约束」**生产侧已实现，归并时不必新建**；
   ② 但 `src/qed_tracker/matching.py:64-74` 目前**把「版次不匹配」计入 `strict` 的 reasons**，
   而 `strict` 正是「冻结目录自动下载必须严格匹配」那条 AGENTS.md 边界的落码处 →
   **口径 6 若要落码，等于改「严格匹配」的定义（三维而非四维）**，属 `design/` 大变更 + 边界措辞同步，本轮不动码。
5. **两条新的成品性/选版问题**（并进 Q79-m，不单开 ID）：
   ① `mathanalysis-b03`（Vol.2）命中的候选是 **`Calculus, Volume 1`**——我的选择逻辑只比书名、卷次没参与，
   生产侧 `_hardcoded_queries` 的第 4 条词才带卷名，这复现了 H-3 且说明**卷次必须进候选选择而不是只进检索词**；
   ② `ode-b03` 命中 libgen 的是 **`(draft)` 版**（349 页）而作者官网是 GSM 140 正式版（364 页，已落盘）→
   与「样章不得登记为教材成品」同族，需要一条**草稿/预印本/样章不得当成品**的显式判据。


## 未决项（Q79-a ~ Q79-m，由用户在评审时给结论）

| # | 事项 | 我的建议 |
| --- | --- | --- |
| Q79-a | **已实测收口，无需再裁**（W-4b）：原问是「影子书库若实测确有可用 HTTP 直链，是否允许接入通用下载器」。W-4b 把 libgen 页面里全部 HTTP 形态链接逐条探测：`cloudflare-ipfs.com` TLS 中断、`gateway.ipfs.io` 429 且复测为 Cloudflare 浏览器挑战 403（不绕过）、`gateway.pinata.cloud` 404/403、`.onion` 需 TOR → **条件不成立，无可用 HTTP 直链** | 既有边界「版权敏感来源默认不纳入自动下载」原样维持；本条的产出改判为**指引质量评估**：7/9 本三要素齐（来源页 + 方案 + 预期文件名/精确字节/md5），是现存指引形态里最完整的一种 |
| Q79-b | `annas_archive` 是否从 `RETIRED_PROVIDERS` 解禁为「发现专用」 | 建议先出 W-3/W-4 证据再单独裁决，本轮不解禁 |
| Q79-c | 检索词是否引入 ISBN：需要给 `qt_books` 加 ISBN 列（私有表加列走红线流程）并在知识 JSON 补键 | 建议由 W-2 的 H-2 实测结果决定是否值得动 schema |
| Q79-d | 中文版书行（Apostol 中译等）缺失时是否补登 `qt_books` 行 | 建议探索轮不补，补登属知识录入链，另轮处理 |
| Q79-e | 实验执行窗口：W-1~W-5 需真实公网与代理在线，由谁在何环境执行 | 建议我驱动探针并逐轮汇报，环境侧（代理/网络）问题按机器侧交还用户 |
| Q79-f | **已裁决并收口**：GB 从默认渠道禁用（根因见「渠道现状与裁决」节，非我方配额）。遗留子问题「ISBN 钥匙由谁供」W-3 已实测：OL `search.json` 的 `isbn` 字段 3/3 命中带 ISBN（样例 `9788131503942`）→ **ISBN 钥匙可由 OL 承担，无需为 GB 配 key** | 建议主链合入轮把 ISBN 取键改为 OL；「为 GB 配 API key」不再需要，除非要 GB 的 `intitle:` 形态（H-7） |
| Q79-g | 本地生效库为 `qed_test` 而 `qt_books.sha256` 全 null（sha8 只在文件名与 `qt_sources.note`）：版次指纹要不要走「resolve 取 md5 ↔ 已导入文件算 md5」，以及内容身份三列是否单列一轮回填 | 建议本轮只用页数指纹；sha 回填属数据修复，另立 REQ 走 D 类操作 |
| Q79-h | **W-3 新暴露的核心裁决**：IA 上有中文教材（菲赫金哥尔茨三卷分卷成文件、直链 200、支持 Range、非控制借阅），但这批 item 是**用户上传的在版权期扫描件**（collection `booksbylanguage_chinese`）。平台合规 ≠ 内容合规——是否允许这类 item 进自动落盘？若允许，判据是什么（只认公版/`collection` 白名单/作者授权标记/逐本人工确认） | 建议维持「版权敏感内容不自动落盘」这条既有边界：先只做**发现＋人工指引**（给出 item 与文件名直链），自动下载只开放给能证明公版或授权的 item；判据需你定 |
| Q79-i | 中文官方平台（高教社选书/ebook、科学文库、人教社）门户可达但全文不可直取；科学出版社还卡在 TLS 证书校验失败（**未为此关校验**）。要继续摸这三条官方路，需要浏览器级探测（browser-use）还是直接判「官方平台只作书目与购买线索、不作全文来源」收口？ | 建议判后者：官方平台是选书/购买面，整书 PDF 不在其上；官方路只保留「书目与版次确认」价值 |
| Q79-j | **W-4a 新暴露**：三条渠道对 5 本中文书零自动可取，但作者官网自存档实测能拿到中译本且通过生产验收（Teschl 机工中译本 246 页、文本层完整）。是否把「作者/出版社官网直链」立为第 4 条渠道？立之前需要先做逐书手工盘点（W-5 前置），量出「基准集 26 本里有多少本存在官网自存档」 | 建议先盘点再判：若命中率 < 1/4 就只作为**人工指引补充线索**（写在 `qt_sources` 指引里），不建渠道；命中率可观才值得做「白名单官网 provider」。**W-5g 已给数：官网形态 ≈1/9、单作者页只贡献 1~2 本 → 按建议判「不立渠道，只作登记线索」** |
| Q79-k | **W-5 新暴露（登记式的落点）**：已实测到三类可登记直链（IA 合集内文件、GitHub raw 路径、作者/大学课程页 PDF），字段需求＝书名 + 卷次/版次指纹 + 体量 + md5/sha256 + 来源页 URL + 授权状态。登记条目写在哪：复用 `qt_sources` 的人工指引行（`channel='manual'`＋note）、还是新开一张「书→直链候选」表、还是落知识 JSON 键？ | 建议复用 `qt_sources` 人工指引行（不动 schema、不新增岛式 JSON 文件，符合 ADR 0018），版次指纹写进 `note`；具体形态属主链合入轮设计，请先只裁「复用 vs 新表」 |
| Q79-h（判据扩容） | 原条只写了 IA。W-5 证明 GitHub 整库上传丛书（华章 74 本、俄罗斯教材选译、ChinaTextbook 1905 件）与大学课程页托管扫描**同属「第三方上传的在版权期扫描件」**，判据应一次覆盖 IA / GitHub / 课程页三个托管面，而不是逐面重裁 | 建议按类裁：用户上传在版权期扫描＝只发现＋人工指引不落自动下载；作者本人或出版社明确授权（如 Teschl 页、OpenStax）＝可自动落盘。**2026-10-20 用户已对 GitHub 面部分改判**：「可以登记可达且比较丰富的 GitHub 上传仓库，然后我们在这些地方检索…后续可以通过新的链路去下载」→ GitHub 上传仓库按**可登记、可检索、后续经新链路自动下载**处理，原建议中「GitHub 面只作人工指引」不再成立。**仍需裁**：IA 用户上传件与大学 `.edu` 课程页托管这两面是否与 GitHub 同等对待（三者同属一类），以及登记行是否要带授权状态标注字段（建议统一：三类同等，登记行必带 `授权状态=第三方上传` 的留痕，避免被误读成官方渠道） |
| Q79-l | **W-5g 新暴露（登记式的接入形态）**：GitHub 面成立的是「先登记仓库、再在库内检索」，不是渠道检索。接入形态要裁：① 新开一个 `github_repo` provider（读登记表里的仓库清单 → 扫文件树 → 出 `Candidate` 直链），还是只把仓库清单当**人工指引素材**、不进 `DEFAULT_SOURCES`；② 仓库登记表放哪（`qt_sources` 指引行 / 配置常量 / 知识 JSON）；③ 是否要 GitHub token——**匿名 core 60/小时实测已打满并导致 4/10 库这轮没扫到**，token 同时解锁 code search（能按书名跨全 GitHub 检索，是本轮判废的「仓库搜索」的唯一替代强形态） | 建议按「provider 化 + 登记表入 `qt_sources`、token 由用户配」走：登记面已经证明只有 1 库真有货，规模化的瓶颈是**发现新库**，而发现新库正需要 code search ⇒ token 是这一路的必要投入，不是可选优化 |
| Q79-m | **W-5g/W-5h 新暴露（「找准」的核验落点）**：新判据下三维硬约束里，文件名层只能判书名（9/9 命中行的作者名都不在文件名，语言也有「中文题名的英文扫描件」「中英双题名」两类不可判形态）⇒ 三维必须下载后按内容核验。**但 W-5h 实测推翻了「用文本层核验」这条建议的适用面**：华章丛书件是纯扫描件（`text_chars=0`，前 12 页提取 0 字），现成件 `verify_content` 因「首页无文本层即放行」对两个不同题名都返回 `passed=True score=1.00` → 扫描件上拿错书目前零自动抵抗。另需定**选版规则**：同书多版实测常态（`linearalgebra-b01` 对上 3 版、`probability-b02` 2 版）。**W-4b 再补两条**：卷次必须进**候选选择层**（`mathanalysis-b03` Vol.2 实测拿到的是 `Calculus, Volume 1`——卷次只进检索词不够）；以及**成品性**要判（`ode-b03` 在 libgen 命中的是 `(draft)` 版 349 页，而作者官网正式版 364 页已落盘） | 建议**按有无文本层分支**，不要假设文本层存在：① 有文本层（IA 文本件、作者官网件）→ 扩 `verify_content` 为三维（书名/作者姓氏/语言 CJK 占比）；② 无文本层（GitHub 扫描丛书）→ 准入门降为「登记表文件名指纹 + 页数/体量/md5 指纹一致 + 人工目检」，**要自动化只能引入 OCR 或图像指纹**（新成本，中文扫描教材 OCR 准确率需先实测，属主链合入轮）；③ 选版规则：与书行版次一致优先，否则取可得的最新版次，实际版次必须写进登记与文件名（版次降级 ≠ 版次失踪——下游 Axiom-Flow 的页码/习题编号随版次漂移）；④ 卷次/分册进选择层（不进只做检索词）；⑤ 成品性判据：题名含 draft/预印本/样章/习题答案者不得登记为教材成品 |

## 渠道集结论（2026-10-20 本轮收口判断，含对用户表述的实测修正）

用户提问是「大部分书籍都可以下载成功，是否可以判断不再需要额外渠道、靠现有三种方式就够了」。
**按实测，前半句不成立、后半句部分成立**，因此本节的结论是「**渠道集冻结**」而不是「渠道集已足够」。

### 未下成的 9 本，当前真实归属（逐本，按已有实测证据）

| 书 | 语言 | 自动可落盘面 | 人工指引面 | 现在的状态 |
| --- | --- | --- | --- | --- |
| mathanalysis-b02 Apostol Calculus Vol.1 | en | **internet_archive**（用户上传件） | libgen 另有 PROPER 版 | ✅ 已落盘过生产门（686 页 / 16.8 MB，md5 与 IA 声明一致） |
| ode-b03 Teschl ODE and Dynamical Systems | en | **作者官网**（登记面） | libgen 只有 `(draft)` 版 | ✅ 已落盘（364 页 / 4.1 MB；同页另取到机工中译件） |
| ode-b01 Boyce 常微分方程与边值问题 中译 | zh | **GitHub 登记面**（华章丛书，第五版替代第 11 版） | libgen 零候选 | ⏳ 已落盘待目检（W-5h，纯扫描无文本层） |
| probability-b05 Casella-Berger Statistical Inference | en | `.edu` 课程页 HEAD 200（**尚未实取**） | libgen 2024 CRC 版三要素齐 | ⚠ 可达未取；三渠道本身取不到（IA 借阅件 401） |
| linearalgebra-b06 普罗斯库烈柯夫 线性代数习题集（1981） | zh | ❌ 无 | libgen 三要素齐（含 md5） | ⚠ 只能人工下载 |
| ode-b02 Hirsch 微分方程、动力系统与混沌导论 中译 | zh | ❌ 无 | libgen 三要素齐（图灵丛书 2008） | ⚠ 只能人工下载 |
| ode-b04 Strogatz 非线性动力学与混沌 中译 | zh | ❌ 无 | libgen 三要素齐（机工 2017） | ⚠ 只能人工下载 |
| mathanalysis-b03 Apostol Calculus Vol.2 | en | ❌ 未解（IA 侧 Vol.2 未复探） | libgen 给的是 **Vol.1**（错卷） | ❌ 卷次定位缺口，H-3 未解 |
| ode-b05 Schaum's Outline 微分方程 中译 | zh | ❌ 无 | ❌ 四渠道零候选 | ❌ 目前全网无货，只剩影子书库其他镜像或购买 |

> 2026-10-23 QED-079-A S-1 更正注记（加注不改史）：上表 `mathanalysis-b03` 行「libgen 给的是 **Vol.1**（错卷）」
> 只描述 W-4b 探针的**取值结果**，不是渠道结论——该轮探针「取首个语言相符候选」而未做卷次判定。
> S-1 补上卷次判定后在同一结果集取到**真 Vol.2**（`edition.php?id=138341856`，md5 `cf49d3a1e5ef9199db30e87987660343`、
> ed2k 精确字节 50,139,897），与 W-1 命中矩阵「位次1 给 V1，真 V2 在位次2」一致。
> 该行的缺口性质应读作「**卷次取值纪律缺口**（判据已在 S-1 修正）」，而非 libgen 无货；其余四本的人工指引三要素
> 经 S-1 复测仍齐，`ode-b05` 仍零候选（唯一返回全是英文版 Easy Outline，被口径 6 语言硬约束拒）。

**汇总（基准集 26 本）**：W-0 时 17 本已持有；本轮新增实物 3 本 → **20/26 有实物**；若 `.edu` 那一件实取成功则 21/26。
未下成的 9 本里：**自动可落盘 3 本（3/9）**、**可达未取 1 本**、**只有人工指引 3 本**、**缺口 2 本**（错卷 1 + 无货 1）。
**5 本中文书里自动面只覆盖 1 本，且那一本来自 GitHub 登记面而不是三渠道**；三渠道对 9 本的自动可取数是 **1 本**。

### 判读

1. **「靠现有三种方式就够了」不成立**：三渠道的自动可取数是 1/9，中文书 0/5。若只保三渠道，本轮实物进度停在 18/26。
2. **「不需要再找其他额外渠道」成立，但理由是瓶颈不在「找站」**：剩余 5 本的缺口分成三类，都不是换一个新站能解的——
   ① 中译本书目在自动渠道**结构性零覆盖**（出版方从未向这些平台供货，换站只是重复发现同一批货）；
   ② **卷次定位**是数据与规则问题（`original_title` 全空 + 卷次只进检索词不进选择层）；
   ③ `ode-b05` 类是**全网无货**，只能走影子书库镜像（版权档未放开）或购买。
   ⇒ 建议采纳**口径 8：渠道集冻结**——不再主动探测新站，工作重心转入 ① 登记面结构化（Q79-k/Q79-l）、
   ② 卷次与书目数据补齐（W-2、Q79-d）、③ 人工指引可执行化（libgen 三要素已齐，只差投递形态）。
3. **本轮已实测出的可用面清单（冻结后的全部）**：`internet_archive`（文件级一跳后）＋ `open_library`（只当 ISBN/元数据，
   文件维度是 IA 的影子）＋ `libgen_li`（发现 + 人工指引，7/9 三要素齐）＋ **GitHub 丛书登记面**（1 库真到货）
   ＋ **作者官网/课程页登记线索**（零星，≈1/9，不立渠道）。

### 这条结论不能关闭 QED-079

成功标准 #2（检索词实验 B：人工手写变体对照 + **规则集 v2 草案**）与 #4（回填 QED-054 来源评估矩阵 +
主链合入清单）**仍未交付**；`probability-b05` 的实取、`ode-b01` 的目检也未收。渠道集结论只结束「找新渠道」这件事，
不结束本轮——所以 todo 行的 `QED-079` 状态按事实源同步为**进行中**，不转完成。

## 范围与非目标

- **不改 `src/`**：不新增/修改 provider、不改 `_hardcoded_queries`、不改预筛阈值、不动 `QED_SOURCES` 与配置默认值。
  （**已登记例外**：2026-10-20 用户「开始执行」裁决，`DEFAULT_SOURCES` 摘除 `google_books` 一项落码，其余默认值不动。）
- **不改契约文档**：`design/download-pipeline.md` 与 `architecture/` 本轮只读；W-6 认为应改的，登记为下一轮工作项。
- **不动数据库、不碰 `raw/`**：零建表、零加列、零写行；数据根 `raw/` 零读写，实测下载件只落
  `QED_DATA_ROOT/tmp/qed-tracker/evaluation/QED-079/` 并在任务结束清理。
- **不启用 LLM**：不接 8900 网关、不产生 `qed_llm_calls`（口径 2）。
- 不做绕过反爬/登录/DRM 的取数；不把「样章」当成品教材。
- QED-069 的统计口径落地与基线回填、REQ-020② 回执仍归 QED-069，本计划只供输入。

## 前置条件

1. 本计划经用户评审通过（含 Q79-a~e 中至少 a/e 两项结论）。
2. `QED_PROXY` / 网络连通性可用（W-3 起必需）；`qed_env` 环境可用（本地环境标准）。
3. 对象集核对可读的 8901/DB 或知识 JSON（W-0）。
4. 未满足条件 2 时，W-0/W-1/W-2 的规则侧取证可先做，涉及公网的项标注 Blocked 并声明恢复条件。

## 验证与验收

- 每完成一个工作项：在本计划「执行记录」补一行（日期 + 做了什么 + 证据落点），不把过程写进 todo。
- 阶段验收：W-1/W-2 收口＝规则集 v2 草案经用户评审；W-3/W-4 收口＝来源评估矩阵回填完成；W-5 收口＝接入材料经用户裁决。
- 门禁：文档变更运行 `tests/test_documentation.py`，收口轮运行完整门禁（全量 pytest + ruff + CLI 冒烟 + `git diff --check`）。
- 红线自查：`git status` 确认无 `src/` 改动；开发临时件只在仓库 `tmp/q079/`；数据根只写
  `tmp/qed-tracker/evaluation/QED-079/` 子桶，`raw/` 与 `parsed/` 零读写、无新增顶层目录。

## 回滚

本任务无代码改动，回滚＝删除本计划文件与 todo/index 两处登记、还原 `tests/test_documentation.py` 白名单一行；
仓库 `tmp/q079/` 内探针与输出属开发临时件，直接清理；数据根探索子桶 `tmp/qed-tracker/evaluation/QED-079/`
随轮删除（删除动作本身只在探索子桶内进行，不触及 `raw/`/`parsed/`）。

## 关闭与归档

关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定：本计划承载的实测矩阵与
规则集 v2 若已回填进 QED-054 矩阵并被下一轮计划承接，可判 Delete；若仍具独立查阅价值（证据索引），默认 Retain
归档至 `docs/history/baselines/`。收敛出的主链改造由**新任务**承接，不在本行改口径。

## 执行记录

- 2026-10-18：计划创建（W-0 起，未开始执行）。用户裁决口径 1~4 落定：独立成 QED-079、本轮不用模型、
  下载途径走三段门槛、成果收敛后再合主链路。
- 2026-10-18：仓库 `tmp/` 按用户裁决「直接全部删除」清扫完毕（124 个文件、约 1.99 MB，gitignore 内无 Git
  锚点、不可恢复已确认）；例外保留用户手写 `tmp/高等数学探索-输入.txt`（探索发起文档，属用户资产）。
- 2026-10-18：用户裁决口径 5「分层落位」落定并写入本计划（成功标准 5、探针执行规范落位表、非目标、
  红线自查、回滚五处同步）。数据根实况核对：`QED_DATA_ROOT` = `D:\coding\QED-Engine\dataset`，
  `tmp/qed-tracker/downloads/` 为空，`QED_PROXY` 已配置、`tls_verify` 为真。
- 2026-10-18：**W-0 完成**（对象集勘正 + 持有态 + `original_title`/ISBN 覆盖率 + `qt_sources` 历史留痕，
  见「证据」节 W-0 小节；探针 `tmp/q079/w0_object_inventory.py`、`w0_source_history.py`，持有态经
  只读 CLI `qed-tracker --json inventory list` 导出）。
- 2026-10-18：**W-1 首轮渠道矩阵完成**（四渠道 × 10 基准对象，另加 17 本已持证书作验证集；探针
  `tmp/q079/w1_matrix.py`）。结论：自动链成功率 0/10；IA/OL 对中文教材覆盖近零；GB 整渠道 429；
  exact 命中只落在 `metadata_only` 的 libgen；H-1/H-3 证实、H-2 因 GB 断供暂不可测。
  下一格待办：W-2 人工手写变体对照（卷名中文化、`original_title` 补齐后的规则 ①）。
- 2026-10-18：**GB 断供根因复测**（`tmp/q079/w1_gb_recheck.py`）——429 是 *Queries per day* 落在全球
  共享的匿名 consumer `project_number:624717413613` 上，非端点失效、非我方打爆；据此确认用户裁决
  「GB 禁用」成立。生效渠道核对：`settings.sources` 未被根 `.env` 覆盖，等于 `DEFAULT_SOURCES`。
- 2026-10-18：**渠道现状与裁决登记**（新增同名小节）——四渠道判定表、禁用落点表（`config.py:17` 一行
  为主，按设计文档「删项即禁用」语义）、首要目标改判为「中文译本稳定来源」并说明只重排 W-3 优先级、
  不动 QED-079 成功标准。禁用的 `src/` 改动**留待用户说「开始执行」**，本轮未动码。
- 2026-10-20：**W-3 中文渠道可达性实测完成**（16 站 `w3_reachability.py` → 三线索深测 `w3_deepdive.py`
  → IA 检索形态对照 `w3_followup.py` → 直链 HEAD `w3_ia_directlink.py`，全程零下载、TLS 校验未关）。
  三点改判与收口：**① 推翻上一轮「IA 中文零货」**——`title:`/`filetitle:` 对中文恒 0，裸短语（OCR 全文）
  204/471/207/188 条，`gaodengshuxue0` 合集内菲赫金哥尔茨**三卷分卷成文件**且直链 HEAD 200 / `application/pdf`
  / `accept-ranges: bytes` / 非控制借阅 → 是检索形态失配不是渠道没货；**② Q79-f 收口**——OL `isbn` 字段
  3/3 命中，ISBN 钥匙不必依赖 GB；**③ sci-hub 判 Blocked**（两镜像 403 JS 挑战，无浏览器条件下不能证实也不能证否）。
  同时新增 Q79-h（IA 用户上传的在版权期扫描件能否自动落盘——平台合规≠内容合规，建议维持「发现＋人工指引」）
  与 Q79-i（中文官方平台判为「只作书目与购买线索」收口）。W-4 目标由「找外部新站」改向「给 IA 加
  文件级检索这一跳」，仍属主链合入轮，本轮未改 `src/`。
- 2026-10-20：**W-4a 未下成书 × 三渠道实取清单完成并按用户指令实落 3 件**（`w4_availability.py` 只 HEAD 出
  9 本 × 3 渠道清单；`w4_download.py` 把 HEAD=200 的非加密件与作者官网对照件落进数据根探索桶
  `tmp/qed-tracker/evaluation/QED-079/`，全部过生产门 `accept_pdf`/`inspect_pdf`）。要点：三渠道可自动落盘面
  **1/9**（Apostol Vol.1，IA 用户上传件，md5 与 IA 声明一致，首页自证卷次正确）；5 本中文书三渠道零自动可取
  （IA/OL 零候选、libgen 只给 magnet/ed2k/IPFS 指引）；IA 的 `*_encrypted.pdf` 与「metadata 可见但 401」两类
  必须门槛化；作者官网自存档实测拿到 ode-b03 的机工中译本（246 页、文本层完整）→ 新未决项 Q79-j。
  待用户在探索桶内目检文件是否正确后再定下一格。
- 2026-10-20：**用户确认三件落盘件可用，并下令「google_books 删除开始执行」**→ 上表禁用面已落码：
  `config.py` `DEFAULT_SOURCES` 摘除 `google_books`（`PROVIDER_TYPES` 保留）；`download-pipeline.md`
  来源协议/阶段 1 渠道顺序/enrich 表三处与 `service-management.md` 的 `QED_SOURCES` 默认值同步；
  新增守护测试 `test_default_sources_exclude_google_books`（先红后绿）。本轮 `src/` 改动仅此一处。
- 2026-10-20：**用户裁决「选登记式」并点名两条探索面（GitHub 上传仓库 + 作者/出版社官网），口径改为
  「渠道可以多样、以能找到找准为目标」**→ **W-5 完成**（`w5_github.py`→`w5_github3.py`→`w5_github4.py`
  仓库树文件名匹配，`w5_official.py` 官网直链 HEAD；`w5_github2.py` 中途 SSL 崩溃、结论不依赖它）。
  实测数：**GitHub 侧**仓库搜索（`数学 教材 pdf` 等 10 词）中文书名 `total_count=0`、命中的是无关库 →
  检索形态判废；改「已知仓库 → `git/trees?recursive=1` 扫文件名 → `raw` HEAD」后，`apachecn/huazhang-math-book`
  一处命中基准集 **6/26 本**（74 PDF，强匹配件 HEAD 全为 200 / 12.5–28 MB / `application/octet-stream` 非 LFS），
  未下成的 9 本里只命中 1 本（ode-b01，**版次错位**：仓库「原书第五版」vs 书行第 11 版）；
  `ChinaTextbook`(1905 PDF)、`Some-Many-Books`(109)、`ailyanlu1/math-1`(11)、`xitongsys/ML`(11) 对基准集 **0 命中**。
  **官网侧**：Teschl 作者页 ode-b03 中英两件 HEAD 200（英文 4,133,331 B / 中译 6,769,308 B），但其 ftp 目录下
  `book-spectral/`、`book-scattering/` 404、`book-pde/` 0 PDF，单页只贡献 1~2 本；`.edu` 课程页托管的
  Casella-Berger HEAD 200（9,329,390 B、`application/pdf`）；Wiley/Axler 无免费整书。**判读**：登记式真形态是
  「整库丛书」而非逐站检索，作者官网命中包络 ≈1/9；「找准」风险有两处实证（版次错位 + 弱匹配误配
  `mathanalysis-b17`）→ 版权归档扩容 Q79-h、登记落点新未决项 Q79-k。本轮仍只读写 `tmp/`，未下载 GitHub/课程页件、
  未改 `src/`。
- 2026-10-20：**用户改判匹配判据（新增口径 6）并确认 GitHub 仓库登记面（口径 7）**→ 已按新判据重算
  （`tmp/q079/w5_github5.py` → `w5_github5.txt`，见「W-5g」节）。要点：硬约束改为书名 + 作者 + 语言、
  版次降为软信号后，覆盖度仍是 **6/26 本、未下成的 9 本里 1 本**，但唯一的「替代版候选」`ode-b01`
  从「找到了但不准」变成**可用**；同书多版成常态（`linearalgebra-b01` 对上 3 个版次、`probability-b02` 2 个）
  → 需要选版规则；**9/9 命中行的作者名不在文件名**，另实测到两类语言不可判的文件名 → 「找准」必须落到
  下载后的内容级三维核验（新未决项 Q79-m）；10 个库里 **4 个被 GitHub 匿名 core 配额 403 挡住**
  （`/rate_limit` 实测 `limit=60 used=60 remaining=0`）→ 规模化需 token 才能解锁 code search 去发现新库
  （新未决项 Q79-l）。同步面：口径表加 6~7 两行、渠道候选清单前言与本行改写、W-5 第 3 条加取代注记、
  未决项标题扩到 Q79-m。本次重算零正文下载、零 `src/` 改动、数据根只读过探索桶。
- 2026-10-20：**W-5h 按新口径实落唯一新增可取件，并实测「内容级核验」在扫描件上失效**
  （`tmp/q079/w5_github6.py` → `w5_github6.txt`）：`ode-b01` 的替代版 `13-微分方程与边界值问题原书第五版.pdf`
  落进探索桶，`accept_pdf` accepted（**590 页 / 23,079,522 B / text_chars=0**），
  `sha256=3fa6f6a3…35ecfee`、`md5=c8abcb5f…be0f9972`。决定性证据：该件是**纯扫描件无文本层**，
  现成件 `verify_content` 按设计「首页无文本层即放行」，对**书行题名与文件题名两个不同标题都返回
  `passed=True score=1.00`** → 上一条「找准要靠内容级三维核验」的判断被本条**限定适用面**：文本层核验只对
  IA 文本件与作者官网件成立，GitHub 扫描丛书件只能走「文件名指纹 + md5/页数 + 人工目检」，要自动化就得引 OCR
  → Q79-m 已按「有/无文本层分支」重写。口径 6 的净收益同时落地：旧口径被拒的 `ode-b01` 现在真拿到一本通过
  机器验收的中译本。数据根写入仅这一件（探索桶内，未碰 `raw/`、未登记数据库）。**待用户目检**。
- 2026-10-20：**W-4b libgen 人工指引三要素完备度 + HTTP 直链可行性完成**
  （`tmp/q079/w4b_libgen_guide.py`、`w4b_ipfs_probe.py` → 同名 `.txt`，走生产 `search + resolve`，只 HEAD/Range）。
  四点结论：**① 三要素 7/9 本齐**（来源页 + ≥1 下载方案 + ed2k 解出的完整预期文件名/精确字节/md5），
  是现存指引形态里最完整的一种；零候选 2 本＝`ode-b01`（已由 W-5h 的 GitHub 面补上）与 `ode-b05`（Schaum's 中译，
  全渠道无货）。**② Q79-a 实测收口**：libgen 页面自挂的 HTTP 形态链接四类全不可自动取
  （`cloudflare-ipfs.com` TLS 中断 7/7、`gateway.ipfs.io` HEAD 429 且复测为 Cloudflare 挑战 403、
  `gateway.pinata.cloud` 404/403、`.onion` 需 TOR）→ 「影子书库无可用 HTTP 直链」的既有边界原样维持，
  `annas_archive`/`zlib` 不解禁。**③ 体量指纹**：适配器 `size_bytes` 是表格「N MB」取整值（5,242,880），
  与同条 ed2k 精确字节（5,683,375）**差 8%** → 指纹只能取 ed2k 字节 + md5（同时给 Q79-g 一条实证）。
  **④ 探针自纠**：我最初把 7/7 候选标成「语言不符」是脚本裸比 `Chinese` vs `zh` 造成的，生产链
  `_language()` 归一后**7/7 语言全部相符** ⇒ 口径 6 的语言硬约束**生产侧已实现、归并时不必新建**；
  但 `matching.py:64-74` 把版次计入 `strict`，而 `strict` 正是「冻结目录自动下载必须严格匹配」边界的落码处 →
  口径 6 落码等于改严格匹配定义（三维），属 `design/` 大变更，本轮不动码。另实测到两条 Q79-m 新条款：
  卷次要进**选择层**（`mathanalysis-b03` 拿到 Vol.1）、草稿/预印本不得当成品（`ode-b03` libgen 侧是 `(draft)` 349 页）。
  同步面：Q79-a 改判「已实测收口」、影子书库行与 Q79-m 更新、证据节标题补 W-4b。零正文下载、零 `src/` 改动。
- 2026-11-18：**任务合并与停止登记**（用户裁决：当前找得率和合适渠道太少，停止渠道探索）：
  QED-079 todo 行与 QED-069 合并为新任务 **QED-085**（本期计划「渠道与找得率收口」，状态阻塞／停止），
  原行冻结文本不改写，关闭结果入[完成台账](../trackers/completed.md)。未做项 W-2（检索词实验 B）与
  W-6（矩阵回填）、口径 6/7、拟采纳口径 8（渠道集冻结，**仍未确认**）与未决项（Q79-h/j/k/l/m 等，
  以本计划「未决项」节为准）由 QED-085 整体承接，重启后逐条裁决。本计划不归档：实测矩阵、
  三段门槛证据与规则集 v2 草案仍是 QED-085 的证据体；QED-079-A 的 Q79A-a~i 亦随渠道面归 QED-085。
