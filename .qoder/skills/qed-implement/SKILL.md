---
name: qed-implement
description: Use when implementing code in the QED repos — locates the module via the repo's standard mapping (code-map), enforces TDD and the test isolation rules. Trigger on 实现, 编码, 写代码, 修改代码.
---

# QED 编码实现（code-map 定位 + TDD）

## 步骤

1. **定位模块**：在标准映射「模块映射」（`docs/architecture/code-map.md`）找到模块职责、状态、设计关联（DesignRef）与关联测试；契约变化先完成 ADR/设计，再改实现、code-map 与语义测试。实现前对照 `design/` 文档与已批主计划范围——本仓库以**文档控制代码**，文档未提及的功能不加，缺失先回文档面补设计再裁决。
2. **私有表加列先走红线**：给 `qt_*` 私有表增改列时调用 `qed-db-alter-redline-window`（备份 → ALTER → 模型同步 → `ensure_schema` 返回 `(0, 0)` 的窗口），不得依赖自愈重建——私有表列集漂移执行 DROP+CREATE，会清空数据。
3. **先写测试**：涉及契约/状态机/迁移/行为变化，先写会失败的测试（调用 `test-driven-development`），再写实现使其通过。
4. **遵循分层**：实现前读取[代码规范](../../../docs/standards/code-standards.md)与[存储与临时目录规范](../../../docs/standards/storage-conventions.md)，再按标准映射「测试门禁」的测试分层与治理契约测试规范执行。
5. **同步映射**：模块新增/移动/删除时，同一变更内同步 code-map 与关联设计文档；先用 `rg "旧路径"` 全库确认无残余引用。
6. **记录过程**：每批实现与取证的进展写入承载壳的过程记录节（带日期戳），不写回 todo 行（todo「规则」节「成功标准冻结」）。
7. **验证**：运行标准映射「开发/联调门禁」指南的「验证门禁」节全部命令（收尾口径见 `qed-closeout`）。

## 隔离铁律（必须遵守）

- 默认测试不访问公网、不要求 API key、不调用外部模型服务、不写运行数据库。
- 测试只用临时目录，禁止读写真实数据根。
- 来源适配器只搜索和解析下载地址；文件写入、重试、校验、哈希、去重必须经过通用服务。
- TLS 校验默认开启，只能由用户显式配置关闭。
- 仓库相对路径用 `Path(__file__).resolve().parents[N]` 推导，不依赖工作目录。
- 开发临时文件（探针脚本、捕获输出、一次性编辑脚本）一律落仓库 `tmp/`；`logs/` 只存放服务运行产物；重要过程数据落 `QED_DATA_ROOT` 的 `tmp/qed-tracker/` 分桶（[存储与临时目录规范](../../../docs/standards/storage-conventions.md)）。
- 每次真实 LLM 调用必须落 `qed_llm_calls` 并可按 `prompt_template` 回读；无留痕视为未发生，不得声称冒烟完成。

## 调试

遇到 bug 或测试失败，先调用 `systematic-debugging` 定位根因，禁止猜测性修复；可复现缺陷先补回归测试再修复。
