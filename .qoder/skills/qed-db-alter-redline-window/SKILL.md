---
name: qed-db-alter-redline-window
description: Use when adding or changing columns on QED private MySQL tables (qt_*): backup → ALTER → model sync → ensure_schema window, 迁移脚本, production-db red line. Trigger on 加列, ALTER, 迁移脚本, 生产库红线.
---

# 私有表加列的 ALTER 窗口

## 为什么必须先 ALTER

`db/schema.py` 的自愈策略对**私有表列集漂移执行 DROP+CREATE**。先改模型再启动服务，会
**清空该库上这张表的数据**。因此列集变更只能走人工 ALTER 窗口，模型改动排在盘表之后。

**事实源在仓库，不在本技能**：先读项目侧契约正文，本技能只承载顺序与陷阱，
不复制列清单等易变事实。

## 步骤

1. **读红线正文**：目标仓库的私有表设计文档（QED-Tracker 为
   `docs/architecture/database-design.md` §7.2「私有表加列/改列红线顺序」，列契约见 §5.2 qt_books 节）与先例脚本
   `scripts/qed068_alter_book_kind.py` 头部 docstring（四步顺序已固化其中）。
   节名不确定时 `rg "DROP\+CREATE|红线" docs/` 定位，不凭路径名臆断。
2. **只读勘查**：经 `information_schema.COLUMNS` 比对模型列集与盘上列集，要求**双向零差**
   后才进入下一步。
   - **禁止调 `ensure_schema` 试探差异**——它执行 DROP+CREATE，勘查即事故。
   - 模型已含新列而盘上未 ALTER 时，**不得在打算保留数据的库上启动本版服务**。
3. **写幂等迁移脚本** `scripts/qedNNN_alter_<表简称>.py`，结构照抄先例，五段齐备：
   现状勘查（已有列/索引则跳过并报告，可重放）→ `--dry-run` 只打印待执行 SQL →
   备份（产出**可重放的 INSERT**，非仅建表语句）→ ALTER（`ADD COLUMN ... NOT NULL DEFAULT`
   与 `CREATE INDEX ix_<表>_<列>`，类型/宽度/默认值/注释与模型逐字对齐）→
   复核（重读列集与行数）。
   备份落点：联调库 `tmp/backups/<日期>-<任务>/<表>.sql`；生产窗口 `--backup-dir`
   指 `<data_root>/backups/<日期>-<任务>/`。
4. **严格四步顺序**（不可跳步、不可并行）：

   ```
   ① 备份 → ② 盘上 ALTER → ③ 之后才改 models.py → ④ ensure_schema → (0, 0) 核验
   ```

   - ② 在打算保留数据的库（临时/联调库）上人工执行，先 `--dry-run` 把 SQL 给用户过目。
   - ③ 与 ② 属同一批交付，但**执行窗口独立留痕**；同步列集断言测试
     （如 `tests/test_schema_mysql_smoke.py::BOOK_COLUMNS`）。
   - ④ 期望 `(0, 0)`（零 DROP、零 CREATE），行数与 ① 一致，存量行落默认值。
5. **登记 scripts/ 白名单守卫**：`tests/test_cli_architecture.py` 对 `scripts/**/*.py` 做
   **全集等值断言**，新脚本必须**同批**加入白名单，否则门禁必红。勿放宽为子集断言。
6. **真库只读冒烟**（联调库）：全量查询行数 == 迁移后行数且**每行携带新列**；按新列枚举值
   过滤各有一组命中/空集（尚无业务数据时空集属正常，注明后续哪一步填）；非法枚举值走预期
   状态码。任何带写的冒烟都须先备份。
7. **生产库红线留痕**：生产库本轮不执行 ALTER 时，在承载壳与台账写明①该库执行本 ALTER 前
   **不得启动本版服务**（显式表述，不留隐含）②上线窗口命令**原文**（含 `--dry-run` 与
   `--backup-dir`）③红线解除方式的**用户裁决**及其含义（改判走重建窗口的，同时写重建后的
   数据回填口径）④脚本保留与否及「若改回增量加列则再走一次」的口径。
   **改判须重新落笔**，标注改判日期与出处，不沿用旧红线表述。裁决归用户，本技能不代行。
8. **验证与登记**：逐条证据（列数 N → N+K、行数、索引名、备份路径、冒烟结果、门禁输出）
   写入承载壳的过程记录节（带日期戳），不写回 todo 行（todo「规则」节「成功标准冻结」）。

## 门禁

- 定向测试 + `ruff check src tests scripts`；解释器必用
  `D:\software\anaconda3\envs\QED_env\python.exe`（裸 `python` 为 3.10，缺 `tomllib` 会假红）。
- 默认测试不写运行数据库、不访问公网；真实数据根只读边界照旧。
- 收尾走 `qed-closeout`。

## 完成前自查

1. 勘查是否只用只读 SQL——未试探 `ensure_schema`、未在保留数据的库上启动本版服务？
2. 顺序是否为 备份 → ALTER → 模型 → `(0, 0)` 核验，且行数不变有输出证据？
3. 列的类型/宽度/默认值/注释与脚本 SQL 是否逐字一致？
4. `test_cli_architecture.py` 白名单是否已含新脚本，定向门禁是否全绿？
5. 生产库红线（或改判口径）是否已显式落文档，含上线窗口命令原文？
