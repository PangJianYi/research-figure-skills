# Research Figure (`rfig`)

[简体中文](README.md) | **English**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Release: v3.0.0](https://img.shields.io/badge/Release-v3.0.0-0072B2.svg)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

Research Figure provides a scientific figure specification, a physical-mm Python multi-panel composer (`FigureBoard`), a standalone figure auditor (`rfig check`), a journal policy engine, and a local stdio MCP server (`rfig mcp`). It covers quantitative data plots, multi-panel manuscript figures, lossless microscopy/blot assembly, molecular structure render layouts, and evidence-bound schematics; general software architecture, UML, and product diagrams belong in engineering diagram tools.

![5-panel Nature double-column showcase (183 x 112 mm)](examples/showcase.png)

*Generated at exact Nature double-column dimensions (`183 × 112 mm`) by [examples/showcase.py](examples/showcase.py) and checked with `rfig check --journal nature --strict`. See also the 4-way CVD/grayscale proof sheet ([examples/showcase_cvd.png](examples/showcase_cvd.png)).*

## Repository Structure

| Path | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Root Agent Skill entry point (direct symlink compatible) |
| [AGENTS.md](AGENTS.md) | Workflow, dual-track strategy, rule routing, and constraints |
| [rules/](rules/) | 5 on-demand rule documents: `layout.md`, `plots.md`, `style.md`, `imaging.md`, `audit.md` |
| [src/research_figures/](src/research_figures/) | Python package: `style`, `plots`, `board`, `policy`, `render`, `audit`, `agent`, `mcp`, `cli`, and wheel-bundled `resources/` (`profiles.yaml`, `sources.yaml`, `contract.schema.json`) |
| [examples/](examples/) | 5-panel Nature showcase (`showcase.py`) and declarative contract fixture (`contract/`) |
| [packages/npm/](packages/npm/) | npm CLI wrapper (`@yhyb24p/research-figure`) and Linux x64 PyApp platform package |
| [scripts/](scripts/) | Consistency/sync checker (`check.py`) and release builder (`release.py`) |
| [tests/](tests/) | Domain tests: `test_render.py`, `test_audit.py`, `test_cli.py` |

## Installation

Python (Linux / macOS / Windows, Python 3.11+):

```bash
uv tool install research-figure-skills
rfig doctor
rfig self-test
```

From a local clone:

```bash
uv sync --all-groups
uv run rfig doctor
```

Linux x64 native launcher via npm:

```bash
npm install -g @yhyb24p/research-figure
rfig setup
```

Mount as an Agent Skill:

```bash
# Option A: Direct symlink from a local clone
ln -s /path/to/research-figure-skills ~/.agents/skills/research-figure
ln -s /path/to/research-figure-skills ~/.codex/skills/research-figure
ln -s /path/to/research-figure-skills ~/.claude/skills/research-figure

# Option B: Copy install from wheel (codex, claude, antigravity, opencode, generic)
rfig agent install --agent claude --project .
```

## Quick Start

### 1. Python Multi-Panel Composer (`FigureBoard`)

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

- Switch `medium="slides"` or `"poster"` to rescale canvas dimensions, typography, and line weights proportionally.
- `annotate_significance` requires an explicit test name and numeric `p_value`.
- `place_image` keeps source images read-only (`SHA-256` recorded), requires explicit `um_per_px` calibration for scale bars, and blocks `healing`, `clone`, `content_aware`, `object_removal`, `generative_fill`, `ai_denoising`, and `ai_super_resolution`.

### 2. Standalone Audit for Any Matplotlib / Seaborn / PDF Figure

```python
from research_figures import check_figure

report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

```bash
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit.md
rfig check raw/western_blot.png --screen-duplication --cvd-proof
```

Checks include off-page text clipping (PyMuPDF `INFINITE_RECT`), cross-line text overlap, Type 3 bitmap fonts and rasterized PDFs, minimum font size, physical mm size, effective DPI, Machado (2009) deuteranopia/protanopia + grayscale proof sheets, duplicate raster tile screening, and bidirectional claim-vs-data verification.

### 3. Declarative Contract & Submission Bundle

```bash
rfig validate examples/contract/figure.yaml
rfig render examples/contract/figure.yaml
rfig check examples/contract/outputs/Fig1/Fig1.pdf --contract examples/contract/figure.yaml --cvd-proof --strict
rfig caption examples/contract/figure.yaml
rfig package examples/contract/figure.yaml --submission
```

Supports CSV, TSV, and JSON tables plus explicit transformations (`dropna`, `filter`, `log10`, `log2`); undeclared missing values, smoothing, or interpolation fail validation.

## Journal Presets & Palettes

| Journal | Single (mm) | 1.5-Col (mm) | Double (mm) | Max Height (mm) | Panel Case | Font Floor / Rec | Snapshot Status |
|---|---:|---:|---:|---:|---|---|---|
| Nature | 89 | 120 | 183 | 170 | lowercase (`a, b`) | 5 pt / 7 pt | `VERIFIED` (2026-09-11) |
| Science | 55 | 120 | 175 | 225 | uppercase (`A, B`) | 6 pt / 7 pt | `PROVISIONAL` |
| Cell | 85 | 114 | 174 | 230 | uppercase (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| PNAS | 87 | 114 | 178 | 225 | uppercase (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| IEEE | 88.9 | — | 181.6 | 230 | lowercase (`a, b`) | 6 pt / 8 pt | `PROVISIONAL` |
| Generic | 89 | 120 | 180 | 220 | lowercase (`a, b`) | 6 pt / 7.5 pt | `UNVERIFIED` |

Nature main-figure dimensions are verified against the 2026-09-11 snapshot; Science, Cell, PNAS, and IEEE profiles are provisional—verify current publisher instructions before submission. Built-in palettes: qualitative `okabe_ito` (default), `tol_bright`, `tol_muted`; continuous `viridis`, `cividis`, `RdBu_r`, `PuOr`; fluorescence `magenta_green`, `cyan_yellow`.

## CLI Reference

| Command | Purpose |
|---|---|
| `rfig presets [--json]` | Print journal physical dimensions (mm) and colorblind-safe palettes |
| `rfig inspect-data <file> [--json]` | Inspect CSV/TSV/JSON columns, missing counts, sample sizes `n`, and summary stats |
| `rfig scaffold <FigID>` | Generate a `FigureBoard` Python script and paired `figure.contract.yaml` |
| `rfig check <artifact>` | Audit PDF/SVG/raster figures (`--strict`, `--cvd-proof`, `--screen-duplication`, `--format md\|json\|text`) |
| `rfig caption <contract>` | Draft a factual figure caption skeleton from a contract and source tables |
| `rfig validate` / `render` / `package` | Contract validation, deterministic rendering, and submission bundle assembly |
| `rfig schematic <graph.yaml>` | Render an evidence-bound `SemanticGraph` to layered editable SVG |
| `rfig policy list\|explain\|check\|freshness\|sources` | Query journal rules, snapshot freshness, and source registry |
| `rfig agent detect\|list\|install\|status\|uninstall` | Manage multi-agent Skill installation |
| `rfig mcp` | Start the local stdio MCP server |
| `rfig doctor` / `self-test` / `setup` | Check packaged resources, fonts, and run self-test |

Exit codes: `0` success, `2` contract/input error, `3` policy or integrity block, `4` audit failure, `5` runtime error, `6` internal error.

## MCP Configuration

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

- Tools (8): `rfig_inspect_dataset`, `rfig_resolve_journal_policy`, `rfig_scaffold_figure`, `rfig_render_contract`, `rfig_audit_artifact`, `rfig_check_primary_image`, `rfig_draft_caption`, `rfig_package_submission`.
- Resources (6): `rfig://presets`, `rfig://rules/layout`, `rfig://rules/plots`, `rfig://rules/style`, `rfig://rules/imaging`, `rfig://rules/audit`.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
uv sync --all-groups
uv run ruff check .
uv run pytest -q
uv run python scripts/check.py
npm test --workspace @yhyb24p/research-figure
```
