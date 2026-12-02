# 贡献指南

## 本地开发

```bash
uv sync --all-groups
```

## 维护源同步

随包分发的 Skill 规则、期刊策略与来源表维护在 `src/research_figures/resources/`（`skills/`、`profiles/`、`references/`）。修改后同步根目录镜像：

```bash
uv run python scripts/sync_skills.py
```

## 提交前检查

```bash
uv run ruff check .
uv run pytest -q
uv run python scripts/check_versions.py
uv run python scripts/check_case_collisions.py
uv run python scripts/sync_skills.py --check
uv run python scripts/sync_licenses.py --check
npm test --workspace @yhyb24p/research-figure
```

## 约束

- 保留现有的契约校验、期刊策略规则与原始图像保护行为。
- 改动绘图样式或子图辅助函数时，除运行 `rfig check --strict` 与测试外，需实际查看渲染 PNG 与 `accessibility_proof.png`。
