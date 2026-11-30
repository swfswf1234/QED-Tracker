# 历史索引

状态：Historical
最后更新：2026-11-28

本目录只保存无法由当前代码和文档替代的历史基线。内容中的路径、命令、库存和状态可能已经失效，不得作为当前操作或实现依据。

- [旧系统基线](baselines/pre-acquisition-cli.md)：聚焦 PDF 获取之前的职责，以及退出旧运行时的 Git 锚点。
- [Math-QE 人工盘点基线](baselines/math-qe-2026-05.md)：冻结目录形成前的课程范围、库存结论和已知缺口。
- [套标记字段 set_no 归档](baselines/catalog-set-field.md)：QED-024 早期 Draft（2026-08-12 用户裁决属 Plan 类别，方案确定后再进设计文档，本基线供未来重写参考）。
- [服务化与教材下载计划归档](baselines/2026-08-service-and-book-download.md)：QED-008~021 服务化轮计划（2026-08-12 归档，剩余 QED-010/011/014 独立跟踪；跨仓库联调审计证据）。
- [Exploration Stage Enhancement 归档](baselines/2026-08-31-req067-b10-b12-exploration-stage.md)：REQ-067-B10/B12 探索状态机增强（2026-09-01 归档，86 passed，Migration 0015，apply-results/re-explore 四端点）。
- [QED-039 文档体系范本对齐归档](baselines/2026-08-docs-restructure-alignment.md)：ADR 0010 三层结构对齐（2026-09-01 归档，15/15 任务完成，architecture/design/trackers 重构 + api.md 新建 + 契约测试同步）。
- [治理契约范本对齐归档](baselines/2026-08-governance-contract-alignment.md)：QED-022 承接根仓库 REQ-023（2026-09-01 归档，契约头六字段守护 + 守护面清单裁剪，确认状态暂定，已稳固实现）。
- [QED-Engine 探索对齐承接设计归档](baselines/2026-08-engine-exploration-alignment.md)：根仓库 REQ-064/065 配合清单（2026-09-01 归档，QED-047 课程 dry-run + QED-048 写权限修订，四项配合事项全部落地，实现轮 339 passed）。
- [qt_resources 退役归档](qed-030-retire-qt_resources/index.md)：QED-030 旧表 drop 证据快照（29 行全量备份、三表 4/12/16 现状、15 行清理备份）与一次性脚本归档说明。
- [人工评审优化归档](baselines/2026-08-review-round-dedup.md)：QED-020 evaluate 同源去重 + review_note（2026-09-07 归档；机制随 QED-030 qt_resources 退役，评审备注语义由专用表 notes 字段承接）。
- [生命周期脚本编码修复归档](baselines/2026-08-service-lifecycle-encoding-fix.md)：QED-035 `_pid_is_alive` GBK 解码修复（2026-09-07 归档；修复已合入 scripts/qed_tracker_service.py，test_service_scripts.py 持续回归守护）。
- [下载与清单设计归档](baselines/2026-07-acquisition-and-inventory.md)：来源协议/选书要求/通用下载器与资源登记原语（2026-09-07 归档，ADR 0008 整篇并入 design/download-pipeline.md）。
- [服务与外部接口设计归档](baselines/2026-08-tracker-service.md)：8901 端点/Axiom 消费面/配置/书单四职责（2026-09-07 归档，ADR 0008 拆散退役：Axiom 面→architecture/api.md、配置→design/service-management.md、书单→design/download-pipeline.md）。
- [服务生命周期脚本设计归档](baselines/2026-08-service-lifecycle.md)：启停脚本契约与运行事实（2026-09-07 归档，ADR 0008 并入 design/service-management.md）。
- [模型模式与密钥分置设计归档](baselines/2026-08-model-mode-config.md)：`.env` 密钥分置与模型模式（2026-09-07 归档，ADR 0008 并入 design/service-management.md）。
- [教程命名规范设计归档](baselines/2026-08-tutorial-naming.md)：教程 name 统一格式（2026-09-07 归档，ADR 0008 并入 design/knowledge-import.md「教程命名规范」节）。
- [探索契约对齐计划归档](baselines/2026-09-11-exploration-contract-alignment.md)：REQ-076/077/078（2026-09-11 归档，ADR 0009）：课程探索 5 态 + `PATCH /courses` 支持 `exploration_stage`/`explore_pending` + dataset JSON 例外口径确认，482 passed。
- [文档清理遗留问题清单归档](baselines/2026-09-doc-cleanup-leftovers.md)：QED-056/QED-057 遗留项处置（2026-09-11 归档，ADR 0009）：L-01/L-05/L-06/L-14 修复、L-07/L-08/L-10 维持现状关闭、L-09/L-11 PASS、L-13 保留于 QED-054。
- [服务稳定性优化计划归档](baselines/2026-09-service-hardening.md)：QED-066（REQ-017②③ + REQ-019）服务重启后 orphaned 任务恢复 + 下载后内容校验（2026-09-14 归档，ADR 0009）：`verify_content` 首页文本 vs 登记标题（软信号写入 qt_sources.note）+ 进度上报评估。
- [存储链路治理实施计划归档](baselines/2026-09-24-storage-json-island-retirement.md)：QED-071 A/B 两轮（2026-09-26 归档，ADR 0009 Retain）：`qt_books` 内容身份三列 + 资源 JSON 岛退役 + `Inventory` 删除 + staging 年龄清扫；裁决 D1~D17、红线顺序、门禁 533 passed 与 REQ-093 回执草稿留档。
- [存储链路治理请求包归档](baselines/2026-09-24-storage-json-island-retirement-request.md)：根仓库 ARCH-032 / ADR 0018 承接讨论稿（2026-09-26 随 QED-071 关闭归档）：勘误 C1~C4 与遗漏 M3/M4 评审原文（M1/M2 从未落盘）。
- [todo 任务管理治理轮归档](baselines/2026-09-30-todo-governance-round.md)：QED-075（2026-09-30 归档，ADR 0009 Retain）：todo 任务分层与过程叙述分离（普通任务轮节 + v1.0 六行冻结 + 冻结规则成文）+ 三类产物落位规范（ADR 0011 D-1~D-5）+ logs/tmp 存量清扫；全量 556 passed（唯一失败为台账在册并发会话项）。
- [论文探索与下载链路整合归档](baselines/2026-09-14-paper-pipeline-alignment.md)：QED-068 A~D 四步（2026-10-15 关闭，ADR 0009 Retain）：`kind`/`course_id` 与书籍枚举、论文服务化四端点 + `paper_recommend`/`paper_adopt` 任务面、068-4 C-1 逐跳复检／C-2 字节硬顶／C-3 重复双报（`same_content`/`same_name` 只报不覆盖）；含 DeepTutor 复刻结论、各步裁决与真实 8901 冒烟四判据回执；全量门禁 665 passed（唯一红为台账在册 BUG-002）。
- [数据库设计评估与优化归档](baselines/2026-10-16-db-design-optimization.md)：QED-076（2026-10-16 关闭，ADR 0009 Retain）：共享表受托建表对齐（`qed_domain`/`qed_course` 补 `meta`、`domain_id` 32→64）+ `qt_books` 语义升资源库（`kind` 扩 blog/webpage）+ `status` 拆 `status`/`download_state` 两套正交状态机 + `qt_books`/`qt_knowledge` 各加 `meta JSON` 调试槽 + `qt_selections` 过度列化折 `payload`（`schema_version` 升 3）+ `course_id`/`domain_id` 列宽统一；五项裁决、拆列/精简设计与私有表备份→ALTER→改模型红线顺序留档；全量门禁 667 passed，生产 `qed` 迁移转人工。

- [数据库专用表设计（归档）](database-private-tables.md)：原 `qt_*` 专用表设计文档（ADR 0007 按表族拆分产物）；2026-10-17 合并入 [数据库设计](../architecture/database-design.md) 并归档（[ADR 0012](../adr/0012-database-design-doc-consolidation.md)），状态 Superseded。
- [数据库共享表设计（归档）](database-shared-tables.md)：原 `qed_*` 共享表设计文档；2026-10-17 合并入 [数据库设计](../architecture/database-design.md) 并归档（ADR 0012）；共享表形状正本归根仓 master，本文降为镜像，状态 Superseded。

- [数据库设计文档合并计划归档](baselines/2026-10-17-database-design-doc-consolidation.md)：QED-077（2026-10-17 关闭，ADR 0009 Retain）：合并原 `database-shared/private-tables.md` 两文为单一 [数据库设计](../architecture/database-design.md)（八章体裁、四章裁剪）+ 旧两文归档 history/ + 活跃侧引用重定向 + [ADR 0012](../adr/0012-database-design-doc-consolidation.md) 取代 ADR 0007；`qt_*` 正本、`qed_domain`/`qed_course` 受托建表镜像（形状正本归根仓 master）、`qed_llm_calls`/`qed_knowledge_point` 交互契约。
- [段3 课程教材采选契约改造归档](baselines/2026-10-31-qed084-stage3-tutorials-contract.md)：QED-084（2026-11-01 关闭，ADR 0009 Retain）：`course-explore/tutorials` 五步链（`nominations@v4` → 核验池 → 形状三问 → 补提名 → `tutorials@v5`）、部件三类与自含习题口径、渠道探信源序表与显式代理路由；两域两课真机 + v4 复跑留痕；W-3/W-9 与 Q84-h/i/j/l/o 转 QED-084-A。
- [百炼退役与本地链路独占归档](baselines/2026-09-28-bailian-retire-local-only.md)：QED-072（2026-11-01 关闭，ADR 0009 Retain）：本地链路取证（预算阶梯 31~35、论文两契约 36/37）与 W-8 步骤 1~3 入册；立案口径由 QED-074 改判为「默认本地 + API 备用」；W-1~W-3/W-6/W-7 转 QED-072-A。
- [LLM 双链路口径与 prompt 资产台账归档](baselines/2026-09-29-llm-dual-link-prompt-ledger.md)：QED-074（2026-11-01 关闭，ADR 0009 Retain）：DL-1~DL-6 守则成文 + 注册表 9 条台账 + 论文两条 prompt 在册迁入 + 死码与文档漂移清扫；W-3/W-5 转 QED-072-A，Q74-c/Q74-d 仍 未决。
- [本地 LLM 对接与 LangChain 编排归档](baselines/2026-09-14-local-llm-langchain.md)：QED-067（2026-11-01 关闭，ADR 0009 Retain）：8900 网关接入与 LCEL 隔离试点、声明式 pipeline 配置、mock 全链；067-5 真实抓取由 QED-073 W-10/W-14 顶替；Q73-m 冲突以 QED-073 为准，`langchain-core` 退役归 QED-073 W-12。
- [DeepTutor 机制调研归档](baselines/2026-09-21-deeptutor-survey.md)：QED-067 附属调研（2026-11-01 随 QED-067 收尾关闭，ADR 0009 Retain）：检索/下载/入库侧（arXiv 查询派生 fallback、SSRF 逐跳复检、staging+manifest-last）与知识路线编排侧（两阶段路线、注册表与工具白名单、输出契约容错）；20 条借鉴点按 §5 落点表分派进 QED-067/068/069，9 条不照搬清单留档。
- [四门课程教材全量取书扫荡归档](baselines/2026-10-23-qed079a-download-sweep.md)：QED-079-A（2026-11-01 关闭，ADR 0009 Retain）：4 门课程 26 条书目行按 `libgen_li` → IA → OL → GitHub 逐档实测，S-0~S-8 全走完；26 行＝有实物 21（本轮新增 1、待目检 2）／缺口 5，严格全维自动落盘 0 本，载体台账与主链回填建议 16 条成文；零 `src/` 改动、零 DB 写；Q79A-a~i 转下载链路清理轮。

## 已承接归档 ADR（adr/，2026-09-21，[ADR 0010](../adr/0010-absorbed-adr-archival.md)）

决策内容已由稳定文档完整承接的 ADR 保留于此（各文头部「承接落点」行为准，登记表见
[ADR 索引](../adr/index.md)）：

- [ADR 0002](adr/0002-version-cleanup-governance.md)：版本末期文档整理长效机制 → doc-governance「版本末期文档整理」节。
- [ADR 0003](adr/0003-pending-design-location.md)：待评审设计的目录流转 → doc-governance 分类表与生命周期。
- [ADR 0004](adr/0004-standards-governance-alignment.md)：规范体系对齐根仓库治理模式 → 原 standards/ 五文；2026-11-28 收敛为 6＋index（[ADR 0013](../adr/0013-governance-standards-and-trackers-convergence.md)）。
- [ADR 0005](adr/0005-shared-tables-doc-location.md)：共享表文档迁入 architecture/ → database-shared-tables.md + 跨项目协作规范。
- [ADR 0007](adr/0007-database-docs-split-by-table-family.md)：数据库设计文档按表族拆分（Superseded，2026-10-17 被 [ADR 0012](../adr/0012-database-design-doc-consolidation.md) 取代）→ 原两文合并入 [数据库设计](../architecture/database-design.md) 并归档 history/。
- [ADR 0008](adr/0008-design-doc-scope-reshuffle.md)：设计文档域职责重划 → design/index.md 职责登记处。
- [ADR 0009](adr/0009-closed-plan-archival.md)：关闭计划默认归档 → doc-governance「归档与删除」两态判定。
- [ADR 0011](adr/0011-artifact-placement-hygiene.md)：仓库产物三类落位 → [storage-conventions](../standards/storage-conventions.md) D-1～D-4；D-5 已由 QED-075 W-6 完成。

逐日工作记录、旧 tracker 和被当前设计完整承接的文档不再复制归档，可从 Git 历史恢复。当前事实入口是[文档索引](../index.md)。
