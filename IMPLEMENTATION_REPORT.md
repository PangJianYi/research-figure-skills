# Research Figure v3.0.0 验证记录

## 验证项

- `uv run ruff check .` — PASS
- `uv run pytest -q` — 23/23 PASS
- `uv run python scripts/check_versions.py` — PASS（Python `3.0.0` / npm `3.0.0` / tag `v3.0.0`）
- `uv run python scripts/check_case_collisions.py` — PASS
- `uv run python scripts/sync_skills.py --check` — PASS
- `uv run python scripts/sync_licenses.py --check` — PASS
- `uv build --no-sources` + Linux x64 PyApp 原生启动器构建 + `npm test --workspace @yhyb24p/research-figure` — PASS
- 样例视觉复查：`examples/nature_multipanel/outputs/FigShowcase.png`、`examples/basic_contract/outputs/Fig1/Fig1.png` 及配套 `accessibility_proof.png` 均通过 `rfig check --strict`。

## 维护边界与已知限制

- 规范与资源以 `src/research_figures/resources/` 为唯一维护源，经 `scripts/sync_skills.py` 同步到 `skills/`、`profiles/` 与 `references/`。
- Nature 主图策略依据 `2026-09-11` 快照核验；Science、Cell、PNAS 与 IEEE 目前处于 `PROVISIONAL` 状态。
- 预编译原生启动器当前仅覆盖 Linux x64；macOS 与 Windows 通过 Python wheel 安装。
