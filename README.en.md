# Research Figure (`rfig`)

[简体中文](README.md) | **English**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Release: v3.0.0](https://img.shields.io/badge/Release-v3.0.0-0072B2.svg)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

Research Figure provides a scientific figure specification, a physical-mm Python multi-panel composer (`FigureBoard`), a standalone figure auditor (`rfig check`), a journal policy engine, and a local stdio MCP server (`rfig mcp`). It covers quantitative data figures, multi-panel manuscript layouts, lossless microscopy/blot assembly, molecular structure render layouts, and evidence-bound schematics; general software architecture, UML, and product diagrams belong in engineering diagram tools.

![5-panel Nature double-column showcase (183 x 112 mm)](examples/nature_multipanel/outputs/FigShowcase.png)

*Generated at exact Nature double-column dimensions (`183 × 112 mm`) by [examples/nature_multipanel/build_figure.py](examples/nature_multipanel/build_figure.py) and checked with `rfig check --journal nature --strict`. See also the 4-way CVD/grayscale proof sheet ([accessibility_proof.png](examples/nature_multipanel/outputs/accessibility_proof.png)).*

## Repository Structure

| Path | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Root Agent Skill entry point (direct symlink compatible) |
| [AGENTS.md](AGENTS.md) | Workflow, dual-track strategy, rule routing, and constraints |
| [skills/research-figure/](skills/research-figure/) | Synced Skill bundle (`SKILL.md` + 5 on-demand `rules/*.md`) |
| [src/research_figures/](src/research_figures/) | Python package: `style`, `stats`, `board`, `contracts`, `rules`, `render`, `audit`, `agent`, `mcp_server`, `cli` |
| [src/research_figures/resources/](src/research_figures/resources/) | Wheel-bundled profiles, source registry, JSON schema, Skill rules, templates, and self-test fixtures |
| [profiles/](profiles/) & [references/sources.yaml](references/sources.yaml) | Synced journal profiles (Nature, Science, Cell, PNAS, IEEE, generic) and source registry |
| [examples/nature_multipanel/](examples/nature_multipanel/) | 183×112 mm Nature double-column 5-panel showcase and audit report |
| [examples/basic_contract/](examples/basic_contract/) | Declarative `FigureContract`, `SemanticGraph`, and submission bundle example |
| [packages/npm/](packages/npm/) | npm CLI wrapper (`@yhyb24p/research-figure`) and Linux x64 PyApp native launcher |
| [tests/](tests/) | Unit and integration tests |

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
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit-report.md
rfig check raw/western_blot.png --screen-duplication --cvd-proof
```

Checks include off-page text clipping (PyMuPDF `INFINITE_RECT`), cross-line text overlap, Type 3 bitmap fonts and rasterized PDFs, minimum font size, physical mm size, effective DPI, Machado (2009) deuteranopia/protanopia + grayscale proof sheets, duplicate raster tile screening, and bidirectional claim-vs-data verification.

### 3. Declarative Contract & Submission Bundle

```bash
rfig validate examples/basic_contract/figure.contract.yaml
rfig render examples/basic_contract/figure.contract.yaml
rfig check examples/basic_contract/outputs/Fig1/Fig1.pdf --contract examples/basic_contract/figure.contract.yaml --cvd-proof --strict
rfig caption examples/basic_contract/figure.contract.yaml
rfig package examples/basic_contract/figure.contract.yaml --submission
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
| `rfig doctor` / `self-test` / `setup` | Check packaged resources, fonts, and run end-to-end self-test |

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
- Resources (6): `rfig://presets` and 5 `rfig://rules/*` documents.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) and [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md).

```bash
uv sync --all-groups
uv run ruff check .
uv run pytest -q
uv run python scripts/check_versions.py
uv run python scripts/check_case_collisions.py
uv run python scripts/sync_skills.py --check
uv run python scripts/sync_licenses.py --check
npm test --workspace @yhyb24p/research-figure
```
