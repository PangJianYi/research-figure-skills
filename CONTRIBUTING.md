# 贡献指南

## 本地开发

```bash
uv sync --all-groups
```

## 规范同步

Agent Skill 与 5 份规则直接维护在根目录 [SKILL.md](SKILL.md) 与 [rules/](rules/)。改动后同步到随 wheel 打包的 `src/research_figures/resources/skill/`：

```bash
uv run python scripts/check.py --sync
```

## 提交前检查

```bash
uv run ruff check .
uv run pytest -q
uv run python scripts/check.py
npm test --workspace @yhyb24p/research-figure
```

## 约束

- 保留现有的契约校验、期刊策略规则与原始图像保护行为。
- 改动绘图样式或子图函数时，除运行 `rfig check --strict` 与测试外，需实际查看渲染 PNG 与 `accessibility_proof.png`。
