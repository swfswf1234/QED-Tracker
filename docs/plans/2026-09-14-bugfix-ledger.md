# 缺陷修复台账（bugfix-ledger）

状态：In Progress
任务类型：Defect
最后更新：2026-10-16
需求方：用户
目标项目：QED-Tracker
评审方：用户
关联 Tracker：QED-070
归档判定：长期滚动台账，不随版本归档；条目闭环后保留记录

## 用途

集中登记后续发现的问题与 bug，跟踪现象、根因、修复与验证，避免缺陷散落在各计划中。
本台账是 v1.0 期间的滚动缺陷入口；高严重度或跨模块缺陷可另拆独立 `plans/` 文档，本台账登记指针。

## 台账

| ID | 发现日期 | 严重度 | 现象 | 根因 | 修复 | 验证 | 状态 | 关联 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BUG-001 | 2026-09-26 | 中 | gateway（`qed-engine`）模式下模型返回空正文时，调用被判成功并把空串当回答穿透给编排层，失败只以「模型输出不是严格 JSON」间接暴露 | 8900 对 `reply=""` + `success=true` 的行照常记 `status=success`（实测 `qed_llm_calls` id=25/26/29/30 四行 `response` 全空）；`llm_client.py:187` 只校验 `isinstance(reply, str)`，缺 direct 侧 `finish_reason` 的等价件 | 未修复：修复口径待裁决（gateway 侧空正文应抛可区分错误，还是由编排层判空即失败） | 待门禁；根因证据见 QED-067 计划「067-1 网关端到端冒烟结论」067-1e | 待分析 | QED-067（067-1）、`src/qed_tracker/llm_client.py` |
| BUG-002 | 2026-09-26 | 低 | `tests/test_orchestration.py::test_evidence_packer_trims_deterministically_and_records_budget_omissions` 红：180 token 预算下只保住 `wiki-01`，测试期望保住 `wiki-01`+`mit-01` | **2026-10-16 定性（系统化调试，探针实测）**：记账口径 `_estimate_tokens=ceil(len(json)/4)` 对**整串序列化**收费（键名、引号、逗号、`truncated` 布尔全算），分配口径 `character_limit=(max_tokens*2)//field_count`（`field_count=16+14*源数+4*家族数`）只给**字段值**分字符、结构开销不进分配式。180 预算下实测：2 源束 826 字符＝207 token（3 源 989＝248，1 源 644＝161），超预算 27 token，故收缩循环弹掉 `mit-01` 是**按记账口径正确执行**；而容量承诺 `source_slots=max_tokens//64`＝2 在该预算下从未能兑现。原登记假设「2026-09-26 标识符改走 `ident(_IDENT_LIMIT=64)` 不再截断，因而挤出第 2 源」**已被单变量实验否证**：只把 `ident` 换回 `clip(character_limit)`、其余一字不动，2 源束 est 207→194 仍 >180（标识符只贡献 13 token）。git 侧 `evidence.py` 与 `test_orchestration.py` 由同一提交 `94c95f2` 新增（提交正文自写「已知红测」），不存在该用例曾变绿的版本＝**不是回归，是从未成立的期望** | **已修复（2026-10-16 用户裁决取丙＝只改测试预算、不动编排线生产码）**：该用例 `max_tokens` 180→**230**，预算断言同步改 230。取值来自实测窗口：「3 源里保住 2 源且 Stanford 记 `omitted_for_budget`」成立的区间是 [208, 252]（254 起 3 源全进即不再省略，196~206 只保 1 源），取窗口中点 230 使距两侧悬崖各 22/24 token。承诺侧与记账侧口径不一致**不随本条关闭**，拆出 BUG-006 继续滚动 | `pytest tests/test_orchestration.py -q` → **17 passed**（修复前 1 failed / 16 passed，单跑断言 `assert ['wiki-01'] == ['wiki-01', 'mit-01']`）；实测数据见 `tmp/probe_bug002_packer.py`（逐选集 est）、`tmp/probe_bug002_hypo.py`（否证实验）、`tmp/probe_bug002_pick.py`（预算-存活源数取值表） | 已关闭 | QED-067（067-3/067-4）、`src/qed_tracker/orchestration/evidence.py`；**同时解除 QED-072 W-8 步骤 5 的验收前提**（待裁项 Q72-g 的阻塞条件已消） |
| BUG-003 | 2026-09-26 | 低 | Windows GBK 控制台下 `qed-tracker --json catalog show math-qe` 取不到目录：CLI 返回 `{"error": "'gbk' codec can't encode character '\u0151' ..."}` | `cli.py` 输出未做编码兜底（随控制台 code page），而冻结目录标题含 Latin 扩展字符（macron）；`PYTHONIOENCODING=utf-8` 下同一命令正常，说明是输出编码声明缺失而非数据损坏 | 未修复：发现于 QED-071 B 轮 CLI 冒烟，与拆岛无关；修复口径待裁（stdout 走 `errors="replace"` 还是显式强制 UTF-8） | 复现：GBK 控制台运行该命令 → error JSON；加 `PYTHONIOENCODING=utf-8` → 正常输出 | 待分析 | QED-071（B 轮冒烟证据）、`src/qed_tracker/cli.py` |
| BUG-004 | 2026-09-30 | 中 | 需求方（QED-Engine 根仓库）领域维护表单的 description/scope/level/stages 四字段用户填写后对探索结果毫无影响：领域探索后台任务只把领域名送入 domain 提示词，`scope_hint` 取模板内置默认；同时探索回写无条件覆盖用户已写的 `description`、`stages` 恒被 `STAGES` 常量替换，`level` 仅输出缺失时回退 | `api/main.py` 的 `_domain_explore_handler` 调 `explore_domain_only(domain.name, mode=mode)` 未透传域行其余字段；`prompt_lab/pipeline.py` 的 `scope_hint` 默认为模板常量 `_DEFAULT_SCOPE`；回写处按「输出优先」取 `domain_report` 值。附带同源缺陷：`explore_courses_only` 用 `domain_info.get("level", _DEFAULT_SCOPE)`，键存在但为空串时不把空值兜底为默认范围 | 待分析（需求方按跨项目协作规范登记，承接与修复归本仓库会话；目标口径＝四字段进入 domain 提示词、`scope` 非空时覆盖内置边界、用户写过的 `description` 保留仅空值取生成结果、空串一律回退默认范围） | 待补（修复后按本仓库门禁：领域探索相关定向测试 + 全量门禁 + 真实探索回执） | 待分析 | 根仓库 REQ-103（`docs/trackers/todo.md`）+ 设计口径 downloads-ui.md §3.1 |
| BUG-005 | 2026-10-15 | 中 | 真实 8901 冒烟一单中，arXiv 论文 `2504.15268`（书行 `mathadvanced-b20`）下载与字节校验全通过，却在机器验收阶段被判 `('PDF 已加密',)` 拒绝落盘，书行转 `failed`、`holding=missing`；同轮 `mathadvanced-b21`（`2511.03618`）正常 `downloaded`/`owned` | `downloader.py:96-97` 的验收门对 `is_encrypted` 一律拒绝，且 `downloader.py:77` 明示「空密码可解的属主加密同样拒绝」（QED-050 口径）。arXiv 以权限位加密发布论文是常见形态，`pypdf.decrypt("")` 成功即内容完全可读，因此该口径在现网有已知误伤面 | 待裁决：三选一——① 空密码可解即放行并在 `qt_sources.note` 留加密标记；② 维持拒绝但补人工指引文案（说明属主权限加密而非真口令）；③ 仅 `kind=paper` 通路放行、教材通路保持严格（冻结目录严格匹配约束不受影响）。口径变更须同步 `design/download-pipeline.md` 与测试 | 复现：`POST /api/v1/books/mathadvanced-b20/fetch` → 任务失败，`GET /api/v1/books?kind=paper` 复核得 `status=failed`/`holding=missing`；直连探针取回同一论文 `200`、2,234,089 B、sha8 `b79ce3ac`、`is_encrypted=True`、`decrypt("") -> 1`、50 页、可抽正文 121,239 字符（只写仓库 `tmp/smoke/`，测后删除、不碰数据根）。证据另见 QED-068 计划「C 步交付（二）」第 7 条 | 待分析 | QED-068（068-4 C 步真实冒烟）、`src/qed_tracker/downloader.py`、QED-050 验收口径 |
| BUG-006 | 2026-10-16 | 低 | `EvidencePacker` 的容量承诺与预算记账是两套未对齐口径：`source_slots=max_tokens//64` 宣称装得下 N 源，能否真装下由 `ceil(len(json)/4)` 决定，小预算区承诺虚报（180 宣称 2 源、实际只交付 1 源）。另实测 `max_tokens=150` 时源被收缩到**空集**（靠 `estimated_tokens <= max_tokens or not selected` 兜住，返回 0 源束） | 分配式 `character_limit=(max_tokens*2)//field_count` 只为字段值分配字符，键名与结构标点开销不进分配式、却在记账时被收费；`*2` 经验系数在生产默认 4300 token 下余量极大（4 源约 2400）故被掩盖，小预算下失效 | 未修复：修复归编排线（QED-067 窗口）。口径候选＝甲 把结构开销计入分配式使承诺兑现／乙 修正 `source_slots` 使其不再虚报。「至少保一条源」是否属编排契约（0 源返回可否接受）一并待定性 | 证据：`tmp/probe_bug002_pick.py` 取值表（196→1 源、208→2 源、254→3 源）；生产默认预算下无实际故障，属设计缺口 | 待分析 | QED-067（067-3/067-4）、`src/qed_tracker/orchestration/evidence.py`；由 BUG-002 定性轮拆出 |

## 规则

- ID 使用 `BUG-<三位序号>`（如 `BUG-001`）。
- 严重度只允许 `高 / 中 / 低`；状态只允许 `待分析 / 修复中 / 待验证 / 已关闭`。
- 修复前先按系统化调试定位根因，**禁止猜测性修复**；`待验证` 必须补门禁输出证据。
- 跨项目缺陷按[跨项目协作规范](../standards/cross-project-collaboration.md)登记请求，不越权改对方仓库。
- 条目关闭后保留在本台账（长期滚动），不随版本归档。
- **v1.0 收口口径（2026-09-24 链条评审轮）**：v1.0 末期（任务链条 E 收口轮）所有条目须
  `已关闭` 或经用户裁决移交下期；台账本身继续滚动。
- **2026-09-30 用户裁决**：QED-070 行自本期计划表移入 todo「普通任务轮」滚动承载；台账机制与 BUG-001~003 不变、继续在本台账闭环；v1.0 末期收口口径继续沿用。
