.PHONY: gate test lint typecheck

gate: test lint typecheck

test:
	python -m pytest tests/ -q

lint:
	ruff check $(wildcard engine backend channels tools)

typecheck:
	mypy --strict engine/
