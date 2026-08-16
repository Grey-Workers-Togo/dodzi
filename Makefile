.PHONY: gate test lint typecheck privacy

gate: test lint typecheck privacy

test:
	python -m pytest tests/ -q

lint:
	ruff check $(wildcard engine backend channels tools)

typecheck:
	mypy --strict engine/

privacy:
	python tools/lint_privacy.py
