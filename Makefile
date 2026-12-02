test:
	uv run ruff check .
	uv run pytest -q
	uv run python scripts/check.py
	npm test --workspace @yhyb24p/research-figure

sync:
	uv run python scripts/check.py --sync

build:
	uv build --no-sources
