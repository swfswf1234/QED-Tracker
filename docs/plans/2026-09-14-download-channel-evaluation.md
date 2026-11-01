# 下载链路评估（download-channel-evaluation）

状态：Draft（细化轮输入已实测回填，统计口径待裁）
任务类型：Plan
最后更新：2026-10-24
需求方：用户（承接根仓库 REQ-020②「找得率榜单」）
目标项目：QED-Tracker
评审方：用户
关联设计：[下载管线设计](../design/download-pipeline.md)
关联计划：[来源探索与评估](2026-09-source-discovery.md)（QED-054）、
[教材检索词与下载途径探索轮](2026-10-18-qed079-query-source-exploration.md)（QED-079）、
[四门课程教材全量取书扫荡](../history/baselines/2026-10-23-qed079a-download-sweep.md)（QED-079-A，2026-11-01 关闭）、
[v1.0 后续任务链条梳理](2026-09-24-v1-task-chain.md)
关联 Tracker：QED-069
归档判定：待关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定

## 目标与成功标准

如实登记 `qt_sources` 渠道表现状，说明「表已建立但评估未实际应用」，并给出后续利用的简要计划。
**本轮只做现状说明与简要计划，不实现。**

成功标准：现状说明完整（表结构/写入点/读取点/缺口）、后续利用计划经用户评审通过。

**v1.0 交付口径裁决（2026-09-24，链条评审轮）**：本任务在 v1.0 期内须完成
「细化轮通过评审 → 找得率/成功率统计口径落地 → 基线采集首批结果回填来源评估矩阵 →
回执根仓库 REQ-020②」（v1.0 三主线中主线③的交付定义，落 [v1.0 任务链条梳理](2026-09-24-v1-task-chain.md)
批次 D）。细化前置 = 调研稿落点 #4/#7 裁决 + QED-068-4 收口完成（SSRF 逐跳/流式硬顶是
评估结论可信的前置）。

## 现状（2026-10-24 实测更正）

原文「一行一次渠道尝试」的描述**与实测不符**，按下表更正。数据来自只读探针
`tmp/q069/baseline_probe.py` → `tmp/q069/baseline.txt`（库 `qed_test`，零写入）。

| 实测项 | 数字 | 对统计口径的后果 |
| --- | --- | --- |
| 全表规模 | 40 行，覆盖 20 本在册书 | 样本量不足以支撑「榜单」级结论 |
| `channel` 取值分布 | `local_import` 18／`arxiv` 13／`search` 6／`download` 3 | **没有一行是来源渠道名**（`internet_archive`／`open_library`／`libgen_li`／`google_books` 均 0 行） |
| `ok=1` 分布 | 18 行，**全部** `local_import` | 按 `ok` 算「下载成功率」＝人工导入 100%／自动渠道 0，测的是「谁在干活」而非「渠道行不行」 |
| 孤儿留痕 | `arxiv` 13 行、5 个 `book_id` 在 `qt_books` 无行（占全表 32.5%） | 任何 join `qt_books` 的统计**静默丢掉三分之一数据**（＝QED-079-A 的 Q79A-h） |
| `qt_books.kind` | 26 行**全为空串** | 无法按「教材／习题集／论文」分档，而两档真值差极大（见下节） |
| 采集窗口 | 2026-09-11 ～ 2026-10-15，仅 **3 个不同日期** | 「基线有数据窗口期」成立，但窗口内行为几乎全是人工导入 |

**为什么一行渠道名都没有（读码归因，不是配额或故障）**：`channel=provider.name` 的写入点
（[book_fetch.py#L450](../../src/qed_tracker/application/book_fetch.py#L450)、
[#L463](../../src/qed_tracker/application/book_fetch.py#L463)、
[#L467](../../src/qed_tracker/application/book_fetch.py#L467)）**只在候选通过预筛之后**才落行；
同一渠道内候选被预筛全拒时走 `continue`
（[#L439](../../src/qed_tracker/application/book_fetch.py#L439)），**不留任何行**，
只在书级落一行 `channel="search"` 记「零可用候选」
（[#L246](../../src/qed_tracker/application/book_fetch.py#L246)）。
⇒ 本表**分不开「渠道零返回」与「渠道有返回但全被预筛拒」**，被拒明细只进任务结果的内存态
（`state.prescreen_rejects`）不落库。「找得率＝各渠道搜索返回有效候选的占比」这个定义的
分子与分母，**在当前写入点上不可观测**。

- **表**：`qt_sources`（表 3，私有）——字段 `channel` / `provider_id` / `page_url` /
  `download_url` / `file_keywords` / `ok` / `note` / `attempted_at`；DDL 注释即
  「用于归因成功来源与评估渠道有效性」（[数据库设计](../architecture/database-design.md)），
  但注释所述的归因能力受上表写入点限制。
- **写入点**：取书链路的自动尝试（阶段标签 `search`／`download`，或候选通过预筛后的
  `provider.name`）、论文内容身份行（`arxiv`）、人工导入（`local_import`），见
  `src/qed_tracker/application/book_fetch.py`、`src/qed_tracker/api/main.py`、
  `src/qed_tracker/db/knowledge_repository.py`。
- **读取点**：CLI `mainline channels`（按 qt_books 聚合本表）。
- **计划层**：[来源探索与评估](2026-09-source-discovery.md) 的「来源评估矩阵」最后更新停在
  **2026-09-09**，QED-079／QED-079-A／S-8 的实测结论**尚未回填**（该计划 W-6 的回填项仍开着）。
- **缺口**：数据**只写不评**，且按现行写入点**评不出来**——无找得率／渠道成功率统计产出，
  未回填矩阵、未回执根仓库 REQ-020②。

## 细化轮输入：分对象档的实测真值（2026-10-24 由 QED-079／QED-079-A／S-8 供给）

探索轮零 DB 写，故这批数字**不在 `qt_sources` 里**，只能从计划证据件取：

| 对象档 | 发现面命中 | 可自动落盘 | 证据出处 |
| --- | --- | --- | --- |
| 教材／习题集（4 门课程 26 行） | libgen 5/6 三要素齐（**仅人工指引**，HTTP 形态全灭）；IA／OL／GitHub／OpenAlex 严格「通过」合计 **0** | **0 本**（IA 1 件走「待目检」通道；OpenAlex 唯一 `type=book` 命中 HEAD 复证 302→403） | [QED-079-A 计划](../history/baselines/2026-10-23-qed079a-download-sweep.md) S-1~S-4、S-8 节 |
| 论文（arXiv，5 行） | OpenAlex 5/5 命中、5/5 `is_oa=True`(green) | 4/5 带可取 `pdf_url`，并白送 `license`／被引／出版年 | 同上 S-8 节 |

⇒ **找得率必须分对象档报**：单一全局数字会把「论文档可用」与「教材档全灭」平均成一个无意义的中间值。
⇒ 教材档分母也不能只看在册 26 行：探索轮的匹配口径（口径 6／7）尚未冻结，冻结前该档数字属**暂定**。

## 前置状态更正（原文写于 2026-09-24）

| 前置 | 状态 | 依据 |
| --- | --- | --- |
| QED-068-4 收口（SSRF 逐跳／流式硬顶） | **已满足** | 随 QED-068 于 2026-10-15 关闭：C-1 重定向逐跳复检／C-2 字节硬顶／C-3 重复双报（见[完成台账](../trackers/completed.md)） |
| 调研稿 #4（duplicate-check 分报） | **已落 C-3** | `same_content`／`same_name` 只报不覆盖，折进 `qt_selections.model` JSON，零表结构改动 |
| 调研稿 #7（staging→manifest-last→双 rename 原子入库） | **仍未裁** | [v1.0 任务链条](2026-09-24-v1-task-chain.md) 批次 0 遗留 |
| 新增前置：Q79-k（登记落点＝复用 `qt_sources` 人工指引行 vs 新表） | **待裁；乙路线下不再卡回执** | 069-a 走乙后回执不依赖 `qt_sources`，故 Q79-k 只决定该表**后续**是否承接入工指引行（影响生产留痕形态，不影响本次统计口径） |

## 待裁项（细化轮开跑前必须裁，否则统计口径写不成文）

| ID | 待裁 | 两难与代价 |
| --- | --- | --- |
| 069-a | REQ-020② 回执的数据源 | **2026-10-24 用户裁决＝乙**：回执直接用探索轮实测矩阵，不改 `qt_sources` 写入点（与本计划「非目标：不改 `qt_sources` 写权限与结构」一致）。代价须在回执里向根仓声明**改口径**——原承接口径写的是「数据源＝`qt_sources`」；且教材档数字在口径 6／7 冻结前属暂定。原判读留档：**甲**＝改写入点让预筛拒绝也落行、`channel` 真承载渠道名 ⇒ `src/` + `design/` 变更，历史 40 行无法追溯补渠道 |
| 069-b | `channel` 列语义 | 现状混装三类值（阶段标签 `search`／`download`、内容身份 `arxiv`、动作 `local_import`）。保留则统计口径必须改名（不能叫「渠道成功率」）；改为渠道名属 schema 语义变更 ⇒ 先立 ADR |
| 069-c | 孤儿留痕 13 行 | 是否立 Defect（＝Q79A-h）。统计前必须先处置，否则 join 静默丢 32.5% 数据 |
| 069-d | `kind` 26 行全空 | 是否回填 `kind`（教材／习题集／论文）以支撑分档统计；回填属数据窗口操作，归人工 |
| 069-e | 探索桶实物的入账口径 | QED-079-A 落探索桶的件（含待目检 2 件）**未登记** ⇒ 在册 `holding` 仍是 17 owned／9 missing，与实测「有实物 21」不一致。统计以哪一套为准需裁 |

## 阻塞声明（2026-10-24，todo 行状态改判「阻塞」）

按 [待办列表](../trackers/todo.md)「规则」节要求，声明证据、恢复条件与责任位置。

| 项 | 内容 |
| --- | --- |
| 证据 | ① `qt_sources` 40 行全表画像（`tmp/q069/baseline.txt`）：`channel` 无一行渠道名、`ok=1` 全归 `local_import`、孤儿 13 行占 32.5%、`kind` 26 行全空、采集窗口仅 3 天 ⇒ 按表统计找得率既无分子也无分母；② 写入点读码归因（[#L439](../../src/qed_tracker/application/book_fetch.py#L439)／[#L246](../../src/qed_tracker/application/book_fetch.py#L246)／[#L450](../../src/qed_tracker/application/book_fetch.py#L450)）证明预筛全拒不落行；③ 乙路线的证据源 [QED-079-A 计划](../history/baselines/2026-10-23-qed079a-download-sweep.md) 已于 2026-11-01 按用户裁决关闭（不再全部测完），但 Q79A-a~i 九行与匹配口径 6／7 仍未冻结、教材档数字仍属暂定 |
| 恢复条件 | 用户裁决三件：口径 6／7 冻结 ＋ QED-079-A 收口（Q79A-a~i）＋ 本计划 069-e（探索桶实物以哪套 `holding` 为准）。齐了即可开细化轮，**无需改码** |
| 责任位置 | 裁决＝用户；证据面＝本计划与 QED-079-A 计划；回填落点＝[来源评估矩阵](2026-09-source-discovery.md)（QED-054 滚动，最后更新停在 2026-09-09） |
| 不受阻塞的部分 | 069-c（孤儿 13 行是否立 Defect＝Q79A-h）与 069-d（`kind` 回填）属数据清理，可独立推进，不依赖上述裁决 |

## 后续利用简要计划（按 069-a＝乙 改写，细化轮待开）

1. **找得率口径落地**：以探索轮「对象档 × 渠道 × 检索词」矩阵为统计面，**按对象档分开**报
   「发现面命中率」与「可自动落盘率」两个数；`qt_sources` 降为生产链路留痕、不作评估数据源
   （其 `channel` 列语义问题登记为 069-b，本任务不修）。
2. **渠道归因**：成功来源分布按矩阵档位报（libgen 发现＋人工指引／IA 待目检／人工导入／arXiv 自动），
   不再按 `channel` 列分组——该列混装阶段标签、内容身份与动作，分组无意义。
3. **产出回填**：统计结果回填 [来源评估矩阵](2026-09-source-discovery.md)（QED-054，当前停在 2026-09-09，
   即 QED-079 W-6 仍开着的回填项）。
4. **回执根仓库**：REQ-020② 回执须**显式声明改口径**（原承接口径「数据源＝`qt_sources`」→ 乙路线的
   实测矩阵），并标注教材档数字为暂定（口径 6／7 未冻结）。根仓库文件只读，回执文本交用户执行。

## 非目标

- 不新增数据库表、不改 `qt_sources` 写权限与结构。
- 评估产出不写资源事实（判断与统计只作留痕/报表）。

## 执行记录

- 2026-10-24：只读探针实测回填（`tmp/q069/baseline_probe.py`：40 行全表画像 + 写入点读码归因），
  更正原文「一行一次渠道尝试」的描述；前置状态按 QED-068 关闭事实更正（068-4 已满足、#4 已落 C-3）；
  新增分对象档实测真值节与 069-a~e 待裁项。零 `src/` 改动、零 DB 写、零数据根访问。

## 关闭与归档

关闭时按 [ADR 0009](../history/adr/0009-closed-plan-archival.md) 做 Retain/Delete 两态判定。
