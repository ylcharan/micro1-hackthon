# MergeCite

**PR review Maya can paste into GitHub because every retained finding carries verified evidence from the diff or working tree and the repository invariants.**

## Who has this problem?

Maya is a staff engineer. She reviews 12–20 pull requests a day, most of them in services she did not write. The checkout, billing, and payments libraries are the ones that scare her: a diff that looks like a cleanup can still ship a tax-order bug, an over-refund, or a broken public caller.

## What bottleneck makes it worth solving?

Today she has two bad options.

1. **GitHub diff + a one-shot LLM paste.** Fast. Invents nits. Misses hidden invariants. She cannot tell which comments are real without checking out the branch.
2. **Check out the branch, run tests, grep callers, re-read the invariants doc.** Correct. Twenty minutes she does not have.

The bottleneck is not “AI cannot review code.” It is that **unverified claims are expensive**. A review she cannot trust is worse than no review.

## What this repository is

MergeCite is an agentic PR reviewer with a deliberately unfair-looking constraint: **a finding that cannot quote both the change and its governing invariant is dropped.**

Every valid entry in this hackathon needs a baseline and an advanced solution. They share the same 12 gold pull requests, the same host library (`fixtures/repo`, `checkoutcore`), and the same model.

| Mode | What it sees | What it can do |
|---|---|---|
| **Baseline** | Unified diff only | One prompt. No tools. No verifier. |
| **Draft** (ablation) | Diff + invariants + pytest + callers | Tools, but claims are not checked. |
| **Agent** | Same pack as draft | Quote-matching verifier, then a synthesizer that cannot add claims. |

The resource gap is documented on purpose. A human on GitHub’s files-changed tab is the baseline. A human with a checkout is the agent. That is the real job.

## Primary metric

**Defect F1** on 12 gold PRs.

- 11 planted merge-blocking defects (money, tax order, path escape, vacuous tests, leftover callers, …)
- 1 clean rename that must be approved with **zero** findings
- One hard case (`10-signature-drift`): unit tests go green, `examples/cli_quote.py` does not

A finding is a true positive only if the review text matches the gold `match_any` phrases. Extra nits are false positives. The clean PR makes hallucinated bugs expensive.

## Quick start

```bash
uv sync --extra dev
cp .env.example .env   # set MERGECITE_API_KEY and MERGECITE_MODEL
uv run pytest -q
uv run mergecite gold-check
uv run mergecite eval --mode baseline --out results/latest
uv run mergecite eval --mode agent --out results/latest
uv run mergecite report --out results/latest
```

Demo one realistic PR:

```bash
uv run mergecite review --case 02-tax-before-discount --mode agent
uv run mergecite review --case 02-tax-before-discount --mode baseline
```

See `REPRODUCTION.md` for versions, expected output, runtime, and cost. Submit using `SUBMISSION.md`. Freeze traces and scores with `make package`.

## Layout

```
agents/                 prompts that shape each agent (do not duplicate in Python)
src/mergecite/          CLI, tools, verifier, scoring
fixtures/repo/          host library + INVARIANTS.md
eval/cases/             12 gold PRs as mutations
trajectories/           jsonl + json traces from every run
results/                baseline.json, agent.json, comparison.md
CHANGELOG.md            improvement log, including removed experiments
```

## Coding agents used to build this

This project was built in Cursor with a coding agent. Tool use, retries, and human checkpoints for that construction work live in the submitted Cursor trajectories. Runtime trajectories for the *product* agents are written under `trajectories/` by `mergecite review` and `mergecite eval`.
# micro1-hackthon
