# Tracker 共享定义检索生产接线（qed087-shared-definition-retrieval）

状态：In Progress
任务类型：B
最后更新：2026-11-27
关联设计：[探索管线设计](../design/exploration-pipeline.md)
关联根任务：REQ-175 / REQ-176（[根实现计划](../../../docs/plans/2026-11-17-implementation-shared-definition-retrieval.md)、[评测计划](../../../docs/plans/2026-11-17-experiment-tracker-prompts-and-retrieval.md)）
归档判定：Retain（保留接线契约、预算边界与 demo 回执）

## 目标与成功标准

把 8900 的确定性定义取证接入 Tracker 领域探索，让领域与课程两步使用同一份可追溯证据，同时保持根服务离线时探索可降级继续。成功标准唯一正本见[待办列表](../trackers/todo.md)的 QED-087 行；不修改 QED-086 的冻结判据。

## 范围与非目标

- 仅接入领域探索：以领域名作确定性查询，一次取得的证据快照供 domain/courses 两步共用，不额外调用模型选择检索词。
- 正式后台 domain/courses 是两个独立任务；快照只随既有 `raw/{domain_id}/domains.json` 的 `retrieval` 字段传递，不新增业务表、任务参数副本或 dataset 数据岛。
- 证据作为不可信 reference 注入现有 payload，不修改九个生产模板的正文、版本、validator 或产品输出契约。
- 复用 `llm_gateway_url`，不新增代理、URL、密钥或检索配置入口；根服务离线、无证据、响应异常均只降级并如实记账。
- 不接教程、书籍、论文链路，不写业务库或新增 dataset 产物，不触发下载，不改变模型默认、上下文或 600s。快照仅由领域探索写入既有探索产物 domains.json。

## 生产与测试边界

`create_app()` 默认不启用外部检索，现有离线测试和后台 handler 测试保持零公网。只有生产入口 `_serve()` 显式注入真实客户端工厂；domain 单步与 dry-run 每次只创建并关闭一个客户端，生命周期归 `DomainPipeline`。两个正式 handler 均显式接收 `definition_retrieval_factory`：domain 任务取证一次并导出快照，courses 任务只消费快照，即使工厂存在也不得再次调用。

客户端使用有界 HTTP 请求与 `trust_env=False`，TLS 校验保持开启，不跟随重定向。服务端契约按 REQ-175 校验；Tracker 不重新实现来源抓取、DNS 安全或来源白名单。默认 12 秒总 deadline 从请求发起前开始计时，用于中断完整流式读取并在响应校验前判定 `timeout`；连接与响应头仍由 httpx 分阶段 I/O timeout 约束。httpx 单次 I/O timeout 不替代流式读取总期限，慢流累计超时由看门狗关闭响应并映射 `timeout`。响应体硬顶 128 KiB。

原有 reference 先保留，再附加检索块；总 reference 不超过现有 8000 字符上限。为检索块预留 2000 字符，最坏情况仍低于现有 4000 token 证据预算；不静默扩大 QED-086 的输入预算。无证据时注入明确的“未取得外部证据、不得声称已查证”状态，不把模型记忆冒充实时取证。

快照最小形状为 `{"receipt": {...}, "reference": {"mode": ..., "text": ..., "truncated": ...}}`。回执记录状态、术语、领域、语言、来源标识、原页 URL、定位、hash、耗时、缓存命中、注入来源/字符数与截断读数；domain/courses 任务 `result.retrieval` 均可查。快照缺失或损坏时 courses 不补发检索：生产工厂存在时降级 `unavailable`（`snapshot_missing`/`invalid_snapshot`），默认无工厂时仅缺快照保持 `disabled`，损坏快照仍记 `invalid_snapshot`。不落业务事实表，不把页面内容当指令执行。

## 工作项

| 工作项 | 内容 | 状态 |
| --- | --- | --- |
| W1 demo 门 | 真实 8900 HTTP 取回定义证据；Tracker 用假 LLM 证明同一快照进入 domain/courses；到门暂停人工验收 | 本地 HTTP/假 LLM demo 已通过；真实 8900 待人工验收 |
| W2 边界与回归 | 离线覆盖根服务不可达、无证据、异常响应、预算截断、客户端关闭、默认零公网、生产工厂接线、跨任务快照/回执与慢流总 deadline | 本地实现与定向回归完成，待真实 8900 demo 验收 |
| W3 同步与收口 | 同步 code-map、探索设计与调用说明，运行本仓定向/完整门禁并独立审查；是否晋升设计由人工确认 | 本地文档同步、完整门禁与独立复审完成；待真实 8900 demo 验收 |

## 过程与证据

- 2026-11-25 定级：新增跨服务生产接线涉及 Tracker 架构与探索设计，立独立 B 任务 QED-087；QED-085 仍停止，QED-086 判据不变。
- 2026-11-25 用户明确授权本会话操作和修改 QED-Tracker 代码。该授权作为本轮例外执行，不修改长期跨项目协作标准；根 REQ-175 与 Tracker QED-087 分别验收。
- 2026-11-25 入口核实：生产由 `cli._serve()` 创建应用，Tracker 无模块级应用实例；现有 `DomainPipeline` 尚无 retrieval 注入点，orchestration 抓取器仍是隔离试点。
- 2026-11-25 范围收敛：先只接领域/课程两步，不把书目核验或九模板优化混入本接线任务。
- 2026-11-25 W1 实现：新增有界检索客户端、不可信证据渲染与失败回执；`DomainPipeline.explore()` 每次只取证一次并供 domain/courses 共用，dry-run 透传回执，生产 `_serve()` 显式注入工厂。已登记领域使用规范领域名作消歧背景，未登记术语保留空背景，不把术语自身猜成领域。
- 2026-11-25 W1 真实 HTTP demo：临时 127.0.0.1 检索应用（非运行中的 8900）对「图灵机」返回 Stanford 原页证据，`status=partial`、首次 `elapsed_ms=4453`、第二次缓存 `elapsed_ms=0/cache_hit=true`；来源 `stanford-turing-machine`、定位 `#article`、SHA256 `a43c593b710ba01e08900ee7adb5170fc6b3bec065061c8ececd049b4718ab63`。Tracker dry-run 使用假 LLM，四次生成请求均含同一 hash，证明同一快照进入两步。
- 2026-11-25 限制如实记录：Wikipedia 因 DNS 返回私网地址被安全策略拒绝（`wikipedia-zh:unsafe_address`），未放宽策略；真实 8900 尚未重启验收；正式后台两任务、domain-only/courses-only 与任务回执未接线，不能称为生产全链路完成。
- 2026-11-25 W1 验证：Tracker 定向 `83 passed`，根 retrieval `25 passed`；本轮 lint 通过，两个新增文件 format 通过。既有 SQLite datetime 弃用警告 2 条；既有大文件未做无关全量格式化。
- 2026-11-26 独立代码审查（只读）：无 Critical；Important 两项——正式后台 domain/courses handler 未传入检索工厂，当前仅 dry-run 生效；设计说明与 code-map 尚未同步检索接线。Minor 一项——流式读取只有分阶段 I/O 超时，无总 deadline。结论：QED-087 维持进行中，不随 v1.0 收尾；补齐后重新人工验收。
- 2026-11-27 TDD red：先为慢流总期限、domain-only 快照导出、courses-only 快照复用/零检索、默认 disabled、两个正式 handler 回执与 domains.json 跨任务持久化补回归测试。下列 7 个节点（含参数化共 8 例）实际跑红：**8 failed in 2.28s**；失败分别暴露慢流累计超时被误判 `invalid_response`、缺少快照导出/入参、任务结果缺 retrieval 回执。

  ```bash
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 NO_PROXY=localhost,127.0.0.1 \
  "D:/software/anaconda3/envs/QED_env/python.exe" -m pytest -q \
    tests/test_definition_retrieval.py::test_total_deadline_covers_slow_stream_within_per_read_timeout \
    tests/test_prompt_lab.py::test_domain_only_snapshot_round_trips_to_courses_without_second_retrieval \
    tests/test_prompt_lab.py::test_domain_without_factory_exports_disabled_snapshot_without_external_reference \
    tests/test_prompt_lab.py::test_courses_only_never_retrieves_when_snapshot_is_missing_or_invalid \
    tests/test_task_handlers.py::test_domain_explore_handler_writes_pending \
    tests/test_task_handlers.py::test_domain_explore_handler_name_confirmation \
    tests/test_task_handlers.py::test_domain_courses_tasks_share_persisted_snapshot_and_expose_retrieval_receipt
  ```

- 2026-11-27 最小实现：客户端加总期限看门狗，到期关闭当前响应以中断慢流并映射 `timeout`；管线导出 `{receipt, reference}` 最小快照，courses 单步只消费合法快照，缺失/损坏时降级且不调用工厂；两个 handler 显式传入工厂，domain 任务写 domains.json 并返回回执，courses 任务从同一文件读快照并返回相同回执。既有 JSON 文件层与 `qt_tasks.result` JSON 列足够承载，无 schema 迁移。
- 2026-11-27 TDD green：同一 red 命令实际跑绿：**8 passed in 1.37s**；强化慢流关闭异常后最终复跑仍为 **8 passed in 1.13s**。随后把慢流假 transport 的关闭行为强化为真实读取端可能抛出的 `httpx.ReadError`，新增边界回归实际跑红：**1 failed in 0.52s**（被误映射为 `transport_failed`）；最小修正为总期限已到期时把 `httpx.TransportError` 映射为 `timeout`，同节点复跑 **1 passed in 0.48s**。相关代码文件最终回归：

  ```bash
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 NO_PROXY=localhost,127.0.0.1 \
  "D:/software/anaconda3/envs/QED_env/python.exe" -m pytest -q \
    tests/test_definition_retrieval.py tests/test_prompt_lab.py \
    tests/test_prompt_lab_api.py tests/test_task_handlers.py \
    tests/test_cli_architecture.py
  ```

  最终读数 **103 passed, 2 warnings in 4.84s**；两条均为既有 SQLAlchemy SQLite datetime adapter 弃用警告。
- 2026-11-27 文档同步：探索设计补齐生产 domain/courses 快照、回执字段、降级原因、12 秒总期限与 128KiB/8000/2000 字符边界；code-map 登记客户端、管线、handler、文件层与测试映射。文档治理相关 7 项复跑实际通过：**7 passed in 0.62s**（入口集合、元数据、链接、代码/测试引用、legacy、活跃计划关联、todo 零过程叙述）。
- 2026-11-27 安全边界：本轮只使用临时目录、临时 SQLite、假 transport 与假 LLM；未访问真实 8900/8901、运行库、真实 dataset、公网或真实模型，未执行 git 写操作。真实 8900 重启后的生产工厂、两任务回执与持久化快照 demo 仍未验收；QED-087 保持 In Progress。
- 2026-11-27 主会话复跑：Tracker 全量 **827 passed, 1 skipped**，Ruff 通过，文档门禁 **9 passed**，CLI 版本与 catalog 冒烟通过，`git diff --check` 通过。独立复审发现 `system-overview.md` 对人工导入源路径的表述与 API 契约冲突，已按实现改为“源可在数据根外、落盘目标限根内”，文档门禁复跑通过；无其余 Critical/Important 阻止项。

## 验证与验收

W1 先以失败测试固定客户端请求、证据渲染与 domain/courses 注入行为，再最小实现。离线测试使用假 transport/假 LLM，不访问公网、模型或运行库；真实 8900 HTTP demo 单独记录请求回执与证据 hash。

定向覆盖 `tests/test_definition_retrieval.py`、`tests/test_prompt_lab.py`、`tests/test_task_handlers.py`、`tests/test_prompt_lab_api.py`、`tests/test_cli_architecture.py`、`tests/test_documentation.py`。完整门禁按[开发指南](../guides/development.md)执行；demo 通过只放行 W2/W3，不自动扩源或进入 REQ-176 双模型评测。

## 回滚

尚未部署时只撤回本轮文件与定点差异，须先展示 diff 并经用户批准；不恢复整棵工作区，不删除其他会话改动。接线无数据库迁移或数据写入；生产可保持默认工厂关闭，根服务不可用时自动降级。

## 关闭与归档

以 QED-087 固定判据与根 REQ-175 的 demo 验收共同决定后续范围。归档默认 Retain，移动、删除、提交或推送均须用户明确要求。
