#!/usr/bin/env bash
# Commands to run on camera for the 5-minute solution video.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1. Clean rename (agent should approve) =="
uv run mergecite review --case 01-style-rename --mode agent

echo "== 2. Baseline on tax-order PR (often an extra nit) =="
uv run mergecite review --case 02-tax-before-discount --mode baseline

echo "== 3. Agent on the same tax-order PR =="
uv run mergecite review --case 02-tax-before-discount --mode agent

echo "== 4. Hard case: tests green, example caller broken =="
uv run mergecite review --case 10-signature-drift --mode agent

echo "== 5. Scoreboard =="
sed -n '1,30p' results/example/comparison.md
