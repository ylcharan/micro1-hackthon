# Agent trajectories

Two layers. Do not mix them.

## 1. Product agents (required for the solution)

Every `mergecite review` and `mergecite eval` write:

- `trajectories/<case>-<mode>-<run>.jsonl` — one event per line
- `trajectories/<case>-<mode>-<run>.json` — the same events plus metadata

Event kinds: `start`, `agent_instructions`, `tool_pack`, `llm_request`, `llm_response`, `draft_review`, `verify`, `final_review`.

The explorer and verifier are code, not LLMs. Their work still appears in the trace (`tool_pack`, `verify`) so a judge can see pytest output, dropped quotes, and retries (HTTP 400 fallback in `llm.py`).

Representative traces from the published eval live in `trajectories/example/` (`make package`). Include at least:

- `01-style-rename` agent (clean rename / approve)
- `02-tax-before-discount` baseline and agent
- `10-signature-drift` agent (pytest green, example caller broken)

The index is `trajectories/example/INDEX.md`.

## 2. Construction agents (required by the hackathon)

This repo was built with Cursor. The construction trace is `trajectories/construction/` (`WALKTHROUGH.md` plus the redacted jsonl). Re-export with `uv run python scripts/export_construction_trace.py`.
