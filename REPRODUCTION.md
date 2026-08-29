# Reproduction guide

Written for a clean machine. You should be able to reach the same gold-check result without an API key, and the same baseline-vs-agent table with one.

## Versions

- Python 3.11+
- `uv` (https://docs.astral.sh/uv/)
- An OpenAI-compatible Chat Completions endpoint

This repository was developed on Python 3.11.4, macOS, `uv 0.10.8`.

## Setup

```bash
git clone <this-repo>
cd <this-repo>
uv sync --extra dev
cp .env.example .env
```

Edit `.env`:

```
MERGECITE_API_KEY=...
MERGECITE_BASE_URL=https://api.openai.com/v1
MERGECITE_MODEL=gpt-4o-mini
```

Any OpenAI-compatible base URL works. Use the **same model** for baseline, draft, and agent or the comparison is not fair.

## Commands

Harness tests (no API key):

```bash
uv run pytest -q
uv run mergecite gold-check
```

Expected: all pytest tests pass. `gold-check` prints 12 rows, `ok=yes`, and `base fixture tests` pass. Cases labelled `tests_should_fail=true` fail pytest; `01-style-rename`, `07-vacuous-test`, and `10-signature-drift` stay green.

Evaluation (API key required):

```bash
uv run mergecite eval --mode baseline --out results/latest
uv run mergecite eval --mode draft --out results/latest
uv run mergecite eval --mode agent --out results/latest
uv run mergecite report --out results/latest
```

Expected output:

- `results/latest/baseline.json`, `draft.json`, `agent.json`
- `results/latest/comparison.md` — freeze a copy with `make package` into `results/example/`
- `trajectories/<case>-<mode>-<id>.json` — freeze representatives into `trajectories/example/`

Published snapshot from the scoring run in this repo:

- Agent micro F1 **1.000**, baseline **0.957**, draft **0.957** (`results/example/comparison.md`)
- Model: `openai/gpt-4o-mini` (OpenAI-compatible endpoint; set `MERGECITE_BASE_URL` if not api.openai.com)

A realistic single run for the video (`bash scripts/demo.sh`):

```bash
uv run mergecite review --case 02-tax-before-discount --mode baseline
uv run mergecite review --case 02-tax-before-discount --mode agent
uv run mergecite review --case 01-style-rename --mode agent
uv run mergecite review --case 10-signature-drift --mode agent
```

Expected: agent requests changes on `02` and `10`, approves `01`. Baseline catches the tax-order bug on `02` and may add an extra nit. Shot list: `video/SHOTLIST.md`.

## Data

No private data. The host repo is `fixtures/repo`. Gold PRs are `eval/cases/*.json` (search/replace mutations + optional added files). Nothing leaves the sandbox except the HTTP call to your LLM provider.

## Runtime and cost (approximate)

On `gpt-4o-mini` (or similar small model):

| Command | Calls per case | 12 cases | Wall clock | Cost ballpark |
|---|---:|---:|---|---|
| `eval --mode baseline` | 1 | 12 | 3–8 min | a few cents |
| `eval --mode draft` | 1 + pytest | 12 | 5–12 min | a few cents |
| `eval --mode agent` | 2–3 + pytest | 12 | 8–20 min | under $1 |

Agent is reviewer + synthesizer, plus one citation-repair call only when verify drops findings. No writes to the host repo; worktrees live in `eval/.worktrees/` and are disposable.

## What not to change if you want the published score

- Do not mix models across modes.
- Do not edit `eval/cases` mid-run.
- Do not treat `draft` as the submitted advanced solution. The submitted advanced solution is `agent`.
