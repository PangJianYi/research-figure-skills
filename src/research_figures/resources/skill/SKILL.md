---
name: research-figure
description: Formal publication-grade scientific figure specification, Python multi-panel composer (FigureBoard), journal policy engine, CVD/geometry/claim-data auditor, and MCP toolkit. Use when designing, scripting, revising, auditing, or packaging scientific plots, multi-panel manuscript figures, microscopy panels, molecular structure layouts, or evidence-bound schematics.
---

# Research Figure Skill

自包含科研绘图规范、期刊尺寸策略、Python 多面板拼版引擎（`FigureBoard`）与独立检查工具（`rfig`）。

## 执行入口

1. **先核数据与期刊**：运行 `rfig presets` / `rfig inspect-data <file>`，或调用 MCP `rfig_inspect_dataset` / `rfig_resolve_journal_policy`，拿到真实列名、缺失值、样本量 $n$ 与目标期刊栏宽（mm）。
2. **遵循工作规范**：读取 [AGENTS.md](AGENTS.md) 掌握双轨构建流程（Python `FigureBoard` / YAML 契约）、数据诚信红线与职责边界。
3. **按任务加载规则**：从 [rules/](rules/) 仅加载当前任务对应的规则文件：
   - [rules/layout.md](rules/layout.md)（核心信息、期刊尺寸、`FigureBoard`、paper/slides/poster）
   - [rules/plots.md](rules/plots.md)（图型决策树、个体点/误差棒/样本量、内置统计图函数）
   - [rules/style.md](rules/style.md)（色盲调色板、荧光伪彩、印刷字号与矢量字体嵌入）
   - [rules/imaging.md](rules/imaging.md)（显微/印迹无损拼版与比例尺、蛋白结构工具路由）
   - [rules/audit.md](rules/audit.md)（`SemanticGraph`、`rfig check`、`rfig mcp` 与投稿打包）
4. **实图检查**：出图后运行 `rfig check <figure.pdf> --journal <journal> --cvd-proof`（或 Python `check_figure(fig)`），并查看渲染 PNG 与 `*_accessibility_proof.png` 确认无裁切、无重叠且色盲/灰度可读。
