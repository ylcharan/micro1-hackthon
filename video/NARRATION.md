# MergeCite video narration

Use `bash scripts/demo_offline.sh` while recording. Press Enter between sections.
The script uses committed evaluation trajectories and makes no external API call.

## Opening — about 25 seconds

“MergeCite is a pull-request reviewer designed for engineers reviewing unfamiliar,
high-risk code. A normal diff-only model can find bugs, but it can also invent
plausible-sounding comments. MergeCite keeps a finding only when it can quote both
the changed code and the repository invariant that the change violates.”

## Local verification — about 25 seconds

“First, I am running the project’s local test suite and validating all twelve gold
pull-request fixtures. These checks run locally. The remainder of this video
replays the committed trajectories from the published evaluation run, so the
demonstration is fast and reproducible.”

## Clean rename — about 25 seconds

“The first case is a clean local identifier rename. MergeCite recognizes that this
is not a defect and approves it with zero findings. This clean case makes false
positive comments count against the evaluation.”

## Tax-order comparison — about 55 seconds

“Next is a money-correctness defect: tax is calculated before the discount. The
diff-only baseline detects the issue, but its finding is not grounded in the
repository invariant and the evaluation counts an unsupported claim. The agent
explores the checkout, runs tests, reads the invariants, and verifies every
citation. Its retained finding quotes the changed diff and the tax-after-discount
invariant, so the final review contains only the supported blocker.”

## Hard caller case — about 35 seconds

“This case demonstrates why tests alone are insufficient. The unit tests pass, but
a public example caller still uses the old function signature. MergeCite searches
callers as part of its exploration pack, detects the broken usage, and attaches
the evidence required for a merge-blocking review.”

## Results and close — about 35 seconds

“All modes use the same model and the same twelve cases. The simple baseline
reaches 0.957 micro F1. The full explore-and-verify agent reaches 1.000 micro F1,
1.000 precision, and 1.000 recall. The repository includes the source code,
reproduction guide, gold cases, scores, and JSON and JSONL agent trajectories.
That is MergeCite: PR review that cannot make a claim it cannot quote.”
