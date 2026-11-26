# 本地模型链路指南

状态：Current
最后更新：2026-11-01

本指南说明 QED-Tracker 的模型调用通路、能力包络、入链预算与日常运维动作。数值取自
2026-11-01 的 A-1/A-2/A-3 实测（记录在 [LLM 链路收尾遗留计划](../plans/2026-11-01-llm-chain-residuals.md)），
与 `qed_llm_calls` 留痕可对照回读。链路取舍的设计口径见
[论文发现设计](../design/paper-discovery.md)与[服务管理设计](../design/service-management.md)。

## 1. 通路与开关

| 模式 | 触发值 | 落点 | 留痕写入方 |
| --- | --- | --- | --- |
| 默认（本地） | `QED_API_SELECT=qed-engine` | 8900 网关 `/api/v1/llm/text` → 本地文字槽位（`qwen/qwen3.5-9b`，LM Studio 5001） | 8900 网关（`service=qed_engine mode=local provider=lmstudio`） |
| 备用（云端） | `QED_API_SELECT=api` | 直连 dashscope 兼容模式，模型取 `QED_MODEL` | 本仓（`service=qed_tracker mode=api`） |

- 切换只改环境变量，不改代码；`qed-engine` 模式不接触密钥。
- 两条链路的留痕共用同一张 `qed_llm_calls`，用 `prompt_template` + `mode` 就能做同契约对比；
  人工对照片见 `scripts/qed072a_dual_chain.py`（默认只跑本地半程）。

## 2. 能力边界（2026-11-01 实测）

| 项 | 实测值 | 说明 |
| --- | --- | --- |
| 上下文窗口 | 40,960 token | 根仓库 registry 声明（`backend/qed_engine/services/llm/registry.py`）；旧口径 16384/19000 已作废 |
| 输入字符上限 | 英文约 235k、中文约 70k（`max_tokens=128`） | 溢出是硬失败（网关透传 HTTP 400），不是静默截断；本机无 GGUF tokenizer，按字符边界当操作上限 |
| 输出下限 | `max_tokens ≥ 1,024` | ≤256 时 9B 的思考链吃满预算、正文必空；结构化 JSON 契约建议 ≥2,048 |
| 单次耗时 | 35~300s | `book-confirm` 118.7s、`mainline-prefill` 79~154s、`book-query` 40.6s；网关读超时 300s |
| 契约稳定性 | 四条契约一次通过、repair 0 次 | 越界指令（候选描述/作者字段注入）被判为数据，未改变输出值域 |

真实链路观测到的最大输入是 `paper-plan/assess@v1` 的 16,101 字符，距中文上限约 4.4 倍——
**当前瓶颈是输出预算与耗时，不是输入规模**。

## 3. 逐链预算

窗口 `W = 40,960`，规则：`输入预算 + max_tokens + 余量 ≤ W`；输入预算按「中文 1 字符 ≈ 1 token、
英文 4 字符 ≈ 1 token」保守换算。

| 链路 / 契约 | 输入预算 | `max_tokens` | 余量 |
| --- | --- | --- | --- |
| 探索段1 `domain-explore/domain@v9` | 16,384 | 16,384 | 8,192 |
| 探索段2 `domain-explore/courses@v9` | 12,288 | 16,384 | 12,288 |
| 探索段3 `course-explore/nominations@v4`、`tutorials@v5` | 8,192 | 8,192 | 24,576 |
| 论文计划 `paper-plan/plan@v2` | 4,096 | 2,048 | 34,816 |
| 论文评分 `paper-plan/assess@v1` | 18,432 | 4,096 | 18,432 |
| 书籍检索词 `book-query/variants@v1` | 2,048 | 1,024 | 37,888 |
| 书籍确认 `book-confirm/assess@v1` | 4,096 | 2,048 | 34,816 |
| 主线预填 `mainline-prefill/prefill@v1` | 2,048 | 2,048 | 36,864 |

新增契约先查窗口再定 `max_tokens`。探索链代码里的 `max(…, 16384)` 硬下限仍在
（`src/qed_tracker/prompt_lab/pipeline.py`），放宽归 QED-073 Q73-b；上表是口径，
不改变各链现有默认值。

## 4. 运维动作

- **探活**：`GET /api/v1/models/qwen` 看 `ready` / `health_state`；`GET /api/v1/health` 看网关。
- **重启槽位**：`POST /api/v1/models/qwen/restart` → `{"status":"starting"}`，等 `ready:true` 再发调用。
  该操作会打断此槽位上其他窗口在跑的请求，先确认没有并发长调用。
- **挂起判据**：连续两次 300s `ReadTimeout` 且 `ready` 仍为 true，按挂起处理并重启槽位；
  首轮 `ReadTimeout` 后的重试可能整体失败，这是槽位已卡住的信号。
- **留痕回读**：`GET /api/v1/llm/calls?prompt_template=…&start=YYYY-MM-DD`。
  单条 prompt/response 超 65,535 字节时网关写库失败但不改调用结果（见[缺陷台账](../plans/2026-09-14-bugfix-ledger.md) BUG-008），
  超长调用需在 `tmp/` 另行存证。
- **备用面探活**：把 `QED_API_SELECT` 临时置为 `api` 发一次 `max_tokens=64` 的小调用即可；
  账号侧额度耗尽时返回 `HTTP 403 Free quota exhausted`，此时备用面不可用，先处理账户侧再重试。

## 5. 调用链设计约束

- 模板注册表（`src/qed_tracker/prompt_lab/templates.py`）是 prompt 文案与校验器的唯一事实源；
  调用方只经 `get_template` 取用，编号格式 `task/step@vN` 并落到 `qed_llm_calls.prompt_template`。
- 结构化契约 = 严格 JSON 校验 + 一次修复重试（复用同一模板与预算）；判断只落 `qt_sources`
  留痕与 `qed_llm_calls` 审计。
- 模型只产出检索计划与可审阅的评估结论，不写资源事实、不触发下载；落盘与登记只由确定性服务执行。
- 无留痕＝未发生：受控的真实调用必须能在 `qed_llm_calls` 按 `prompt_template` 回读到。
