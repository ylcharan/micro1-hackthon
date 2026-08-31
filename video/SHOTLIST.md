# Video shot list (≤ 5:00)

Record terminal + this repo. Do not show `.env`. Use `scripts/demo_offline.sh` for a
fast replay of the committed evaluation evidence, or `scripts/demo.sh` for live API calls.
Read `video/NARRATION.md` for the recording-safe offline flow.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:35 | README user/bottleneck, then `eval/cases/README.md` | Maya reviews checkout PRs she does not own. A one-shot diff paste is fast and untrusted. |
| 0:35–1:10 | `uv run mergecite review --case 02-tax-before-discount --mode baseline` | Baseline: one prompt, diff only. Same model as the agent. It catches tax-before-discount and often adds a second nit. |
| 1:10–2:20 | `uv run mergecite review --case 02-tax-before-discount --mode agent` | Same PR, agent. Explore pack runs pytest and numbers INVARIANTS.md. Every kept finding must quote the change and the invariant. |
| 2:20–3:00 | `uv run mergecite review --case 01-style-rename --mode agent` | Clean local rename. Deterministic rename check. Approve, zero findings. |
| 3:00–3:40 | `uv run mergecite review --case 10-signature-drift --mode agent` | Hard case: pytest green, `examples/cli_quote.py` not updated. |
| 3:40–4:20 | `results/example/comparison.md` | Same 12 cases. Baseline micro F1 0.957. Agent 1.000. Draft is the no-verifier ablation. |
| 4:20–4:50 | `CHANGELOG.md` iteration 3 vs removed LLM-as-judge | Biggest keep: citation repair + dual evidence. Removed: scoring with a second model. |
| 4:50–5:00 | `trajectories/example/INDEX.md` and `trajectories/construction/WALKTHROUGH.md` | Product traces and the Cursor construction trace are both in the repo. |

If a live review is slow, cut to a completed trajectory JSON and scroll `draft_review` → `verify` → `final_review`.
