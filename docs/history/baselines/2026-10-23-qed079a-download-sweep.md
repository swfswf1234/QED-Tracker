<!-- HIST-SUMMARY
任务ID：QED-079-A
主题：2026-10-23-qed079a-download-sweep
结论：Historical
关闭日期：2026-11-01
承接文档：下载管线设计（来源协议、五阶段取书链、匹配与验收口径）
-->

# 四门课程教材全量取书扫荡（QED-079-A）

状态：Historical（2026-11-01 用户裁决「不需要再全部测完，可以收尾」后关闭；S-0~S-8 全走完、门禁绿，关闭结果见[完成台账](../../trackers/completed.md)；Q79A-a~i 转下载链路清理轮）
任务类型：Plan（执行轮：按固定渠道顺序逐档实测并实落，产出可下载件与缺口账）
最后更新：2026-11-01
需求方：用户（本轮口径：把 4 门课的全部教材与习题集按渠道顺序过一遍，能下的下到专定桶，看最终能拿到几本）
目标项目：QED-Tracker
评审方：用户
关联设计：[下载管线设计](../../design/download-pipeline.md)（来源协议、五阶段取书链、匹配与验收口径）
载体台账：[来源载体台账](../../knowledge/source-carriers.md)（S-1~S-7b 的载体侧结论与人工确认队列，由本计划承接）
关联计划：[教材检索词与下载途径探索轮](../../plans/2026-10-18-qed079-query-source-exploration.md)（QED-079 主计划，本轮为其子任务）、
[来源探索与评估](../../plans/2026-09-source-discovery.md)（QED-054）、[下载链路评估](../../plans/2026-09-14-download-channel-evaluation.md)（QED-069）
关联 Tracker：QED-079-A（主任务 QED-079）
关联 ADR：[ADR 0011](../../adr/0011-artifact-placement-hygiene.md)（探针与取证产物落位）、
根仓库 [ADR 0018](../../../../docs/adr/0018-data-root-whitelist-and-meta-json-ban.md)（数据根顶层白名单与元数据 JSON 岛禁止）
归档判定：待关闭时按 [ADR 0009](../adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定

## 立项理由（对 QED-079 成功标准的关系）

QED-079 主计划的成功标准冻结于 2026-10-18，其对象面是**用户指定的 10 本基准对象**，交付物是**口径与规则草案**。
本轮口径不同：**对象面换成 4 门课程的全部 26 条书目行**，且**以「实际能落盘几本」为交付物**——
按主计划「成功标准冻结」规则，这属于口径变化，只能由新行承载，因此立本子任务 QED-079-A，不改写 QED-079 行。

主计划已产出的渠道包络（见其「渠道集结论」节）在本轮直接作为输入复用，不重测。

## 目标与成功标准

**目标**：对 4 门课程（数学分析 / 线性代数 / 概率 / 常微分方程）的全部教材与习题集行，按
**`libgen_li` → `internet_archive` → `open_library` → GitHub 上传仓库** 的固定顺序逐档判定并实落，
得出「最终能下几本、每本靠哪一档」的实测账，并据此再决定是否需要额外渠道。

**成功标准**：

1. 靶单成文并核对：26 行按持有态分档（`owned` / 本轮已落盘 / 待扫），已下成且已确认的行从执行名单移除。
2. 逐本 × 逐档留实测格子：每格记「命中档位 + 位次 + 可取性判据 + 失配原因」，四档全部走完，不得跳档。
3. 实落件全部经生产件（`DownloaderService` 下载 → `accept_pdf` 验收 → `inspect_pdf` 指纹），
   并逐件留来源 URL + sha256/md5 + 页数 + 字节；落位仅限本计划「落位约定」节的探索桶。
4. 产出缺口账：对每本未落成的书写明「已试档位与检索词 + 该档为何取不到 + 现有人工路径」，
   并给出「是否需要第五档渠道」的判读（不预设结论）。
5. 口径遵守 QED-079 已确认口径 6（书名+作者+语言硬、版次软，实际版次必须留指纹）与口径 7
   （GitHub 上传仓库可登记、库内检索）；`original_title` 全空导致的检索退化必须在结论里如实标注。
6. 零 `src/` 改动、零数据库写入、数据根 `raw/` 与 `parsed/` 零读写；文档门禁 `tests/test_documentation.py`
   与完整门禁绿。

## 范围与非目标

**范围**：检索、可取性判定、实落、验收、指纹留痕、缺口归因。

**非目标**：
- 不改主链路（严格匹配 `strict` 定义、渠道开关、provider 注册）——口径 6 落码属 `design/` 大变更，另轮承接。
- 不登记进 `qt_books`/`qt_sources`（零 DB 写入）；落位后的正式登记属收敛后的主链轮。
- 不启用 LLM；检索词一律用确定性规则集与人工变体。
- 不绕过登录墙、DRM、借阅技术措施、反爬挑战（Cloudflare 挑战即停，不重试绕过）。
- 不引入 BT/ed2k 客户端、不搭 TOR、不自建 IPFS 网关。

## 前置条件

- 环境：解释器 `D:/software/anaconda3/envs/QED_env/python.exe`；`QED_DATA_ROOT=D:\coding\QED-Engine\dataset`；
  `QED_PROXY` 已配置、`tls_verify=True`（默认开）。
- 只读取靶单：`cli inventory list`（`qt_books` 视图，零写入）。
- 生产可复用件：`providers/books.py` 的 `LibgenLiProvider` / `InternetArchiveProvider` / `OpenLibraryProvider`
  的 `search()`+`resolve()`；`downloader.py` 的 `DownloaderService`、`accept_pdf`、`inspect_pdf`、`safe_filename`。
- GitHub 面：已知仓库清单复用 QED-079 W-5 结论；匿名配额 core 60/小时、search 10/分，
  **403 先查 `/rate_limit` 归因再下结论**（W-5 曾因配额产生 4 库假阴性）。

## 靶单（26 行，按持有态分档）

数据源＝`docs/knowledge/math-advanced/*.json` 四门课程正本 + `cli inventory list`（2026-10-23 实读，
17 行 `owned`、9 行 `missing`）。

| 档 | 行数 | book_id |
| --- | --- | --- |
| A 已持有（`holding=owned`，`raw/` 已登记） | 17 | `mathanalysis-b01/b05/b07/b11/b12/b13/b14/b15/b16/b17/b18`、`linearalgebra-b01/b02/b03`、`probability-b01/b02/b03` |
| B 本轮前已落盘（QED-079 探索桶，未写库） | 3 | `mathanalysis-b02`（IA，已过生产门）、`ode-b03`（作者官网 en+zh，已过生产门）、`ode-b01`（GitHub 华章第五版替代第 11 版，**待用户目检**） |
| C 本轮待扫（`holding=missing` 且桶内无件） | 6 | 见下表 |

**C 档 6 本＝本轮执行名单**：

| book_id | 题名 | 语言 | 版次（软） | 作者 | 课程 / 桶 |
| --- | --- | --- | --- | --- | --- |
| `mathanalysis-b03` | Calculus Vol.2 | en | 2nd Edition | Tom M. Apostol | math_analysis / textbook_ref |
| `linearalgebra-b06` | 线性代数习题集 | zh | （空） | И·B·普罗斯库烈柯夫；周晓钟(译) | linear_algebra / exercise_ref |
| `probability-b05` | Statistical Inference | en | 2nd Edition | George Casella；Roger L. Berger | probability / textbook_ref |
| `ode-b02` | 微分方程、动力系统与混沌导论 | zh | 第2版 | Hirsch；Smale；Devaney；甘少波(译) | ordinary_differential_equations / textbook_ref |
| `ode-b04` | 非线性动力学与混沌 | zh | 第2版 | Steven H. Strogatz；孙梅、汪小帆(译) | ordinary_differential_equations / textbook_ref |
| `ode-b05` | Schaum's Outline: 微分方程 | zh | （空） | Richard Bronson；Gabriel B. Costa | ordinary_differential_equations / exercise_ref |

**核对注记**：26 行 `original_title` 与 `isbn` **全部为空**（QED-079 W-0 实测），故规则 ①（原文题名回退）
无钥匙可用，中文译本行只能靠书名＋作者中文名＋译者线索检索；本轮结论须带这条限制。
`ode-b01` 虽已落盘但未确认，故 C 档不重复取件；若用户目检判不合格，它回到 C 档并计入缺口账。

**来源留痕复核（2026-10-23 只读 `qt_sources`／`qt_books`，40 行全表，留痕 `tmp/q079a/provenance.txt`）**：

- A 档 17 行**全部是人工导入**：`qt_sources.channel` 一律 `local_import`，note 写「手工导入（…；跳过初筛门槛）」，
  `attempted_at` 集中在 **2026-09-11 14:40~14:49**（`qt_books.created_at` 同日）⇒ 本轮扫荡的对象面从一开始就不含这 17 行。
  `mathanalysis-b18` 有 **2 条**导入留痕（sha `02acb78e` → `695aa9cb`，曾换件），故 17 行对应 18 条导入行。
- 同一段 09-11 留痕里，C 档与 B 档的行当时走主链路**全部失败**（`mathanalysis-b02`/`b03`/`linearalgebra-b06` 等
  记的是「零可用候选」「全部候选耗尽，转人工处理」）⇒ 这 6 本本来就是「严格匹配主链取不到」的存量样本。
- **探索桶的 5 件（4 本）在 DB 里零留痕**：`qt_sources` 现表没有任何探索桶件的行，与本轮「零 DB 写、
  正式登记须待主链合入轮」一致；其中 4 件落盘日 **2026-10-20**（QED-079 主计划 W-4/W-5h 轮），
  仅 `mathanalysis-b03` 1 件是本轮（10-23）新增 ⇒ 「本轮探索成功」的计数只能是 **1 本**，另 3 本属上一轮。

**分档更新（加注不改史）**：S-2b 后 `mathanalysis-b03` 已实落 1 件（判据＝待目检，见「S-2 证据」节），
按 `ode-b01` 同样处理＝**已落盘待目检、暂不计入 A 档**；后续 S-3/S-4 档对它只做「是否有更优件」的比对，
不重复取件；若目检不合格则回到 C 档计入缺口账。S-1/S-2 两档跑完后，仍在扫的 C 档行＝
`linearalgebra-b06`、`probability-b05`、`ode-b02`、`ode-b04`、`ode-b05`（5 本）。

## 落位约定

- **PDF 落位**＝`QED_DATA_ROOT` 下 `tmp/qed-tracker/evaluation/QED-079-A/`（本任务专属探索子桶，
  与 QED-079 主桶分开，便于逐轮目检与清理）。文件名前缀一律 `<book_id>__`。
- **探针脚本与取证文本**＝仓库 `tmp/q079a/`（[ADR 0011](../../adr/0011-artifact-placement-hygiene.md)）。
- **靶单/格子/指纹清单**＝仓库 `tmp/q079a/` 下的 JSON/TXT，**不落数据根**
  （[ADR 0018](../../../../docs/adr/0018-data-root-whitelist-and-meta-json-ban.md) 禁数据根内元数据 JSON）。
- 桶内件**不自动进 `raw/`、不写库**；正式登记须待主链合入轮由确定性服务执行。

## 渠道顺序与判据

| 序 | 档 | 判据（本轮采用） | 取件形态 |
| --- | --- | --- | --- |
| S-1 | `libgen_li` | 生产适配器 `search()`+`resolve()`；口径 6 三维（书名+作者+语言）硬判、版次软；卷次必须相符 | 恒 `metadata_only`；只在**存在可用 HTTP 直链**时才算可自动取件（W-4b 实测：现有链接形态为 ipfs/torrent/ed2k/onion，无可用 HTTP 直链） |
| S-2 | `internet_archive` | `mediatype:texts` 过滤 + `resolve()` 挑最大非 private PDF，记 md5 | `downloadable`→ 实落 |
| S-3 | `open_library` | `search.json` 取 `ia` 键，复用 IA `resolve()` | 有 `ia` 才谈得上取件→ 实落 |
| S-4 | GitHub 上传仓库 | 已知仓库 → `git/trees?recursive=1` 文件名匹配 → `raw.githubusercontent` HEAD → 实落 | 真件（非 LFS 指针：`content-length<2000` 判疑似指针）→ 实落 |
| S-5 | 其他渠道探索 | 仅对 S-1~S-4 全数落空的行做，逐站按三段门槛（可达性 → 发现+人工指引 → 自动下载材料） | 结论写「第五档判读」节 |
| S-7 | GitHub 清单型载体（2026-10-23 用户追加指令新开） | 按**清单词**搜库找已整理好的索引 → 清单正文逐行按目标书钥匙筛提及行 → 链接归一（`blob`→`raw`）+ HEAD 判存在性/字节/LFS 指针 → 仅 GitHub 域内且过三硬维才实落；网盘/IA/第三方站只记录 | 清单正文匹配 + 库内带货双查；证据见「S-7/S-7b 证据」两节 |

**实落一律走生产件**：`DownloaderService`（含重试、字节上限、TLS）→ `accept_pdf`（魔数/pypdf/加密即拒/页数/大小）
→ `inspect_pdf`（sha256+size+pages）。扫描件 `text_chars=0` 时 `verify_content` 按设计放行，
故内容身份靠**文件名指纹 + md5/页数 + 用户目检**，不假想自动核验（QED-079 W-5h 实测）。

## 工作项

| 项 | 内容 | 交付物 |
| --- | --- | --- |
| S-0 | 靶单核对与执行名单固化（本计划「靶单」节 + `cli inventory list` 留痕） | `tmp/q079a/s0_inventory.txt` |
| S-1 | `libgen_li` 逐本分析：检索词（规则集 + 卷次/别名人工变体）→ 命中行 → 三要素 → 链接形态 → HTTP 直链可达性 | `tmp/q079a/s1_libgen.txt` |
| S-2 | `internet_archive` 逐本：search → resolve → 可取判定 → 实落 | `tmp/q079a/s2_ia.txt` + 桶内件 |
| S-3 | `open_library` 逐本：search → `ia` 键 → 复用 resolve → 实落 | `tmp/q079a/s3_ol.txt` + 桶内件 |
| S-4 | GitHub 面逐本：已知仓库清单扫文件名 → HEAD → 实落 | `tmp/q079a/s4_github.txt` + 桶内件 |
| S-5 | 缺口账与第五档判读：逐本写明已试档位与失配原因；仅对全数落空者探站 | 本计划「缺口账」「第五档判读」两节 |
| S-6 | 收口：件数汇总、指纹清单、对主链合入轮的回填建议；门禁 | 本计划「执行记录」+ 门禁输出 |
| S-7 | （2026-10-23 用户追加指令「继续找渠道，看 GitHub 上有没有已整理好的清单」）清单型载体探测：按**清单词**搜库找别人整理好的索引文件（README/*.md/*.txt/*.json），查①清单正文是否提到本轮目标书、②提到时给的链接形态（HTTP 直链/GitHub raw/网盘/ed2k/仅书名）、③清单库自身带货的文件名匹配 | `tmp/q079a/s7_gh_lists.py` → `s7_gh_lists.txt` + 本计划「S-7 证据」节 |

## 验证与验收

- 每档跑完立即写「执行记录」条目（带日期戳），一格一条，不留口头结论。
- 落盘件的验收证据必须包含：来源 URL、HTTP 状态、`accept_pdf` 返回（含 `page_count`/`size_bytes`）、
  `sha256`/`md5`、与来源声明字节的一致性判断（libgen 表格 Size 是「N MB」取整值，指纹一律取精确字节）。
- 配额类失败（403/429）必须先归因（`/rate_limit`、响应体特征）再决定是否记为渠道结论；假阴性不得当能力结论。
- 收尾门禁：全量 `pytest`、`ruff check src tests scripts`、`cli --version`、catalog 冒烟、
  `tests/test_documentation.py`。

## 回滚

- 探索桶内文件可随时整目录删除，不影响任何事实源（无 DB 写入、无 `raw/` 改动）。
- 仓库侧只新增文档与 `tmp/q079a/` 探针件；回滚＝删除新计划文件与 todo/index/test 登记三处行。

## 关闭与归档

- 成功标准 1~6 全部达成后按 `qed-closeout` 收口，归档判定默认 Retain（含靶单与逐档实测账，后续轮次要查阅）。
- 关闭后「缺口账」与「第五档判读」回填 [来源探索与评估](../../plans/2026-09-source-discovery.md) 的评估矩阵；
  已收口口径按主计划归并节进 `docs/design/download-pipeline.md`，未裁项继续留计划面。
- **关闭执行（2026-11-01）**：用户裁决「不需要再全部测完，可以收尾」。实现面已交付＝S-0~S-8 全走完、
  26 行收口数（有实物 21／待目检 2／缺口 5）、严格全维自动落盘 0 本、载体台账成文、主链回填建议 16 条；
  归档判定 Retain，正文移入 `docs/history/baselines/`。Q79A-a~i 九条未裁项不随关闭消失，转下载链路
  清理轮（QED-069／QED-079 行）承接，本计划保留原文与证据备查。

## S-1 证据（`libgen_li` 逐本实测，2026-10-23）

探针＝`tmp/q079a/s1_libgen.py`，全量输出＝`tmp/q079a/s1_libgen.txt`。走生产 `LibgenLiProvider.search()+resolve()`，
检索词＝生产规则集 `_hardcoded_queries` + 逐本人工变体；判据＝口径 6（书名+作者+语言硬、版次软）+ 卷次必须相符。
**即使发现 HTTP 直链也不下载**（libgen 属版权敏感来源，自动下载面待 Q79-h 裁决）。

| book_id | 采用位次/判据 | 来源页 id | md5 | ed2k 精确字节 | 命中实况 | 页面 HTTP 直链探测 | 该档结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mathanalysis-b03` | #2 通过 | 138341856 | `cf49d3a1…60343` | 50,139,897 | 《Calculus, Volume 2, 2nd Edition (PROPER)》699 页 Wiley 1975 | 4 条全灭 | 仅人工指引 |
| `linearalgebra-b06` | #1 通过 | 138718424 | `cac41334…ffe24` | 5,683,375 | 《线性代数习题集》483 页 **人民教育出版社** 1981（书行写高等教育出版社） | 4 条全灭（1 条 ReadTimeout） | 仅人工指引 |
| `probability-b05` | #1 通过 | 148406354 | `04600732…d857b` | 8,806,983 | 《Statistical Inference 2》566 页 CRC Press 2024 | 4 条全灭（1 条 ReadTimeout） | 仅人工指引 |
| `ode-b02` | #1 通过 | 138706125 | `198500bf…ae917` | 13,747,362 | 《微分方程、动力系统与混沌导论 2》图灵丛书 人民邮电 2008，**页数字段为 0** | 5 条全灭 | 仅人工指引 |
| `ode-b04` | #1 通过 | 145852822 | `e17fe430…f153c4` | 39,041,558 | 《非线性动力学与混沌》515 页 机械工业 2017 | 3 条全灭（仅 onion + 2 网关） | 仅人工指引 |
| `ode-b05` | 零合格 | — | — | — | 4 条检索词仅 `Schaum's Outline Differential Equations Bronson` 有返回，全是**英文** Easy Outline 143 页 → 语言硬约束拒 | — | 零候选 |

**四条判读**：

1. **该档自动落盘 0 本**（6 本里 5 本三要素齐、1 本零候选）。HTTP 形态仍全灭：
   `.onion` 一律 502（无 TOR）、`cloudflare-ipfs.com` TLS `UNEXPECTED_EOF`、`gateway.ipfs.io` 429、
   `gateway.pinata.cloud` 403 或 ReadTimeout。与主计划 W-4b/W-4b 复测结论一致，「只作发现+人工指引」的边界维持。
2. **更正主计划 W-4b 的一处判读**：`mathanalysis-b03` 并非「libgen 只有错卷」——**Vol.2 有独立条目**
   （id 138341856，与 Vol.1 的 138341855 相邻，md5 与精确字节齐）。W-4b 之所以取到 Vol.1，
   是该轮探针「取首个语言相符候选」而未做卷次判定，属**探针缺陷而非渠道缺陷**。
3. **检索词发现（进 v2 规则集）**：中文书名 **＋西文作者名组合**在 libgen 直接零返回
   （`非线性动力学与混沌 Steven H. Strogatz` → 0），而**纯书名**返回 3 条；中文译本条目的作者字段写成
   中文译名（`史蒂芬 H.斯托加茨`、`（美）史蒂芬·斯托加茨著 孙海等译`）。⇒ 口径 6 的作者维判据**必须带别名表**，
   否则真命中会被判成「作者不在字段」——本探针首轮就在 `ode-b04` 上犯了这条，造成假阴性零候选。
4. **指纹一律取 ed2k 精确字节**：适配器 `size_bytes` 是表格「N MB」取整估算，与 ed2k 差 0.4%（b03）～8%（b06）；
   `ode-b02` 连页数都是 0，说明 libgen 行的页数不可用作验收判据，须以实际件 `accept_pdf` 为准。
   另 `linearalgebra-b06` 的实际出版社与书行不一致（人民教育 vs 高等教育），按口径 6 属软信号，
   但**登记时必须留实际出版社**。

## S-2 证据（`internet_archive` 逐本实测与实落，2026-10-23）

探针＝`tmp/q079a/s2_ia.py`（S-2 首轮，卷次判据留在**题名维**）与 `tmp/q079a/s2b_ia_volfile.py`
（S-2b 续步，卷次判据下移到**件内文件名维**），全量输出＝`tmp/q079a/s2_ia.txt`、`tmp/q079a/s2b_ia_volfile.txt`。
检索词＝生产规则集 `_hardcoded_queries` + S-1 人工变体 + IA 专用英文变体；下载一律走通用服务 `DownloadManager`，
验收一律生产 `accept_pdf`，落位＝数据根探索子桶 `tmp/qed-tracker/evaluation/QED-079-A/`。

### S-2 首轮：0 本落盘，两处自纠

| book_id | 三硬维候选 | 取件实况 | 该档结论 |
| --- | --- | --- | --- |
| `mathanalysis-b03` | 通过 0、待核 1 | 唯一待核件 `in.ernet.dli.2015.148745`＝McShene/Piskunov《Differential And Integral Calculus Vol. 2》 | 题名维卷次闸门把真命中整条拒掉（见 S-2b） |
| `linearalgebra-b06` | 零候选 | 6 条检索词全零返回或书名不符 | IA 无该中文行 |
| `probability-b05` | 通过 1 | `statisticalinfer0000case` 只给 `*_encrypted.pdf`（ACS 借阅加密） | 技术措施，不取 |
| `ode-b02` | 零候选 | 中文译本名检索零返回 | IA 无该中文行 |
| `ode-b04` | 零候选 | 仅英文原版《Nonlinear dynamics and chaos : with applications…》书名核心词不符 | IA 无该中文行 |
| `ode-b05` | 零候选 | 仅英文 `Differential equations : based on Schaum's outline…` → 语言硬约束拒 | IA 无该中文行 |

**两处自纠（探针缺陷，非渠道缺陷）**：

1. **待核候选被误落盘**：首轮取件循环只看「有没有直链」，不看判据状态，把 `mathanalysis-b03` 的
   待核件（作者字段 `Mcshene, E. J. Tr.`，与目标作者冲突）真下载了一件。该件已删除、桶已清空，
   闸门收紧为「作者字段**冲突**即硬拒，绝不落盘」。这条同时违反口径 6 与「不确定候选不得自动落盘」边界。
2. **`.pdf.pdf` 双后缀**：`safe_filename()` 自身已补 `.pdf`（downloader.py:53），再拼一次就成了双后缀。已改为直接取返回值。

### S-2b：1 本落盘（卷次判据下移到文件名维）

| book_id | 合格池（通过/待目检/待核） | 件内 PDF 实况 | 该档结论 |
| --- | --- | --- | --- |
| `mathanalysis-b03` | 6（4/1/1） | 4 本「通过」件全是单件 ACS 加密副本（21.7/23.3/34.4/36.1 MB，含 `calculus01apos` 元数据 `volume='1'`）；待目检件 `apostolt.calculus2edvol1` 内含 3 个 PDF，其中 `Apostol T. - Calculus 2Ed Vol2.pdf` 13,649,831B | **落盘 1 本**（判据＝待目检） |
| `probability-b05` | 1（1/0/0） | `statisticalinfer0000case` 单件＝`*_encrypted.pdf` 30,103,302B | 无开放件，不落 |
| `linearalgebra-b06`/`ode-b02`/`ode-b04`/`ode-b05` | 零候选 | — | IA 面无中文译本 |

落盘件指纹（S-2b，`DownloadManager` 实落 + 生产 `accept_pdf`/`inspect_pdf`）：

- 文件＝`mathanalysis-b03__IA-apostolt.calculus2edvol1-Apostol_T._-_Calculus_2Ed_Vol2.pdf`
- URL＝`https://archive.org/download/apostolt.calculus2edvol1/Apostol%20T.%20-%20Calculus%202Ed%20Vol2.pdf`
- 字节＝13,649,831（与 IA 声明**逐字节相符**）；页数＝696；`accept_pdf` accepted=True，文本层 1,270,580 字符
- md5＝`acb78442c037db79a46b4f807e746290`＝IA 声明 md5（**一致**）；sha256＝`194eaf399e85c66046e5e1f7f3f6c5a431b64c7bf0dae3545bd93de845b3120f`
- 与 S-1 的 libgen Vol.2（md5 `cf49d3a1…`、50,139,897B、699 页）是**不同扫描件**，两指纹不可互换

**四条判读**：

1. **卷次定位缺口在适配器与编排两处，不在渠道**：IA 一个 item 内可含多卷，卷号只体现在件内文件名，
   生产 `InternetArchiveProvider.resolve()` 的规则是「挑最大的非 private PDF」（books.py:130-141）——本例即
   Vol.1 52,049,273B > Vol.2 13,649,831B，**按现行规则必然拿错卷**。生产已有件内关键词过滤机制
   `Candidate.file_keywords`（books.py:133），但取书链路 `_expectation`/`book_fetch` 从不填它，元数据
   `volume` 字段（`calculus01apos`＝'1'）也未参与选件 ⇒ 回填建议进主链合入轮，本轮不改码。
2. **题名维卷次闸门不能整条拒**：`apostolt.calculus2edvol1` 题名写 Vol 1、件内却有 Vol 2，S-2 首轮一拒
   就漏掉真命中。正确次序是「三硬维（书名+语言+作者）→ 取 metadata → **文件名维**卷次判定」。
3. **IA 的书名核心词判据太松**：`calculus` 命中《A century of calculus》《Selected papers on calculus》
   两篇 Apostol 文集（作者、语言全符但不是目标书）。若只看三硬维就会误落，必须叠加卷次/主题维第二道判据。
4. **中文行 IA 零覆盖**（4/4 零候选，与主计划 W-3 一致）；`*_encrypted.pdf` 与 Lending 件一律不取——
   它是借阅技术措施，绕过属越界。

**作者维三态（本轮新细则，登记为待裁 Q79A-d）**：`通过`＝别名字段命中；`拒`＝作者字段有值且与别名表冲突
（McShene 案例的来源）；`待目检`＝作者字段整体为空但作者姓名见于题名字符串（本例 `creator=None`、题名含
`Apostol`）⇒ 只落**探索桶待用户目检**，不得进主链、不得正式登记。

## S-3 证据（`open_library` 逐本实测，2026-10-23）

探针＝`tmp/q079a/s3_open_library.py`，全量输出＝`tmp/q079a/s3_open_library.txt`（判据修复前的留痕另存
`tmp/q079a/s3_open_library.pre-aliasfix.txt`）。搜索面＝生产 `OpenLibraryProvider.search()`，
取件面＝其继承的 IA 路径（OL 只给 `ia` 编号，正文仍落 archive.org）；判据复用 S-2b 的三硬维 + 文件名维卷次。
`mathanalysis-b03` 按「分档更新」只比对不重复取件。**该档落盘 0 本。**

| book_id | 合格候选池 | `ia` 全列实况（生产只取第 0 个） | 逐件取件结果 | 该档结论 |
| --- | --- | --- | --- | --- |
| `mathanalysis-b03` | 1（通过 1） | `calculus0000apos`/`calculus01apos`/`calculus00apos`/`calculusvolmulti00apos_248`/`calcolo01apos` **共 5 个** | 前三个各只含 1 个 PDF 且全是 ACS 加密副本、文件名无 Vol.2 标记；`calculusvolmulti00apos_248` 件内 **0 个 PDF** | 无新件（已有 S-2b 件） |
| `probability-b05` | 3（通过 3） | `statisticalinfer0000geor`/`statisticalinfer0000case`/`statisticalinfer00case_450`；另一行 4 个 ia | 全部 `件内 PDF=1` 且是加密副本，或 `件内 PDF=0`；还有一行《Statistical Inference, 2nd Edn》**`ia` 全列为空** | 判得出、拿不到 |
| `linearalgebra-b06` | 零候选 | — | — | OL 无该中文行 |
| `ode-b02` | 零候选 | — | — | OL 无该中文行 |
| `ode-b04` | 零候选 | — | — | OL 无该中文行 |
| `ode-b05` | 零候选 | — | — | OL 无该中文行 |

**四条判读**：

1. **`search()` 只取 `ia` 列表第 0 个编号是缺陷**（providers/books.py:181-182）。实测多卷登记是常态
   （Apostol《Calculus》一行挂 5 个 ia、Casella《Statistical inference》挂 3 个），而第 0 个通常是 Vol.1
   或主件 ⇒ 「取首个」等于**主动放弃其它卷**。本探针把整列取回逐件判卷次才看见这件事；
   与 S-2b 的「`resolve()` 挑最大 PDF」是**同一类卷次定位缺陷的两处表现**，一并进回填建议。
2. **判据自纠第 3 处（别名裸子串假阳性）**：OL 面《Elements of statistical inference》（作者 Huntsberger）
   被判 **通过**——因为别名 `berger` 是 `Huntsberger` 的子串。作者维是口径 6 的硬约束，假通过等于直接放行错书。
   已改为 `author_hit()`：**拉丁别名要求词边界、CJK 别名保持子串**（中文名在字段里常带「·」等分隔），
   离线 9 例校验：`Huntsberger`/`Abraham Schwartz` 归零，`Casella, George`/`史蒂芬 H.斯托加茨`/
   `И·B·普罗斯库烈柯夫; 周晓钟` 等真命中全部保留。本轮未造成误落盘（该候选只有加密件），
   但上表按修复前判据留痕，故保留 `pre-aliasfix` 副本。
3. **OL 的价值是书目登记面，不是第四条下载渠道**：它给出的作者字段、多卷 `ia` 清单、页数中位数
   都比 IA 的 solr 面整齐，但**正文可达性完全等于 IA 的开放件**——本档 3 本 通过 候选无一例外落在
   加密副本/0 PDF/无 ia 三种形态上。`probability-b05` 那行《Statistical Inference, 2nd Edn》是「判得出、拿不到」的典型。
4. **中文行 4/4 零候选**，与 IA 面同源（OL 的书也靠 `ia` 托管）⇒ 中文译本在「IA + OL」这一族里没有覆盖面，
   只剩 libgen 人工指引与 GitHub 整库丛书两条路（后者正是 S-4 要量的）。

## S-4 证据（GitHub 登记面逐本实测，2026-10-23）

探针＝`tmp/q079a/s4_github.py` → `tmp/q079a/s4_github.txt`。判据层沿用主计划 W-5g 的 `tmp/q079/w5_github5.py`
（登记表 `REPOS`、`needles()` 书名/别名钥匙、`infer_lang()` 文件名推语言），卷次与作者维复用 S-2b 的
`vol_ok_name()`/`author_hit()`。形态＝**先知道仓库、再扫库内文件名**（W-5 已判废「按类别词搜仓库」）。
**该档落盘 0 本。**

扫描面与配额（每库 2 次 API：`/repos` + `/git/trees?recursive=1`；raw HEAD 与下载不占 API 配额）：

| 库 | 分支 | 库内 PDF | 树截断 | 本轮 6 本命中 |
| --- | --- | --- | --- | --- |
| `apachecn/huazhang-math-book` | master | 74 | 否 | 0 |
| `ailyanlu1/math-1` | master | 11 | 否 | 0 |
| `TapXWorld/ChinaTextbook` | master | 1905 | 否 | 0 |
| `xitongsys/ML` | master | 11 | 否 | 0 |
| `Dujltqzv/Some-Many-Books` | main | 109 | 否 | 0 |
| `xhr0804/PDFbooks` | master | 21 | 否 | 0 |
| `wx-chevalier/Mathematics-Notes` | master | 35 | 否 | 0 |
| `undefinedXD/RenJiaoMathPDF` | main | 10 | 否 | 0 |
| `LYUGUISONG/Textbooks` | main | 32 | 否 | 0 |
| `xiaopangF/MathRAG` | main | **0** | 否 | 0 |

合计扫描 **2208 个库内 PDF 文件名**，六本（含只比对行）全部**零命中行**。匿名 core 配额：开跑 `remaining=47` →
扫完 `remaining=27`（与 10 库×2 次吻合）。

**正向对照（证明判据层没坏）**：拿 W-5g 已知命中的 `ode-b01` 作控制样本，在同一棵 `huazhang-math-book` 树上
重跑同一套钥匙匹配 → 仍命中 `13-微分方程与边界值问题原书第五版.pdf`（经**别名表**，书名钥匙不中）。
所以本轮的六个「零命中」是真结论，不是匹配器失灵。

**五条判读**：

1. **命中率取决于登记表覆盖面，不取决于学科**：同一批 10 库在 W-5g 对基准集命中 6/26，本轮对 C 档 6 本
   命中 0/6。差别只在「有没有人把这本中文丛书整库上传」⇒ 缺口账要落在**登记表扩容**，重复扫同一批库不会有新收益。
2. **大库不等于够用**：`ChinaTextbook` 1905 个 PDF（K12 为主）、`Some-Many-Books` 109 个，对这四门课程的
   专业教材/习题集零覆盖。以文件数量估渠道价值会严重高估。
3. **`xiaopangF/MathRAG` 库内 PDF＝0**：上一轮它是 403，当时归因给匿名配额耗尽；本轮 200 且树里确实没有 PDF
   ⇒ 该库**本身没有 PDF 载荷**。登记表面数据必须带「库内文件类型分布」，否则空库会被当成「未扫到」反复重试。
4. **W-5g 第 4 条的 caveat 收口**：上轮 4 库 403（`wx-chevalier`/`undefinedXD`/`LYUGUISONG`/`xiaopangF`）当时
   只能引用 W-5c 的结论；本轮四库全部扫成（35/10/32/0 个 PDF），本书命中均为 0 ⇒ 「4 库未真正扫到」这条不再是悬案。
5. 另记：`repository search` 形态虽已被 W-5 判废，但**逐本书名**那一版探针（`w5_github2.py`）当时被一次
   `SSL UNEXPECTED_EOF` 打断、从未复跑 ⇒ 本格由 S-4b 补测，见下节。

## S-4b 证据（逐本书名 × repository search 复跑，2026-10-23）

探针＝`tmp/q079a/s4b_github_search.py` → `tmp/q079a/s4b_github_search.txt`，补的是 W-5 里**唯一没跑成的格子**
（`w5_github2.py` 被 SSL 中断未复跑）。形态：按书名逐本搜仓库 → 排除 S-4 已扫的 10 库 → 对新书库（每本最多 3 个）
扫树并跑同一套判据 → 命中才 HEAD 判可达、按「每本一件」实落。`search` 匿名配额 10/分，检索词间隔 6.5s。
**该档落盘 0 本。**

| book_id | 逐本搜库返回 | 扫到的新书库实况 | 命中/落盘 |
| --- | --- | --- | --- |
| `mathanalysis-b03` | `Apostol Calculus` total_count=**11**；中文混合词 0 | `ProFatXuanAll/Tom-Apostol-Calculus`(63KB,**PDF=0**)、`luifrancgom/solutions_calculus_vol_1_2th…`(PDF=0)、`mikbalyilmaz/calculus`(4.3MB,PDF=0) | 0 / 0 |
| `linearalgebra-b06` | `线性代数习题集` total_count=**22** | 返回的前几名是 `fighting41love/funNLP`(NLP 语料)、`cirosantilli/x86-bare-metal-examples`、`cirosantilli/china-dictatorship`(政治宣传库) —— **全是噪音** | 0 / 0 |
| `probability-b05` | `Casella Statistical Inference` total_count=**18** | `SaiSampathKedari/Statistical-Inference-Theory`(29 PDF，全是讲义/题解)、`brynhayder/statistical_inference`(6 PDF，notes) | 0 / 0 |
| `ode-b02` | `微分方程动力系统与混沌导论` total_count=**8** | 中文书名返回同样落进 `china-dictatorship`/`.github` 交流地等噪音库；`pxvr-official/1` HTTP=403 | 0 / 0 |
| `ode-b04` | `非线性动力学与混沌` total_count=**9**；`Strogatz 非线性动力学` total_count=1 | 三个候选库全部 HTTP=403（配额已耗尽） | 0 / 0 |
| `ode-b05` | `Schaum 微分方程`、`Bronson 微分方程 习题` 均 total_count=**0** | 无新仓库可扫 | 0 / 0 |

配额轨迹：开跑 `core remaining=22 search remaining=10` → 收尾 `core remaining=0`。后半程（`ode-b04` 的 3 库与
`ode-b02` 的 1 库）因此 403 未扫，**归因是匿名 core 60/时被 S-4（20 次）+ S-4b（22 次）用尽，不是库不可达**。

**三条判读**：

1. **W-5 的「repository search 判废」理由要改写**：类别词确实 `total_count=0`，但**逐本书名是有返回的**
   （8~22 条）。问题不在搜不到库，而在**搜到的库不是书的载体**——Apostol 相关三个库全是 `PDF=0` 的笔记/题解库，
   Casella 相关库里的 PDF 是讲义。⇒ 判废结论维持，但理由要写成「命中率高、载体率低」，
   并且**「有人为这本书建了 repo」这件事本身可以当书目发现线索**（尤其题解、勘误、章节名）。
2. **中文书名 × GitHub 搜索的噪音结构稳定复现**：`线性代数习题集`/`微分方程…导论`/`非线性动力学与混沌`
   返回的前几名都撞进 `cirosantilli/china-dictatorship`、`gege-circle/.github` 这类政治/交流地仓库
   ——与 W-5 第 1 条「命中的是无关政治仓库（噪音）」同源。⇒ 中文检索词在这一面**必须先做库内容类型过滤**
   （库里有没有 PDF、PDF 命名形态），否则任何「按书名搜库」的自动化都会取到垃圾。
3. **配额是这一面的硬约束，且本轮用实测把它量化了**：10 库扫树＝20 次 core，逐本搜库 6 本×(1~2 词)＋候选库
   扫树＝22 次，合计 42 次就把匿名 60/时 打到 0，导致后两本的部分库未扫。这条与 Q79-l（登记式检索需要 token）
   直接对上，**本轮不再重试**，把「需要 GitHub token 才能规模化」作为回填要求。

## S-5 缺口账（逐本 × 渠道，2026-10-23）

| book_id | `libgen_li` | `internet_archive` | `open_library` | GitHub 登记面 | 其他面 | 本行档位 |
| --- | --- | --- | --- | --- | --- | --- |
| `mathanalysis-b03` | 三要素齐，仅人工指引（Vol.2 独立条目 138341856） | **实落 1 件**（S-2b，判据＝待目检） | ia 全列 5 个，逐件皆加密/0 PDF | 零命中 | — | **有实物待目检** |
| `linearalgebra-b06` | 三要素齐，仅人工指引（138718424，ed2k 5,683,375B） | 零候选 | 零候选 | 零命中（逐本搜库撞噪音库） | — | **只剩人工指引** |
| `probability-b05` | 三要素齐，仅人工指引（148406354，ed2k 8,806,983B） | 通过 1 件，仅 `*_encrypted.pdf` | 同左（ia 3 个全加密/0 PDF） | 零命中（搜到的是讲义/题解库，PDF 非本书） | **课程页托管件 HEAD=200，9,329,390B**（`pages.stat.wisc.edu/~shao/stat610/`，本轮只复证可达、未取） | **有可达未取面，待裁 Q79A-e** |
| `ode-b02` | 三要素齐，仅人工指引（138706125，页数字段为 0） | 零候选 | 零候选 | 零命中 | — | **只剩人工指引** |
| `ode-b04` | 三要素齐，仅人工指引（145852822，机工 2017） | 零候选 | 零候选 | 零命中（3 候选库 403＝配额耗尽） | — | **只剩人工指引** |
| `ode-b05` | **零候选**（4 条检索词只有英文 Easy Outline） | 零候选 | 零候选 | 零命中（`Schaum 微分方程`/`Bronson 微分方程 习题` total_count=0） | — | **全网无货，缺口** |

**四门课程 26 行收口数**（语言维按 `docs/knowledge/math-advanced/*.json` 的 `language` 字段实读，
含 `textbook_ref`/`exercise_ref`/`parallel_ref` 三处引用位）：**26 行＝中文 21 行 + 英文 5 行**，
「26」不是中文版本数，是四门课程的**全部书目行数**。

- 有实物 **21 行**（中文 17 ＋ 英文 4）＝ A 档 `owned` 17（**早已在 `raw/` 的存量**，中文 16＋英文 1）
  ＋ B 档本轮前落盘 3（`mathanalysis-b02`、`ode-b03`、`ode-b01`）＋ 本轮落盘 1（`mathanalysis-b03`）。
  ⇒ 其中只有 **4 行是探索桶里的新件**（未登记），另 17 行是既有库存。
- 其中**待用户目检 2 行**：`ode-b01`（GitHub 替代版次、纯扫描）与 `mathanalysis-b03`（IA 件，作者字段空）。
- 缺口 **5 行**＝**中文 4 行**（`linearalgebra-b06`、`ode-b02`、`ode-b04`、`ode-b05`）＋
  **英文 1 行**（`probability-b05` Casella & Berger，属「可达未取型」而非无货）；本轮**严格按口径 6
  全维「通过」的自动落盘＝0 本**（唯一新增件走的是「待目检」通道）。
- 分渠道自动可取数：libgen 0（边界禁自动落盘）、IA 1（待目检）、OL 0、GitHub 0。
- **口径 6（版次降级）的净收益实测＝1 行**：`ode-b01`（书行第 11 版 ↔ 华章丛书上传的第 5 版）。
  放宽是单向的——只放行「同语言不同版次」，`ode-b05` 那种「只有英文原版」被语言硬约束挡住，不因降级而入库。

## S-6 第五档判读与回填建议

**第五档＝「渠道判得出、但本轮不能或不能自动取」的行**，本轮实测下来它由三种性质组成，处置方式各不同：

1. **人工指引可执行型**（`linearalgebra-b06`、`ode-b02`、`ode-b04`）：libgen 三要素齐（来源页 + ed2k 精确
   文件名/字节/md5），缺的只是 BT/ed2k 客户端这一层执行手段。⇒ 归 Q79A-c/Q79-h 裁决；**不需要再探测新站**。
2. **可达未取型**（`probability-b05`）：大学课程页托管件 HEAD 复证 200/9,329,390B 仍然在位（W-5 记录的同一件，
   跨 3 天可达）。它的授权状态与 IA 用户上传件、GitHub 整库丛书同属「用户上传的在版权期扫描件」这一类
   （W-5 第 5 条已要求把这一类扩容），而 GitHub 那部分用户已裁可自动下载、其余两面**仍待裁** ⇒ 本轮只取证不落盘，
   登记为 Q79A-e。
3. **真缺口型**（`ode-b05`）：四渠道 × 十余条检索词全数零候选，英文原版有货但语言硬约束排除。
   ⇒ 这一行不是渠道问题，是**登记面/书目数据问题**（`original_title` 与 `isbn` 全空，见「核对注记」）。

**回填主链合入轮的建议（本轮零改码，逐条都有上文实证）**：

| # | 缺陷/需求 | 实证位置 |
| --- | --- | --- |
| 1 | IA `resolve()`「挑最大非 private PDF」在多卷合件里必拿错卷；应接 `file_keywords`/文件名卷次判定 | S-2 证据 1 |
| 2 | OL `search()` 只取 `ia` 列表第 0 个编号＝放弃其它卷 | S-3 证据 1 |
| 3 | 元数据 `volume` 字段（`calculus01apos`＝'1'）未被任何判据使用 | S-2 证据 1 |
| 4 | 作者别名匹配需**拉丁词边界**（`berger` ⊂ `Huntsberger` 假通过） | S-3 证据 2 |
| 5 | 卷次判据需空格归一 + 紧凑两种形态（`2Ed Vol2.pdf` 无空格） | S-1 证据 4、S-2b |
| 6 | 内容级核验需带作者与语言维度（Q79-m）；华章类纯扫描件无文本层，`verify_content` 默认放行 | S-4 + W-5g 第 3 条 |
| 7 | 登记式检索规模化需要 GitHub token（本轮匿名 60/时 被 42 次调用打满）；登记表需带「库内文件类型分布」字段 | S-4b 判读 3、S-4 判读 3 |
| 8 | 中文译本行必须补 `original_title`/`isbn` 数据面，否则书名硬约束无法规模化成立 | S-5 第五档 3 |
| 9 | 清单型载体要走「清单正文 → 库内件」两段匹配：件名是无语义编号（`m(NN).pdf`）时，扫库内文件名必然零命中 | S-7 判读 2、S-7b 判读 1 |
| 10 | 两段匹配的书名维要升级为**整题名相似度 + 作者维硬判**；核心词整行匹配会把同主题错书洗成通过（连卷次维都会跟着误判） | S-7b 自纠 2 |
| 11 | `verify_content` 的基准标题**不得包含候选自身的线索**（锚文本/件名），否则自我循环验证恒 1.00；有文本层的清单件上它确实能判出错书 | S-7b 自纠 3 |
| 12 | 清单链接必须逐条 HEAD 复证存在性（fork 抄清单不抄件，实测 4 条 404） | S-7b 判读 5 |
| 13 | 书目补齐面必须按**载体类型**过滤（Crossref `type=monograph`／OpenAlex `type=book`），否则书评与预印本会以题名 sim=1.00 假通过 | S-8 判读 3/4 |
| 14 | 作者维只能在 `authorships`/`author` 字段里判，**不得把题名并入被检文本**（`Apostol-Bernoulli` 型以人名命名的专名会假命中） | S-8 判读 4 |
| 15 | OA 面的 `pdf_url` 必须逐条 HEAD 复证；`oa_status=bronze` 默认按「出版社预览端点、不可自动取」处理 | S-8 判读 2 |
| 16 | 论文行接 OpenAlex 补**题名/年份/被引**与 `oa_status`/`license` 授权留痕；arXiv 自家 DOI 形态 `10.48550/arXiv.<id>` 可直查单件端点 | S-8 判读 1 |

## S-6 其他渠道探测的范围声明

用户要求「在这个基础上再探索其他渠道」，本轮把「其他渠道」限定为**不越既有边界的取证**：

- **做**：复证仓库内已登记的 URL（`probability-b05` 的课程页托管件 HEAD），以及出版社/作者官网的可达性
  （`mheducation`、`pearson` 产品页 HEAD 200，但只有书目信息、无 PDF）——按口径 7 官网只作登记线索、不立渠道。
- **不做**（边界已裁，逐条对应）：影子书库其他镜像与 Anna's Archive/Z-Library（`RETIRED_PROVIDERS`，维持退役）；
  借阅制与 DRM（IA `*_encrypted.pdf`、HathiTrust）不绕过；BT/ed2k/TOR 客户端面待 Q79A-c 裁决；
  网盘与课程群资源只作为人工指引记录形态，不进自动化。
- 因此本轮**没有新增渠道**，新增的是对第五档三种性质的分型与一条可达性复证。
  是否解禁第 2 类（用户上传托管面统一按 GitHub 同等待遇）属用户裁决，登记为 Q79A-e；
  口径 8（渠道集冻结）在上一轮已提交，本轮数字（三渠道自动可取 1/6、且那 1 本还是待目检）继续支持冻结判断。

## S-7 证据（GitHub「清单型载体」探测，2026-10-23 用户追加指令）

用户指令：「继续找看看有没有合适的渠道，或者说 GitHub 上有没有已经整理好的清单」。
探针＝`tmp/q079a/s7_gh_lists.py` → `s7_gh_lists.txt`。形态与前两档不同：S-4 是**先知道仓库再扫库内文件名**、
S-4b 是**按书名**搜库，本档**按清单词搜库**，找的是「别人已经整理好的索引文件」本身，查三件事：
清单正文是否提到本轮目标书 → 提到时给的链接形态 → 清单库自己带货能否对上。开跑配额 core 56、search 10。

① **清单词 × repository search（8 词）**：**6 个词 `total_count=0`**，其中**中文清单词全灭**
（`数学教材 pdf 书单 整理`、`数学 书单 教材 清单`、`数学分析 高等代数 常微分方程 教材 pdf`、
`研究生 数学 教材 网盘 清单`、`书籍清单 数学 pdf 下载`）＋ 英文混合词 `math books list pdf awesome`＝0；
只有两个纯英文词有返回：`mathematics textbooks list`＝4、`awesome-math-books`＝7。

② 9 个候选库扫树（每库 2 次 core，合计 18 次，收尾 core 38）——**清单库的两种形态实测**：

| 库 | 星 | 库内文件 | 库内 PDF | 形态 |
| --- | --- | --- | --- | --- |
| `valeman/Awesome_Math_Books` | **7397** | 3 | **0** | 纯清单（README 55.6KB，指向外部） |
| `manjunath5496/Awesome-Math-Books` | 92 | 255 | **254**（库 754MB） | 清单＋带货 |
| `anhntbk08/Awesome-Math-Books` | 10 | 36 | **35**（库 328MB） | 清单＋带货 |
| `Aryia-Behroziuan/References` | 75 | 1 | 0 | 纯清单 |
| `L-Kh-Hovhannisyan/Awesome-math-books` | 3 | 1 | 0 | 纯清单 |
| `fancymanifold/math-and-phys-textbooks` | 11 | 1 | 0 | 纯清单 |
| `esahione/math-and-physics-book-list` | 1 | 1 | 0 | 纯清单 |
| `dit7ya/awesome-mathy-machine-learning` | 9 | 1 | 0 | 纯清单（ML 向） |
| `lonlonago/second-hand-elementary-mathematics-…` | 0 | 11 | 0 | 小学四年级教材数据集广告库（噪音） |

③ **清单正文对 6 本的提及**：`mathanalysis-b03` 74 次（**钥匙 `calculus` 太松**，多数是泛指 calculus 书目，
见 S-2b 判读 3）、`probability-b05` **1 次**、**4 本中文行（`linearalgebra-b06`/`ode-b02`/`ode-b04`/`ode-b05`）0 次**。
链接形态计数（同一行可多形态）＝`GitHub域内 36`、`IA 18`、`其它HTTP 7`、`无链接（纯书名条目）15`、`第三方HTTP直链 1`。

④ **这些清单库自己的库内 PDF 文件名匹配＝0 命中**（含 254 个 PDF 的 `manjunath5496`），
判据与 S-4 同一套（书名/别名钥匙 + 语言 + 文件名维卷次 + 作者）。

**四条判读**：

1. **「已整理好的中文数学书单」不在 GitHub repository search 这一面**：中文清单词 5/5 零返回，而 S-4b 用
   中文**书名**能搜到 8~22 条（全是噪音库）⇒ 这面的中文语料只有「书名」没有「清单」，
   指望在 GitHub 上找到一份可解析的中文教材索引**本轮证否**（不是没找到，是这一面对中文清单词不给返回）。
2. **清单的主要产出是「把书映射回已知渠道」，不是新渠道**：36 条 GitHub 域内链接里多数指向清单库自己的
   `books/*.pdf`，18 条指向 archive.org（=已扫面）。⇒ 清单的真实价值在**书目数据面**（书名＋作者＋版次＋链接
   四元组可结构化抽取），正对上 S-6 回填建议 8（中文行需补 `original_title`/`isbn`）——**当数据源比当下载渠道值钱**。
3. **「清单＋带货」库是登记表扩容的现成候选**：`manjunath5496`（254 PDF/754MB）、`anhntbk08`（35 PDF/328MB）
   是本轮新出现的载体形态，对基准 6 本零命中，但按 S-4 判读 1 的结论（命中率取决于是否有人整库上传该书），
   这两库应进主链合入轮的登记表候选清单；`dit7ya`/`lonlonago` 这类「库内 1 文件」的广告/数据集库要在校验里排除。
4. **唯一一条对目标书的 GitHub 域内线索是 `probability-b05`**（Casella & Berger《Statistical Inference》，
   缺口账里的「可达未取型」）出现在 `manjunath5496/Awesome-Math-Books` 的 README——而同一库 254 个库内 PDF
   的文件名匹配是 0 命中 ⇒ 该链接要么指向别的库、要么件名不含书名。**逐条解析与可达性复证见 S-7b**，
   本轮按口径 7（GitHub 上传仓库可经新链路下载）只对 GitHub 域内链接实落，网盘/第三方站链接一律只记录不下载。

## S-7b 证据（清单线索逐条解析 + 可达性复证，2026-10-23）

探针＝`tmp/q079a/s7b_list_links.py` → `s7b_list_links.txt`（**同目录留了两版的输出**，第 1 版的整批 404 见下自纠 1）。
形态＝把 7 份清单的 README 逐行按目标书钥匙筛出提及行 → 链接归一（`blob`→`raw`）→ HEAD 判状态/精确字节/
是否 LFS 指针 → 达标准的按口径 7 用生产件实落。**该档净落盘 0 本（误落 2 件已删）。**

**三处自纠（全是探针/判据缺陷，非渠道缺陷）**：

1. **URL 正则不吃括号 ⇒ 整批假 404**：`manjunath5496` 的件名是 `m(23).pdf` 这种括号形态，
   第 1 版把 `https://…/m(23).pdf` 截成 `…/m(23`，于是 `is_pdf=False`、HEAD 全批 404，整库被误标 `拒-非pdf`。
   已改 `trim_unbalanced()`（只剥**未配平**的右括号，真件名的配平括号保留）。
2. **清单正文的书名维用了核心词 ⇒ 命中同主题别的书，并误落 2 件**：筛提及行用的是 `calculus`、
   `statisticalinference` 这类钥匙（S-2b 判读 3 早记过「书名核心词太松」），整行一match 就进候选池。
   更糟的是**作者维三态被我误用**——清单行里没有目标作者时我给了「待目检」并据口径 7 落盘，
   而 S-2b 的定义里「待目检」只限「作者字段整体为空**且**姓名见于题名字符串」；锚文本本身就是完整题名、
   里面没有 Apostol/Casella ⇒ 正确判定是**拒**。两件已删除，指纹留证：
   - `m(36).pdf` 4,656,533B／477 页／文本层 735,602 字符，sha256 `e82db385…c018aece`、md5 `531b35f0…236458a1`
     锚文本＝《Calculus For the Life Sciences: A Modeling Approach, Volume II》——**不是 Apostol《Calculus》Vol.2**
     （`卷次=命中 ['volume ii']` 反而通过，说明卷次维会把错书进一步洗白）。
   - `m(23).pdf` 6,517,420B／242 页／文本层 334,586 字符，sha256 `d82dc4bf…56f28d8a`、md5 `7ddc4bfc…83af7d4b`
     锚文本＝《Statistical Inference For Everyone》（Brian Blaiss）——**不是 Casella & Berger**。
3. **`verify_content` 的期望标题里塞了候选自身的锚文本 ⇒ 自我循环验证**：第一件 score=1.00「标题匹配」
   就是这么来的（基准里含候选书名，首页当然匹配自己）。基准只能用登记行的题名/别名。
   顺带一个正面样本：第二件即使带上被污染的基准仍判 `False/0.42`，且首页片段直接露出真书名
   `B R I A N B L A I S S TAT I…` ⇒ **内容级核验在这一面第一次真正生效**（S-2/S-4 的纯扫描件无文本层时它只能放行，
   W-5g 第 3 条与 Q79-m 的顾虑在这类**有文本层**的清单件上不成立）。

**五条判读**：

1. **清单库的件名是无语义编号，书名只写在正文 ⇒ S-4 的「扫库内文件名」在这类载体上必然零命中**。
   `manjunath5496` 库内 254 个 PDF（`m(NN).pdf`/`pg(NN).pdf`/`c(NN).pdf`），S-7 ④ 的文件名匹配 **0 命中**，
   而同一份 README 里确有 30+ 条指向这些件的链接与书名对应。⇒ 取件必须走
   **「清单正文 → 库内件」两段匹配**，这与 S-6 回填建议 2/3 同属「书目信息与载体分离」，但机制不同：
   不是卷次字段没用上，是**命名与信息分居两个文件**。
2. **两段匹配的书名维必须升级**：核心词整行匹配在同主题书目里区分度为零（本轮实证＝落了 2 本错书）。
   正确判据＝**清单锚文本 vs 登记题名的整题名相似度** 叠加 **作者维硬判**（锚文本/行内无目标作者即拒），
   件名与卷次只作辅助。
3. **中文行在清单面仍零收益**：4 本中文行在 7 份清单里 **0 提及**；非 GitHub 链接计数＝`IA 19`、
   `第三方站 7`、`网盘/mega 2` ⇒ 清单把我们**指回已扫过的面**，没开出新面（与 S-7 判读 2 一致）。
4. **`probability-b05` 的缺口性质不变**：清单里指向的 GitHub 件不是本书；实测在位的可达件仍是那一个
   wisc 课程页托管件（9,329,390B）⇒ 该行继续挂 Q79A-e，清单面不改变结论。
5. **清单的在位性不可信**：`anhntbk08` 的 4 条链接全部指向 `manjunath5496` 且 HEAD=404（fork 抄清单不抄件）
   ⇒ 登记式检索**必须逐条 HEAD 复证**，不能把清单当存在性证明。

**边界复核**：该档零 DB 写、零登记；网盘/IA/第三方站链接一律只记录不下载（Q79A-e/Q79-h 未裁）；
误落 2 件已删，探索桶回到本轮唯一合法件（`mathanalysis-b03` IA 件）。

## S-8 证据（书目/OA 聚合面只读探针，2026-10-24 用户指令「开跑 S-8 只读探针」）

**动机**：知识正本的 `isbn` 字段实测**全空**（4 个课程 JSON 里 0 处出现）、`original_title` 也全空 ⇒
所有检索只能拿书名做模糊匹配，判定天花板就是「待目检」。S-8 要量三件事：ISBN 能从哪些面补到、
补到的可信度多高；OA 聚合面（OpenAlex）对**教材**与**论文**各有多大用；IA `advancedsearch`
按 ISBN/identifier 检索的候选质量是否优于现在的书名面。

**机器侧阻塞（本轮实测，属环境不属代码）**：`settings.proxy = http://127.0.0.1:7890` **无进程在听**
（TCP ConnectionRefused／WinError 10061）；httpx 默认 `trust_env=True` 会继承这个死代理 ⇒ 出站全 10061
（与 `mathadvanced-b19` 历史下载失败同因）。直连（`trust_env=False`）可达性分化实测：

| 面 | 直连结果 | 本轮 |
| --- | --- | --- |
| `api.crossref.org` | 200／0.7s | 可测 |
| `api.openalex.org` | 200／1.6s | 可测 |
| `openlibrary.org` | ConnectTimeout | **未测**（需代理） |
| `www.googleapis.com`（Google Books） | ConnectTimeout | **未测**（需代理） |
| `archive.org`（`advancedsearch`） | ConnectTimeout | **未测**（需代理） |

⇒ 探针按直连跑（TLS 校验仍 `settings.tls_verify=True`），偏差写进两份证据头
（`tmp/q079a/s8a_isbn.txt`、`s8b_openalex.txt`）。**IA 面与两个中文覆盖主力的书目面本轮无法测**，
需代理复活后补跑；「ISBN 补齐率」的总结论本轮**不下**。

### ① ISBN 补齐面（`tmp/q079a/s8a_isbn.py` → `s8a_isbn.txt`／`.json`，26 行 × 3 面）

- **Crossref**：通过 1／待核 3／零候选 22。唯一「通过」＝`ode-b03`（Teschl《Ordinary Differential Equations
  and Dynamical Systems》，`type=monograph`、DOI `10.1090/gsm/140`、**带 4 个 ISBN**）；
  `probability-b05` 拿到 `type=monograph`、DOI `10.1201/9781003456285`、ISBN `9781003456285`
  （Chapman & Hall/CRC 2024 再版，与登记行的 Cengage 2nd ed **出版社不符** ⇒ 被「出版社佐证」压成待核）。
- **中文 21 行全零候选**：Crossref 没有中文译本教材的书目，返回的是中文**期刊论文**噪音
  （如 `linearalgebra-b06` 的最佳返回是「俄罗斯高等教育现状及发展趋势」，`type=journal-article`）。
- **判据缺陷（本轮第 7 处）**：Crossref 不按 `type` 过滤会被**书评**洗成假命中——
  `mathanalysis-b02/b03` 的最佳返回是《Canadian Mathematical Monthly》上一篇 Apostol《Calculus》的**书评**
  （`type=journal-article`、ISBN 空、题名 sim=1.00、作者命中）⇒ 不过滤就会把假 ISBN 回填进 `qt_books`。

### ② OA 聚合面（`tmp/q079a/s8b_openalex.py` → `s8b_openalex.txt`／`.json`）

- **教材面 26 行**：通过 1／待核 3／零候选 22；54 条候选的 `type` 分布＝article 29、preprint 10、
  dissertation 8、**book 6**、conference-paper 1 ⇒ OA 聚合面对教材几乎无用。
- 唯一「通过」＝`probability-b05`：`type=book`、sim=1.00、作者 George Casella + Roger L. Berger、
  `is_oa=True`、**`oa_status=bronze`**、`pdf_url` 指向 T&F 的
  `api.taylorfrancis.com/content/books/mono/download?identifierName=doi&…`。
  **HEAD 复证＝302 → S3 `…/9781003456285/…/preview` → 403 `application/xml`**（只 HEAD、未取正文）
  ⇒ 「`pdf_url` 非空」不等于可下载，bronze 面给的是**出版社预览端点**。
  **教材面可下载命中实测＝0/26。**
- **判据缺陷（本轮第 8 处）**：`mathanalysis-b02/b03` 命中 arXiv 预印本《Parametric kinds of generalized
  **Apostol**-Bernoulli polynomials》（`pdf_url=arxiv.org/pdf/2110.09411`）——作者维命中的原因是探针把**题名**
  也塞进了被检文本，而 "Apostol" 在这里是以人名命名的数学对象 ⇒ **作者维只能在 `authorships` 字段里判**。
- **论文面 5 条**（`qt_sources` 里 `channel='arxiv'` 的 distinct `book_id` + `provider_id`，只读 SELECT）：
  用 arXiv 自家 DOI 形态 `10.48550/arXiv.<id>` 直查 OpenAlex 单件端点，**5/5 命中、5/5 `is_oa=True`
  （`oa_status=green`）、4/5 给 `pdf_url`**（`mathadvanced-b20` 只有 landing page；该行历史上正是被机器验收
  判「PDF 已加密」的那本）。
- **附带查出一处数据不一致（本轮只记录不改）**：这 5 个论文 `book_id` 在 `qed_test.qt_books`
  **没有对应行**（该表只有 26 行教材、`kind` 全为空串），但 `qt_sources` 有它们的 arXiv 留痕 ⇒ **孤儿留痕**。

**四条判读**：

1. **论文侧接 OpenAlex 值得做，但增益不是新载体**：4/5 的 `pdf_url` 就是 `arxiv.org/pdf/<id>`（既有面）。
   真增益是三样现在没有的字段——**题名/年份/被引**（`qt_sources` 只有 `provider_id`，`qt_books` 里这 5 行甚至缺行）、
   **`oa_status` 与 `license`**（授权状态从「靠猜」变成「字段给的」，正对上 Q79-h 的授权留痕要求）、
   以及**非 arXiv 的 OA 位置**（green 副本若存在）。
2. **教材侧不要指望 OA 聚合面**：26 行可下载命中 0；book 型候选只占 6/54；唯一的 book 命中一复证就是 403 预览。
3. **ISBN 补齐的杠杆只在英文原版行，且必须配载体类型过滤**；**「出版社」不能当硬佐证**
   （同书再版社会变，`probability-b05` 就是被它压成待核的）。中文行要不要补、能不能补，
   取决于 OpenLibrary/Google Books 两个未测面 ⇒ 代理复活后补跑再下结论。
4. **数据面的假通过与下载面同族，而且更危险**：本轮两处（书评洗成 monograph 命中、人名撞进题名洗成作者命中）
   说明补齐/匹配面的判定顺序必须是**先过滤载体类型 → 再判作者（只在作者字段）→ 最后看题名相似度**；
   顺序反了会把噪音写成**书目事实**回填进 `qt_books`，比误落一个 PDF 更难发现（PDF 可以删，脏 ISBN 会一直被复用）。

**边界复核**：零下载（唯一一次出站复证是 HEAD，未取正文）、零 DB 写（只 SELECT `qt_sources`/`qt_books`）、
零数据根读写、零 `src/` 改动；直连偏差与三个未测面已写进两份证据头。

## 待裁项

| ID | 事项 | 建议 |
| --- | --- | --- |
| Q79A-a | `ode-b01` 已落盘件（GitHub 替代版次、纯扫描件）目检结论 | 待用户目检；不合格则该行回到 C 档计入缺口 |
| Q79A-b | 本轮实落件是否直接进 `raw/` 并写库（正式登记） | 建议**不**——正式登记须待主链合入轮经确定性服务，本轮只做可行性与目检 |
| Q79A-c | 若 S-1~S-4 后仍全数落空，是否解禁需要 BT/ed2k 客户端或 TOR 的人工指引面 | 属渠道边界裁决，随主计划 Q79-h 一并处理 |
| Q79A-d | 作者维三态能否作为口径 6 的执行细则固定下来（字段冲突＝拒；字段空但姓名见于题名字符串＝待目检、只落探索桶） | 建议采纳「冲突＝拒」为硬规则；「空+题名串命中」仅限探索桶目检面，主链仍须走百炼匹配确认 + 人工目检才可登记 |
| Q79A-e | 「用户上传的在版权期扫描件」托管面是否与 GitHub 登记面同等待遇自动落盘（本轮实证：大学课程页 `pages.stat.wisc.edu` 的 Casella & Berger 件 HEAD 200 / 9,329,390B，跨 3 天在位，**只复证可达、未取件**） | 本轮按边界**不落盘**。口径 7 只裁了 GitHub 上传仓库这一面，IA 用户上传件与课程页托管件属同类但未裁；若采纳同等待遇，则 `probability-b05` 这类「可达未取型」缺口可即时收敛，否则维持人工指引 |
| Q79A-f | 载体台账落点：用户指定记在 `knowledge/` 下（已成文 [来源载体台账](../../knowledge/source-carriers.md)），但 `docs/standards/doc-governance.md` 类目表与 `docs/index.md` 均把 `docs/knowledge/` 声明为「数据目录，**不参与文档导航治理**」。本轮按用户指令落该目录，并在门禁集合 `REQUIRED_CURRENT_DOCS` 与文档索引登记了这一行 | 需要裁「类目说明是否改」：改＝按规范走 ADR 流程修 `standards/` 类目表；不改＝台账另迁（如 `docs/trackers/`）。本轮**未动 `standards/` 文本**，只在 `docs/index.md` 的 `knowledge/` 行加了入口 |
| Q79A-g | 论文侧是否接 OpenAlex 成第二个 provider（S-8 实测：arXiv DOI 形态 5/5 命中、5/5 `is_oa`、4/5 带 `pdf_url`，并白送题名/年份/被引与 `oa_status`/`license` 授权字段） | 建议**接**，但只作**元数据与授权留痕**面，下载仍走既有 arXiv 链路（`pdf_url` 4/5 就是 arxiv.org 自己）；属 `design/` 变更且与口径 8「渠道集冻结」相冲，须与口径 8 一并裁 |
| Q79A-h | `qed_test` 库的数据不一致：5 个论文 `book_id`（`mathadvanced-b19`~`b23`）在 `qt_sources` 有 arXiv 留痕、在 `qt_books` **无对应行**（该表只有 26 行教材、`kind` 全空串） | 是否立 Defect 行排查（孤儿留痕 or 论文行只存在于生产 `qed` 库）；本轮只读记录、未改数据 |
| Q79A-i | 机器侧：`QED_PROXY=http://127.0.0.1:7890` 当前无进程在听，导致生产链路任何出站都 10061；且 `openlibrary.org`／`googleapis.com`／`archive.org` **直连不可达**（只有 Crossref/OpenAlex 可直连） | 属环境侧、归人工：代理恢复后补跑 S-8 的三个未测面（OpenLibrary/Google Books 的中文 ISBN 补齐率、IA `advancedsearch` 候选质量），在此之前「ISBN 补齐率」不下总结论 |

## 执行记录

- 2026-10-23：**S-0 完成**。`cli inventory list` 只读实读 26 行＝17 `owned` + 9 `missing`（留痕
  `tmp/q079a/s0_inventory.txt`）；QED-079 探索桶已存 4 件覆盖 3 本（`mathanalysis-b02`、`ode-b03` ×2、`ode-b01`）
  → 本轮执行名单 **6 本**（`mathanalysis-b03`、`linearalgebra-b06`、`probability-b05`、`ode-b02`、`ode-b04`、`ode-b05`）。
  立本计划为 QED-079 子任务 QED-079-A；主计划成功标准与 QED-079 行文本未改（口径变化理由见「立项理由」节）。
- 2026-10-23：**S-1 完成**（`libgen_li` 档）。6 本逐本走生产适配器 + 口径 6 判据，结果 5 本三要素齐、
  1 本零候选，**该档自动落盘 0 本**；证据与四条判读见「S-1 证据」节。本轮自纠两处探针判据缺陷
  （卷次 token 用裸数字会把 Vol.1 判成通过；作者别名缺失会把 `ode-b04` 误判零候选），
  并更正主计划 W-4b 关于 `mathanalysis-b03` 的「只有错卷」判读。零下载、零登记、零数据根写。
- 2026-10-23：**S-2 完成**（`internet_archive` 档，含 S-2b 续步）。首轮题名维卷次闸门下 **0 本落盘**，
  并自纠两处探针缺陷（待核候选被误落盘一件已删除、`.pdf.pdf` 双后缀）；S-2b 把卷次判据下移到件内文件名维、
  作者维改三态后 **落盘 1 本**＝`mathanalysis-b03`（Apostol《Calculus》Vol.2，IA 开放件 13,649,831B/696 页，
  md5 与 IA 声明逐字节相符，判据＝待目检）。其余 5 本＝4 本零候选（中文行 IA 无覆盖）+ 1 本仅 ACS 加密副本不取。
  证据与四条判读见「S-2 证据」节；卷次定位缺陷（`file_keywords` 无人填、`volume` 元数据未用）记入回填建议，本轮不改码。
  新细则登记为待裁 Q79A-d。零 DB 写、零正式登记，数据根只写本轮专属子桶。
- 2026-10-23：**S-3 完成**（`open_library` 档）。6 本逐本走生产 OL 搜索面 + IA 取件面，**落盘 0 本**
  （4 本中文行零候选；2 本的合格候选全部落在 ACS 加密副本／件内 0 PDF／`ia` 全列为空三种不可取形态）。
  两处新证据：`search()` 只取 `ia` 列表第 0 个编号＝多卷登记下主动放弃其它卷（实测一行挂 5 个 ia）；
  OL 只是书目登记面、正文可达性完全等于 IA 开放件。判据自纠第 3 处＝别名裸子串（`berger` ⊂ `Huntsberger`
  判成通过），已改 `author_hit()` 拉丁词边界 + CJK 子串并离线校验，修复前留痕另存 `pre-aliasfix` 副本。
  证据与四条判读见「S-3 证据」节。零 DB 写、零正式登记、数据根无新增件。
- 2026-10-23：**S-4 完成**（GitHub 登记面，`先知道仓库 → 扫库内文件名` 形态）。10 库全部扫成（每库 2 次 API，
  匿名 core 配额 47→27），合计 **2208 个库内 PDF 文件名**，C 档 6 本**全部零命中**、落盘 0 本。
  用 `ode-b01` 做**正向对照**（同一棵树同一套钥匙仍命中 `13-微分方程与边界值问题原书第五版.pdf`），
  证明是登记表覆盖面不足而非判据失灵；顺带收口 W-5g 第 4 条的「4 库 403 未真正扫到」caveat
  （本轮 35/10/32/0 个 PDF，其中 `xiaopangF/MathRAG` 是**空库**不是配额问题）。
  另发现 W-5 的「逐本书名搜库」探针当年被 SSL 中断从未复跑 ⇒ 补跑为 S-4b（本格结果待回填）。
  零 DB 写、零正式登记、数据根无新增件。
- 2026-10-23：**S-4b 完成**（逐本书名 × repository search，补 W-5 唯一没跑成的格子）。6 本逐本搜库**有返回**
  （total_count 8~22，仅 `ode-b05` 两条检索词为 0），但落盘 **0 本**——返回的库全是笔记/题解/语料库或政治噪音库
  （`ProFatXuanAll/Tom-Apostol-Calculus` PDF=0、`fighting41love/funNLP`、`cirosantilli/china-dictatorship`）。
  两处收口：① W-5「repository search 判废」的理由要从「搜不到库」改写为「命中率高、载体率低」，
  ② 匿名 core 60/时被 S-4(20)+S-4b(22)＝42 次调用打满（`remaining=0`），后半程 4 库 403 属**配额耗尽不是不可达**，
  未重试、按 Q79-l（需要 GitHub token）作回填要求。另据此确认中文书名在该面必须先做库内容类型过滤。
  零 DB 写、零正式登记、数据根无新增件。
- 2026-10-23：**S-5/S-6 完成**（缺口账、第五档判读与收口）。逐本 × 五面矩阵成文，26 行收口数＝**有实物 21、
  待用户目检 2、缺口 5**；本轮严格按口径 6 全维「通过」的自动落盘＝**0 本**，唯一新增件（`mathanalysis-b03`）
  走「待目检」通道。第五档分三型：人工指引可执行型（`linearalgebra-b06`/`ode-b02`/`ode-b04`，无需再探新站）、
  可达未取型（`probability-b05`，课程页托管件 HEAD 复证 200/9,329,390B 在位，**只取证未落盘**，登记 Q79A-e）、
  真缺口型（`ode-b05`，四渠道十余条检索词零候选，英文原版被语言硬约束排除 ⇒ 属书目数据问题）。
  「其他渠道」按边界收敛为**本轮没有新增渠道**（影子书库维持退役、借阅/DRM 不绕过、BT/ed2k/TOR 与网盘不进自动化），
  新增的是三型分型 + 一条可达性复证；主链回填建议 8 条成文（本轮零改码）。
  S-0~S-6 七档全走完、无跳档；收尾门禁输出见下条。
- 2026-10-23：**收尾门禁全绿**（成功标准 6）。解释器 `QED_env` 3.12：
  全量 `pytest`＝**675 passed, 1 skipped**（9 条 SQLAlchemy 3.12 datetime DeprecationWarning，属既有噪声）；
  `ruff check src tests scripts`＝All checks passed；`qed-tracker --version`＝`qed-tracker 0.5.0`；
  `catalog list` 冒烟＝`["math-qe"]`；`tests/test_documentation.py`＝**9 passed**；`git diff --check` 无空白错误。
  边界复核：本轮**零 `src/` 改动、零 DB 写**，数据根新增仅专属子桶 1 件
  （`tmp/qed-tracker/evaluation/QED-079-A/mathanalysis-b03__IA-…Calculus_2Ed_Vol2.pdf`），`raw/`、`parsed/` 零读写；
  探针与取证文本全部在仓库 `tmp/q079a/`（[ADR 0011](../../adr/0011-artifact-placement-hygiene.md)）。
  收口未执行：待用户裁 Q79A-a（两件落盘件目检）、Q79A-d、Q79A-e 与口径 8，并确认「已收口口径归并
  `docs/design/download-pipeline.md`」的授权（属 `design/` 变更，须先经用户同意），随后走 `qed-closeout`。
- 2026-10-23：**S-7/S-7b 完成**（用户追加指令「继续找渠道，看 GitHub 上有没有已整理好的清单」，新开档位）。
  清单词搜库 8 词：**6 词 `total_count=0`、中文清单词 5/5 全灭**，只有两个纯英文词有返回（4 与 7 条）；
  取 9 个候选库扫树，认出两种载体形态——纯清单（`valeman/Awesome_Math_Books` 7397 星、库内 PDF=0）与
  **清单＋带货**（`manjunath5496` 254 PDF/754MB、`anhntbk08` 35 PDF/328MB）。
  对目标书的收益：**4 本中文行在所有清单里 0 提及**，非 GitHub 链接计数 `IA 19 / 第三方站 7 / 网盘 2`
  ⇒ 清单只把我们指回已扫面，**本轮没有因清单面新增渠道**；但清单库的件名是无语义编号，
  S-4 那种「扫库内文件名」在这类载体上实测 0/254 命中 ⇒ 新增「两段匹配」需求（回填建议 9~12）。
  **判据自纠三处（本轮第 4~6 处）**：URL 正则不吃括号造成整批假 404；清单正文用核心词匹配 + 作者维三态误用
  ⇒ **误落 2 件错书**（《Calculus For the Life Sciences Vol.II》被当成 Apostol Vol.2、
  《Statistical Inference For Everyone》被当成 Casella & Berger），**已删除、指纹留证**；
  `verify_content` 基准里塞了候选自身锚文本＝自我循环验证。桶内回到本轮唯一合法件（IA Apostol Vol.2 待目检），
  该档净落盘 **0 本**、`probability-b05` 缺口性质与 Q79A-e 归属不变。零 DB 写、零登记、只读 raw 面（零 API 配额）。
- 2026-10-24：**载体台账成文**（用户指令「把这些结构记录下来，后续可以人工确认，值得记一个文本在 `knowledge/` 目录下」，
  随后要求瘦身：「有用的主要是表 2 载体登记，低优先以下的删除不要，整个文档只要重要的部分，表 1 不重要」）。
  新建 [来源载体台账](../../knowledge/source-carriers.md)，最终形态三节：**载体登记**（只留有收益的
  `valeman`／`manjunath5496`／`anhntbk08` 三库，其余 6 库压成一句「库内 1~11 文件、PDF=0、已排除不再复访」）、
  **结构结论** 5 条（件名无语义 ⇒ 两段匹配、纯清单 ⇒ 只当书目数据源、中文清单词 5/5 零返回、
  清单不能当存在性证明 ⇒ 逐条 HEAD、书名维要整题名相似度＋作者硬判）、**复证与守则**
  （括号归一规则、LFS 指针判据、配额与 403 归因、新载体必带库内文件类型分布）。
  已按用户判定删除：逐本靶单行结论表、人工确认队列表、错书指纹明细表（指纹缩为结论 5 的佐证）、档位词口径——
  这些事实仍在本计划「S-5 缺口账」「待裁项」「S-7b 自纠」三节，台账只留指针。
  同步改动：`docs/index.md` 的 `knowledge/` 行加入口并刷新 `最后更新`；门禁集合
  `tests/test_documentation.py::REQUIRED_CURRENT_DOCS` 加该文件（`docs/` 下 md 必须显式登记，且禁 `README.md`）。
  落点与 `knowledge/` 类目声明（「数据目录，不参与文档导航治理」）冲突，未动 `standards/` 文本，登记为 Q79A-f。
  本轮台账只承载**载体侧事实**，`src/` 零改动、零 DB 写、零正式登记。
- 2026-10-24：**S-8 只读探针完成**（用户指令「开跑 S-8 只读探针」，量 ISBN 补齐率／OpenAlex OA 命中率／
  IA `advancedsearch` 候选质量）。**三个面只测到两个**：`settings.proxy`（127.0.0.1:7890）实测无进程在听
  ⇒ 出站全 10061，直连可达性分化为 Crossref/OpenAlex 200、OpenLibrary/Google Books/archive.org ConnectTimeout
  ⇒ 探针改走直连 `trust_env=False`（TLS 仍校验），IA 面与两个中文书目面**未测**，登记 Q79A-i（环境侧、归人工）。
  实测数：**Crossref** 通过 1（`ode-b03` monograph + 4 个 ISBN）／待核 3／零候选 22，**中文 21 行全零候选**
  （返回的是中文期刊论文噪音）；**OpenAlex 教材面** 通过 1／待核 3／零候选 22，54 条候选里 book 只占 6 条，
  唯一 book 命中（`probability-b05`，`oa_status=bronze`）HEAD 复证＝302→S3 `/preview`→**403**
  ⇒ **教材面可下载命中 0/26**；**OpenAlex 论文面** 5/5 命中（`10.48550/arXiv.<id>` 直查）、5/5 `is_oa`、
  4/5 带 `pdf_url`，并白送题名/年份/被引与 `oa_status`/`license` ⇒ 建议接作**元数据与授权留痕面**（Q79A-g）。
  **判据自纠第 7、8 处**：书目面不按 `type` 过滤会被**书评**洗成 sim=1.00 假命中（Apostol《Calculus》书评）；
  作者维把题名并入被检文本会被 `Apostol-Bernoulli` 型专名假命中（误指 arXiv 预印本 2110.09411）。
  附带查出一处数据不一致：5 个论文 `book_id` 在 `qed_test.qt_books` 缺行而 `qt_sources` 有 arXiv 留痕
  （孤儿留痕，登记 Q79A-h，本轮只读未改）。回填建议扩到 16 条（新增 13~16）。
  证据＝`tmp/q079a/s8a_isbn.py`/`.txt`/`.json` 与 `s8b_openalex.py`/`.txt`/`.json`。
  零下载（唯一出站复证是 HEAD、未取正文）、零 DB 写（只 SELECT）、零数据根读写、零 `src/` 改动。
  **收口仍未执行**：待裁项增至 Q79A-a~i，且「ISBN 补齐率」总结论要等代理复活补测两个中文书目面才能下。
