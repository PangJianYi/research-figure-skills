# Research Figure（`rfig`）

**简体中文** | [English](README.en.md)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Release: v3.0.0](https://img.shields.io/badge/Release-v3.0.0-0072B2.svg)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

Research Figure 是面向学术论文与科研展示的绘图规范、Python 多面板拼版库（`FigureBoard`）、期刊规格检查器（`rfig check`）与本地 MCP 服务（`rfig mcp`）。它专管定量数据图、多面板论文图、原始显微/印迹无损拼版、分子结构外源渲染图整合与证据绑定示意图；通用软件架构、UML 或产品流程图交由工程绘图工具处理。

![Nature 双栏 5 面板示例（183 x 112 mm）](examples/showcase.png)

*由 [examples/showcase.py](examples/showcase.py) 按 Nature 双栏物理尺寸（`183 × 112 mm`）生成并通过 `rfig check --journal nature --strict`；配套四联色盲与灰度图见 [examples/showcase_cvd.png](examples/showcase_cvd.png)。*

## 仓库结构

| 路径 | 职责 |
|---|---|
| [SKILL.md](SKILL.md) | Agent Skill 根目录入口（支持直接软链挂载） |
| [AGENTS.md](AGENTS.md) | 工作顺序、双轨构建方式、规则路由与约束 |
| [rules/](rules/) | 5 份按需加载规则：`layout.md`、`plots.md`、`style.md`、`imaging.md`、`audit.md` |
| [src/research_figures/](src/research_figures/) | Python 包：`style`、`plots`、`board`、`policy`、`render`、`audit`、`agent`、`mcp`、`cli` 与内置 `resources/`（`profiles.yaml`、`sources.yaml`、`contract.schema.json`） |
| [examples/](examples/) | 5 面板 Nature 示例（`showcase.py`）与声明式契约样例（`contract/`） |
| [packages/npm/](packages/npm/) | npm CLI 包装包（`@yhyb24p/research-figure`）与 Linux x64 原生启动器配置 |
| [scripts/](scripts/) | 一致性与同步校验（`check.py`）、发版与打包（`release.py`） |
| [tests/](tests/) | 领域测试：`test_render.py`、`test_audit.py`、`test_cli.py` |

## 安装

Python（Linux / macOS / Windows，Python 3.11+）：

```bash
uv tool install research-figure-skills
rfig doctor
rfig self-test
```

本地源码运行：

```bash
uv sync --all-groups
uv run rfig doctor
```

Linux x64 也可通过 npm 安装原生启动器：

```bash
npm install -g @yhyb24p/research-figure
rfig setup
```

挂载为 Agent Skill：

```bash
# 方式 A：直接软链本地仓库
ln -s /path/to/research-figure-skills ~/.agents/skills/research-figure
ln -s /path/to/research-figure-skills ~/.codex/skills/research-figure
ln -s /path/to/research-figure-skills ~/.claude/skills/research-figure

# 方式 B：从已安装 wheel 复制安装（支持 codex / claude / antigravity / opencode / generic）
rfig agent install --agent claude --project .
```

## 快速上手

### 1. Python 多面板拼版（`FigureBoard`）

```bash
rfig presets
rfig inspect-data results/metrics.csv
rfig scaffold Fig1 --journal nature --width double --height-mm 112 --source results/metrics.csv
```

```python
from research_figures import (
    FigureBoard,
    annotate_significance,
    inspect,
    plot_kaplan_meier,
    plot_paired_slope,
    plot_strip_bar,
    plot_volcano,
)

board = FigureBoard.from_journal("nature", width="double", height_mm=112.0, medium="paper")
board.add_grid(2, 6, height_ratios=[1.0, 1.05])

ax_a = board.place("a", plot_strip_bar, data=df_a, slot=(0, slice(0, 2)), x="condition", y="activity", error="sd", title="Enzyme activity")
annotate_significance(ax_a, 0, 1, y=2.1, p_value=0.0014, test="Welch t-test")

board.place("b", plot_paired_slope, data=df_b, slot=(0, slice(2, 4)), x="timepoint", y="score", subject="donor", title="Paired donors")
board.place("c", plot_volcano, data=df_c, slot=(0, slice(4, 6)), x="log2fc", y="neglog10p", label_col="gene", title="Differential screen")
board.place("d", plot_kaplan_meier, data=df_d, slot=(1, slice(0, 4)), time="days", event="event", group="arm", title="Cohort survival")
board.place_image("e", "raw/cells.tif", slot=(1, slice(4, 6)), um_per_px=0.25, scale_bar_um=15, roi_px=(120, 46, 48, 48), channel_colors=["#E600E6", "#00C800"], title="Dual-channel ROI")

out = board.export("outputs/Fig1", figure_id="Fig1")
report = inspect(out / "Fig1.pdf", journal="nature", cvd_proof_path=out / "accessibility_proof.png")
```

- 将 `medium="paper"` 改为 `"slides"` 或 `"poster"` 可按比例缩放画布、字号与线宽。
- `annotate_significance` 要求显式传入统计检验名称与精确 $p$ 值。
- `place_image` 只读保留原图 `SHA-256`，要求显式 `um_per_px` 标定比例尺，并阻止 `healing`/`clone`/`content_aware`/`object_removal`/`generative_fill`/`ai_denoising`/`ai_super_resolution`。

### 2. 独立检查任意 Matplotlib / Seaborn / PDF 图表

```python
from research_figures import check_figure

report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

```bash
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit.md
rfig check raw/western_blot.png --screen-duplication --cvd-proof
```

检查覆盖页面外文字裁切（PyMuPDF `INFINITE_RECT`）、跨行文本重叠、Type 3 点阵字体与栅格化 PDF、最小印刷字号、精确 mm 尺寸、真实有效 DPI、Machado (2009) 红绿色盲与灰度四联图、非背景区块重复筛查，以及绑定契约时的双向主张-数据一致性核对。

### 3. 声明式契约渲染与投稿打包

```bash
rfig validate examples/contract/figure.yaml
rfig render examples/contract/figure.yaml
rfig check examples/contract/outputs/Fig1/Fig1.pdf --contract examples/contract/figure.yaml --cvd-proof --strict
rfig caption examples/contract/figure.yaml
rfig package examples/contract/figure.yaml --submission
```

支持 CSV、TSV 与 JSON 输入及显式变换（`dropna`、`filter`、`log10`、`log2`），未声明的缺失值、平滑或插值直接报错。

## 期刊尺寸与调色板

| 期刊 | 单栏 (mm) | 1.5 栏 (mm) | 双栏 (mm) | 最大高度 (mm) | Panel 字母 | 最小 / 推荐字号 | 快照状态 |
|---|---:|---:|---:|---:|---|---|---|
| Nature | 89 | 120 | 183 | 170 | 小写 (`a, b`) | 5 pt / 7 pt | `VERIFIED` (2026-09-11) |
| Science | 55 | 120 | 175 | 225 | 大写 (`A, B`) | 6 pt / 7 pt | `PROVISIONAL` |
| Cell | 85 | 114 | 174 | 230 | 大写 (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| PNAS | 87 | 114 | 178 | 225 | 大写 (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| IEEE | 88.9 | — | 181.6 | 230 | 小写 (`a, b`) | 6 pt / 8 pt | `PROVISIONAL` |
| Generic | 89 | 120 | 180 | 220 | 小写 (`a, b`) | 6 pt / 7.5 pt | `UNVERIFIED` |

Nature 主图规则依据 2026-09-11 快照核验，其余 4 家目前处于 `PROVISIONAL` 状态；投稿前请对照目标期刊当期作者指南核对。内置调色板：定性 `okabe_ito`（默认）、`tol_bright`、`tol_muted`；连续 `viridis`、`cividis`、`RdBu_r`、`PuOr`；荧光双通道 `magenta_green`、`cyan_yellow`。

## CLI 命令

| 命令 | 用途 |
|---|---|
| `rfig presets [--json]` | 查看期刊物理尺寸（mm）与色盲安全调色板 |
| `rfig inspect-data <文件> [--json]` | 查看 CSV/TSV/JSON 列类型、缺失值、样本量 `n` 与统计摘要 |
| `rfig scaffold <FigID>` | 生成 `FigureBoard` Python 脚本与配套契约 |
| `rfig check <产物>` | 检查 PDF/SVG/栅格图（`--strict`、`--cvd-proof`、`--screen-duplication`、`--format md\|json\|text`） |
| `rfig caption <契约>` | 按契约与源数据生成事实性图注草稿 |
| `rfig validate` / `render` / `package` | 契约校验、确定性渲染与投稿目录打包 |
| `rfig schematic <graph.yaml>` | 将证据绑定 `SemanticGraph` 渲染为分层可编辑 SVG |
| `rfig policy list\|explain\|check\|freshness\|sources` | 查询期刊规则、快照状态与官方来源 |
| `rfig agent detect\|list\|install\|status\|uninstall` | 管理多 Agent 技能安装 |
| `rfig mcp` | 启动本地 stdio MCP 服务 |
| `rfig doctor` / `self-test` / `setup` | 检查内置资源、字体并运行自检 |

退出码：`0` 成功，`2` 契约/输入错误，`3` 策略或图像完整性阻断，`4` 检查失败，`5` 运行环境异常，`6` 内部错误。

## MCP 配置

```json
{
  "mcpServers": {
    "research-figure": {
      "command": "rfig",
      "args": ["mcp"]
    }
  }
}
```

- 工具（8）：`rfig_inspect_dataset`、`rfig_resolve_journal_policy`、`rfig_scaffold_figure`、`rfig_render_contract`、`rfig_audit_artifact`、`rfig_check_primary_image`、`rfig_draft_caption`、`rfig_package_submission`。
- 资源（6）：`rfig://presets`、`rfig://rules/layout`、`rfig://rules/plots`、`rfig://rules/style`、`rfig://rules/imaging`、`rfig://rules/audit`。

## 开发检查

开发约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。

```bash
uv sync --all-groups
uv run ruff check .
uv run pytest -q
uv run python scripts/check.py
npm test --workspace @yhyb24p/research-figure
```
