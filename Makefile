.PHONY: install test eval eval-baseline eval-draft eval-agent report package demo

install:
	uv sync --extra dev

test:
	uv run pytest -q

eval: eval-baseline eval-draft eval-agent report

eval-baseline:
	uv run mergecite eval --mode baseline --out results/latest

eval-draft:
	uv run mergecite eval --mode draft --out results/latest

eval-agent:
	uv run mergecite eval --mode agent --out results/latest

report:
	uv run mergecite report --out results/latest

package:
	uv run python scripts/package_evidence.py

demo:
	bash scripts/demo.sh
