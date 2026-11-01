# 来源载体台账（供人工确认）

状态：Exploratory（实测结论，未经人工确认，不作事实源；口径 6~7 未冻结）
最后更新：2026-10-24
证据出处：QED-079-A 探索轮 S-7/S-7b（逐条取证、缺口账与待裁队列见[取书扫荡计划](../history/baselines/2026-10-23-qed079a-download-sweep.md)）

一句话用途：登记 **GitHub 上别人已整理好的书籍清单库有哪些、是什么形态、对我们取书有没有用**，
用来决定「哪个库值得人工再查一遍」。逐本缺口结论、人工目检与待裁队列不在本文件，以计划为准。

## 载体登记（GitHub 清单型载体，2026-10-23 实测）

| 库 | 形态 | 库内构成 | 对靶单收益 | 人工确认 |
| --- | --- | --- | --- | --- |
| [valeman/Awesome_Math_Books](https://github.com/valeman/Awesome_Math_Books) | 纯清单（7397 星） | 3 文件／PDF **0**／README 55,601B | 提及次数多但书名钥匙太松；外链只指回 IA 与网盘，**没开出新渠道** | ☐ 是否当**书目数据源**复查（书名+作者+版次+链接四元组） |
| [manjunath5496/Awesome-Math-Books](https://github.com/manjunath5496/Awesome-Math-Books) | 清单＋带货（92 星） | 255 文件／PDF **254**／库 754MB | 库内文件名匹配 **0/254**（件名 `m(NN).pdf` 无语义）；两段匹配筛出的 2 条线索复证后**都不是目标书** | ☐ 是否进主链登记表候选 |
| [anhntbk08/Awesome-Math-Books](https://github.com/anhntbk08/Awesome-Math-Books) | 清单＋带货（10 星） | 36 文件／PDF 35／库 328MB | 4 条链接全指向 `manjunath5496` 且 HEAD **404**（抄清单不抄件） | ☐ 与上库同批裁 |

其余 6 个候选库（`Aryia-Behroziuan/References`、`fancymanifold/math-and-phys-textbooks`、
`esahione/math-and-physics-book-list`、`L-Kh-Hovhannisyan/Awesome-math-books`、
`dit7ya/awesome-mathy-machine-learning`、`lonlonago/second-hand-elementary-mathematics-…`）
实测都是**库内 1~11 文件、PDF=0** 的纯清单或广告/数据集库，对靶单零收益，已排除、不再复访。
另参照：GitHub 登记面基准 10 库（合计 2208 个库内 PDF 文件名）对本轮名单 6 本**全部零命中**，
正向对照用 `ode-b01` 在同一棵树仍命中 ⇒ 是覆盖面不足，不是判据失灵。

## 结构结论（跨库通用）

| # | 结论 | 依据 |
| --- | --- | --- |
| 1 | 「清单＋带货」库**书名只写在正文、件名是无语义编号** ⇒ 扫库内文件名这一维必然零命中；取件必须走**清单正文 → 库内件**两段匹配 | 0/254，而同一份 README 确有 30+ 条与书名对应的件链接 |
| 2 | 纯清单库（库内 PDF=0）的产出是**把书映射回已知渠道** ⇒ 当书目数据源用，不当下载渠道 | 链接形态计数＝GitHub 域内 36／IA 18／其它 HTTP 7／无链接 15／第三方直链 1 |
| 3 | 中文「已整理书单」在 GitHub repository search 这一面**不存在**：中文清单词 5/5 `total_count=0`，中文书名有返回但全是笔记/语料/噪音库 | 8 词探测，只有 `mathematics textbooks list`(4)、`awesome-math-books`(7) 有返回 |
| 4 | 清单**不能当存在性证明**，必须逐条 HEAD 复证 | `anhntbk08` 4 条链接全 404 |
| 5 | 两段匹配的书名维要**整题名相似度 + 作者维硬判**（清单行内无目标作者即拒）；核心词整行匹配会把同主题错书洗成通过，卷次维还会进一步洗白 | 实测误落 2 本错书（sha256 `e82db385…`、`d82dc4bf…`，已删除） |

## 复证与守则

- **链接归一**：`/owner/repo/blob/<ref>/<path>` 写作 `/owner/repo/raw/<ref>/<path>`；**括号必须保留**
  （`m(23).pdf` 截成 `m(23` 会导致整批假 404），只剥**未配平**的右括号与尾部标点。
  `content-length < 2000` 判 git-lfs 指针；IA 的 `*_encrypted.pdf`、HathiTrust 一律不碰、不绕。
- **配额**：匿名 core 60/时、每库扫树 2 次调用（本轮 42 次即打满）⇒ **403 先查 `/rate_limit` 再归因**，
  别当库不可达；search 面 10/分、请求间隔 ≥6.5 秒。
- **一次性探针与取证文本**（仓库 `tmp/`，可能被清理，不是事实源）：
  `tmp/q079a/s7_gh_lists.py`＋`.txt`（清单词搜库与 9 库扫树）、
  `tmp/q079a/s7b_list_links.py`＋`.txt`（链接逐条解析，含修复前第 1 版输出）。
- **新增载体行必须带 5 项**：库名、形态、**库内文件类型分布**（PDF 数与库体积）、对靶单收益、复证日期。
  缺「库内文件类型分布」的库不许进登记表候选——本轮正是靠它区分出「清单＋带货」与广告库。
- 口径未冻结前，本文件只支撑**人工确认与目检**，不支撑自动落盘；自动落盘仍只走已裁可自动下载的载体面
  （GitHub 上传仓库）＋生产链路。网盘、第三方站、影子书库镜像（含已退役的 Anna's Archive/Z-Library）
  只记录形态，不下载、不写库。
