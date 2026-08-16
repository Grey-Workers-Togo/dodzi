.PHONY: gate test lint typecheck privacy eval mutation-check

# From Milestone 2 onward (doc 15): eval and mutation-check must not regress.
gate: test lint typecheck privacy eval mutation-check

test:
	python -m pytest tests/ -q

lint:
	ruff check $(wildcard engine backend channels tools)

typecheck:
	mypy --strict engine/

privacy:
	python tools/lint_privacy.py

eval:
	python -m tools.eval.run --report --split held_out --baseline tools/eval/baseline.json

mutation-check:
	python -m tools.eval.mutate --check
