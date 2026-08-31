# Submission package

Four items. Map them onto this repo.

## 1. Complete solution code and improvement changelog

- Code: `src/mergecite/`, `agents/`, `fixtures/repo/`, `eval/cases/`
- User and bottleneck: `README.md`
- Changelog: `CHANGELOG.md` (numbers from `results/example/comparison.md`)

## 2. Reproduction guide

`REPRODUCTION.md`. Published score snapshot: `results/example/`. Live rerun writes `results/latest/`.

```bash
uv sync --extra dev
uv run pytest -q
uv run mergecite gold-check
# with API key, same model for every mode:
uv run mergecite eval --mode baseline --out results/latest
uv run mergecite eval --mode draft --out results/latest
uv run mergecite eval --mode agent --out results/latest
uv run mergecite report --out results/latest
```

## 3. Solution video, up to 5 minutes

Recorded submission: `video/mergecite-demo.mov` (3:04).

Recording materials: `video/SHOTLIST.md` and `video/NARRATION.md`. Camera commands:
`bash scripts/demo_offline.sh` for the reproducible evidence replay or
`bash scripts/demo.sh` for live API calls.

## 4. Agent trajectories

- Product: `trajectories/example/` (baseline, draft, agent for the published eval)
- Construction: `trajectories/construction/` (this Cursor chat, redacted jsonl + walkthrough)

Do not commit `.env`.
