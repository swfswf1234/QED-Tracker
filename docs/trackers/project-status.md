# 项目状态快照

设计状态：Accepted
实现状态：Implemented
最后更新：2026-11-18
关联代码：无（状态快照，不映射具体模块）
关联测试：无
关联 ADR：[ADR 0001](../adr/0001-tracker-service-architecture.md)

## 用途

本文件是 QED-Tracker 开发状态的单一事实源入口：进场先读本表，30 秒掌握「项目现在到哪了」。
具体任务状态以[待办列表](todo.md)为准，未来方向以[能力路线图](roadmap.md)
为准；本表只保存「当前实现状态」快照。

## 服务状态

| 能力 | 端口/形态 | 状态 | 说明 |
| --- | --- | --- | --- |
| 8901 HTTP 服务（`/api/v1`） | 8901 | 已服务化 | FastAPI + 后台任务轮询（并发上限 2）；只读查询同步、轻量状态迁移同步；长操作走任务。 |
| MySQL 登记索引 | 共享 `qed` 库五层模型 `qed_domain`/`qed_course`（共享）→ `qt_knowledge`/`qt_books`/`qt_sources`（私有） | 已实现 | 书库化重建（QED-050-D）+ 模型即 schema 重建式自愈（QED-053，ADR 0006：`db/schema.py` `ensure_schema`，Alembic 链已退役）；无 `QED_DB_PASSWORD` 降级运行。课程体系只读端点（QED-033 `/courses`）；`qt_books` 内容身份三列（sha256/size_bytes/page_count）为书侧唯一事实源，`meta/resources/` 资源 JSON 岛与 `Inventory` 类已退役（QED-071 B 轮）。 |
| CLI | `qed-tracker` | 已实现（已转 HTTP 客户端） | 命令树/退出码/机器输出；`serve`/`books`/`courses`/`domains`/`knowledge`/`mainline`/`inventory`/`axiom` 入口；主链路命令经 8901 提交+轮询（QED-010 已验收，2026-09-09，`migrate` 已随旧三表退役删除）。QED-071 B 轮 CLI 变更：`catalog run` 退役（D11）、`inventory scan` 删除 + `list` 改 DB 书目视图（D16）、`inventory verify/reconcile` 与 `axiom push <book_id>` 读 `qt_books` 且无 DB 时退出码 2（D15/M4）。 |
| 教材来源 | IA / Open Library / libgen_li（google_books 已摘出默认来源） | 已实现 | libgen_li 发现专用（恒 metadata_only，人工下载后登记）；annas_archive/zlib 退役；google_books 因匿名配额整渠道 429 于 2026-10-20 按「删项即禁用」摘出默认 `QED_SOURCES`（QED-079），适配器保留、显式 `--source google_books` 仍可复测。 |
| arXiv 与论文发现 | arXiv + 模型链路（默认本地，API 备用） | 已实现 | 检索计划 + 可审阅评分，不写资源事实、不自动下载；选择报告落 `qt_selections`，采纳由确定性 `POST /papers/selections/{id}/adopt` 落 `kind=paper` 书行（QED-068，2026-10-15 关闭）。 |
| Axiom-Flow 交接 | HTTP（默认 8902） | 已实现 | 默认只上传，显式 `--parse` 才创建解析任务；`axiom push` 只接受 `book_id` 且磁盘内容与 `qt_books` 记录不一致时拒绝上传（QED-071 D15）。 |
| 模型调用模式 | local（直连 dashscope qwen）/ qed-engine（8900 网关） | 已实现 | QED-037：自身 `.env` + `llm_client.py` 兼容层 + service `--mode` + qed_llm_calls 调用记录。 |

## 当前主线

- **本期计划全链路验收通过（2026-09-11）**：主链路（QED-026）+ 教材探索与下载双轨（QED-050
  全子轮）+ 数据库重构（QED-053）+ CLI 转 HTTP 客户端（QED-010）+ 8901 全链路联调（QED-014）
  + 重复下载链路验证（QED-011）全部完成并验收关闭；下载状态机/落盘/ID 收口（QED-060/061/062）、
  探索契约对齐（QED-063/064/065，REQ-076/077/078）、遗留清单（QED-056/057）均已关闭。
- **服务稳定性优化关闭（2026-09-14，QED-066）**：服务重启后 orphaned running/queued 任务
  恢复为 failed（dedup 解除）+ `verify_content` 下载后内容校验（首页文本 vs 登记标题，软信号
  写入 qt_sources.note）；REQ-017② 进度上报评估结论已登记（后端就绪、缺口在前端）。
  全量 `pytest tests -q` **496 passed + 1 skipped**，ruff clean。见[完成台账](completed.md)。
- **v1.0 本期主线立项并定口径（2026-09-14 立项，2026-09-24 链条评审）**：三主线 =
  ① 本地模型接入与编排（QED-067）、② 论文探索与下载（QED-068，详细方案已裁）、
  ③ 下载链路评估与质量闭环（QED-069/070）；**v1.0 口径 = 三主线全部交付 + 根侧
  ARCH-024 三线优化收口**，批次顺序（0 裁决轮 → A~E）与各线交付口径见
  [v1.0 后续任务链条梳理](../plans/2026-09-24-v1-task-chain.md)；三主线实施状态以下方关闭记录与[待办列表](todo.md)为准。
- **存储链路治理 QED-071 关闭（2026-09-26）**：A 轮（数据根侧，2026-09-24）+ B 轮
  （元数据库侧）交付：`qt_books` 内容身份三列手工迁移落 `qed_test` + 磁盘重算回填 17/17
  （`inventory reconcile`）、去重/校验/交付读路径切 DB（M4：无 DB 显式报错，不静默回退岛）、
  `meta/resources/` 资源岛退役停写 + `Inventory` 类删除 + 全局反岛守护。实现中勘正 **D17**：
  `uk_qt_books_sha256` 唯一键与「同内容多书 N:1 共用」语义冲突，放宽为普通索引
  `ix_qt_books_sha256`。**生产 `qed` 库未动**：上线新模型前须先执行完整 ALTER
  （三列 + 普通索引，红线顺序「先 ALTER 后改模型」）。REQ-093 终态回执待交根仓，
  M1/M2 定义从未落盘，待用户补录或裁掉（未移交 QED-070）。六项人工/治理面遗留登记在[完成台账](completed.md) QED-071 行；执行计划与根仓请求包已按 ADR 0009 Retain 归档至 [历史基线](../history/baselines/2026-09-24-storage-json-island-retirement.md)。
- **todo 任务管理治理轮关闭（2026-09-30，QED-075）**：todo 三层分工成文（本期计划 / 普通任务轮 / 长期任务），v1.0 表逐行重审后冻结、成功标准一经评审确立不得改写（过程更新只进 plans/，守护测试机器核验）；QED-070 缺陷台账移入普通任务轮滚动承载；三类产物落位规范成文（[ADR 0011](../adr/0011-artifact-placement-hygiene.md)：`logs/` 仅服务运行产物、`tmp/` 开发临时区、重要过程数据归 `QED_DATA_ROOT`）并完成 logs/tmp 存量清扫。见[完成台账](completed.md)。
- **论文探索与下载链路 QED-068 关闭（2026-10-15）**：A~D 四步全量交付——A＝`qt_books` `kind`/`course_id` + `GET /books` 枚举 + CLI 报告落库；B＝论文服务化四端点 + `paper_recommend`/`paper_adopt` 任务面 + `kind=paper` 建行 + 取书分叉 + CLI 转 HTTP；C＝下载安全件（C-1 逐跳复检、C-2 字节硬顶）与重复双报（C-3 `same_content`/`same_name` 两桶只报不覆盖，零 schema 变更：折叠进 `qt_selections.model` JSON）；D＝存量旧 PDF 只读、不回填。收尾轮门禁 `pytest tests -q` **665 passed / 1 skipped / 1 failed**（唯一红＝已登记存量红 BUG-002 编排在途）、ruff clean；BUG-005（加密拒收口径）经裁决不阻塞关闭，继续在缺陷台账滚动。`architecture/api.md` 同步补 `rank → candidate` 映射口径；执行计划已按 ADR 0009 Retain 归档至 [历史基线](../history/baselines/2026-09-14-paper-pipeline-alignment.md)。见[完成台账](completed.md)。
- **本地模型接入与编排 QED-067 关闭（2026-11-01）**：067-1 经 8900 网关真实调用本地 `qwen/qwen3.5-9b` 成功（留痕 29/30），067-2 `langchain-core` 适配层、067-3 声明式 pipeline/skill/MCP 白名单加载与预算守护、067-4 领域探索示例链 mock 全链均已落码并由 `tests/test_orchestration.py` 覆盖；067-5 真实只读抓取由 QED-073 的真实抓取件顶替。用户裁定 Q73-m 冲突以 QED-073 为准：`langchain-core` 退役归 QED-073 W-12，orchestration 保留为隔离试点。附属调研（DeepTutor）同轮归档。计划已按 ADR 0009 Retain 归档至 [历史基线](../history/baselines/2026-09-14-local-llm-langchain.md)。
- **百炼退役 QED-072 与双链路口径 QED-074 关闭（2026-11-01）**：072 的立案前提由 074 改判为「默认本地 + API 备用」（DL-1~DL-6 成文并同步 `AGENTS.md`/设计/架构/README），两计划实际交付＝072 的本地链路取证（输出预算包络、论文两契约零 repair、留痕 31~37）与 W-8 步骤 1~3 prompt 入册 + 074 的论文两条 prompt 迁入注册表（出站载荷 IDENTICAL）、文档面同步与四处死码/漂移清扫；注册表现为 9 条 + 三条 agentic 豁免并由 `test_prompt_template_ids.py` 钉死。剩余契约实测、窗口/预算、根侧 REQ、双跑脚本与改名/凭证项转 QED-072-A。两计划均 Retain 归档至[历史基线](../history/baselines/)。
- **四门课程取书扫荡 QED-079-A 关闭（2026-11-01）**：4 门课程 26 条书目行按持有态分档实测，S-0~S-8 走完，收口＝有实物 21／缺口 5，严格全维自动落盘 0 本，载体台账与主链回填建议 16 条成文；Q79A-a~i 转下载链路清理轮。计划已按 ADR 0009 Retain 归档至 [历史基线](../history/baselines/2026-10-23-qed079a-download-sweep.md)。
- **任务梳理合并轮（2026-11-18 用户裁决）**：todo 收敛为两个核心任务——**QED-085**
  渠道与找得率收口（QED-069/079 并入；用户裁决停止，恢复须重启裁决；证据＝教材档严格
  自动落盘 0/26、三渠道自动可取 1/9、中文书 0/5）与 **QED-086** 探索链 prompt 与链路优化
  （QED-073 与长期 QED-043 并入，「8900 联调优化清单」P-1~P-17 待逐项裁决后与根侧网关
  联调）；QED-072-A/QED-084-A 解散，遗留按渠道面/prompt 面分入两核心任务；QED-054 改写为
  长期守则行（矩阵维护与渠道接入守则）。被合并/解散任务的计划不归档，继续作口径与证据
  承载体；v1.0 口径不变。见[待办列表](todo.md)与[完成台账](completed.md)。
- **长期任务**：来源评估矩阵与渠道接入守则（QED-054）、技能正本长期守则（QED-081）；
  见[待办列表](todo.md)。

## 维护规则

- 服务实现状态、当前主线或能力归属变化时，更新本表并刷新「最后更新」日期。
- 本表不保存任务细节与未来规划（分别见 todo.md / roadmap.md）；与[系统总览](../architecture/system-overview.md)
  的静态描述不一致时，以本表当前状态为准并回修系统总览。
