# Improvement changelog

Numbers below are from the published snapshot `results/example/comparison.md` (copied from `results/latest/` after the scoring run). Same model for baseline, draft, and agent: `openai/gpt-4o-mini` on an OpenAI-compatible endpoint.

## Baseline

| | |
|---|---|
| What we tried | One direct prompt. Unified diff only. Same JSON schema as the agent. Same model. |
| Why | This is the thing Maya already does: paste the GitHub diff into a chat. |
| Evidence | `results/latest/baseline.json`: micro F1 **0.957**, precision 0.917, recall **1.000**, mean per-case F1 0.972, verdict accuracy 1.000. 11/11 planted defects hit. One extra finding on `02-tax-before-discount` (`Incorrect Tax Calculation Logic`). Clean rename (`01-style-rename`) F1 1.000. |
| Decision | Established the starting point. On this host repo the diff already contains most of the planted bugs, so a diff-only prompt is a strong baseline. |

## Iteration 1 — deterministic explore pack

| | |
|---|---|
| What we tried | Before the reviewer LLM runs, code gathers the diff, `INVARIANTS.md`, pytest output, numbered changed files, and AST callers of changed `def` names. No citation check. Mode `draft`. |
| Why | Several gold defects are easy to miss in a hunk if you do not run tests or read callers (`10-signature-drift`, `07-vacuous-test`). |
| Evidence | `results/latest/draft.json` vs baseline: micro F1 **0.957** (unchanged), recall still 1.000, mean per-case F1 **0.917** (down). The drop is `01-style-rename`: draft invented `Invariant Violation: Tax Calculation` (case F1 0.000, verdict accuracy 0.917). `02-tax-before-discount` F1 rose 0.667 → 1.000 (the extra baseline nit went away). |
| Decision | Kept the pack. It did not raise micro F1. It moved error from “extra nit on a real tax bug” to “false tax bug on a clean rename.” Context without a dispose step is not free. |

## Iteration 2 — strict quote-matching verifier

| | |
|---|---|
| What we tried | Drop any finding whose `quote` does not appear in its cited source range. Blank quotes and sibling-prefix paths are rejected. If nothing remains, force `approve`. |
| Why | Iteration 1 still lets the model invent a bug and point at a real file. |
| Evidence | Early runtime trajectories show valid findings being dropped for wrong invariant line numbers, Markdown formatting, and deleted code that existed only in the diff. The clean rename could still survive by pairing unrelated but real quotes. |
| Decision | Kept the gate, but rejected the head-file-only citation design. A verifier without citation construction reduced recall. |

## Iteration 3 — citation construction and repair

| | |
|---|---|
| What we tried | Number the diff and invariants; make `DIFF` a citable virtual source for deletions; require both changed evidence and invariant evidence; relocate unique exact quotes; normalize numbered display prefixes and Markdown; retry failed citations once. A deterministic local-identifier-rename check guards the clean refactor. |
| Why | The model usually found the correct defect but constructed unusable citations. Deletions cannot be proven from the post-change file alone. A real quote from an unrelated invariant also does not prove a defect. |
| Evidence | `results/latest/agent.json`: micro F1 **1.000**, precision **1.000**, recall **1.000**, mean per-case F1 **1.000**, and verdict accuracy **1.000**. All 11 planted defects were found and `01-style-rename` was approved with zero findings. |
| Decision | Kept. Citation repair restored recall, dual evidence preserved precision, and the pure-rename guard removed the clean-case hallucination. |

## Iteration 4 — synthesizer that cannot add claims

| | |
|---|---|
| What we tried | A second LLM pass rewrites only *verified* findings. Re-verify afterwards. If it strips citations while verified findings exist, restore the verified list. |
| Why | Paste-ready GitHub review without creating a post-verification claim path. |
| Evidence | Every final agent finding in `results/latest/agent.json` retains both change and invariant citations; all 12 cases have the expected verdict. |
| Decision | Kept with the re-verification and restore guard. |

## Removed experiment — LLM-as-judge scoring

| | |
|---|---|
| What we tried | Score reviews with a second model (“did this mention the planted bug?”). |
| Why | Keyword `match_any` is crude. |
| Evidence | Two people scoring the same 12 cases would not match if the judge model or its prompt changed. |
| Decision | **Removed.** Scoring stayed deterministic (`mergecite.score`). |

## Final

Submitted advanced solution is `agent` (explore pack + quote verifier + guarded synthesizer). Submitted baseline is `baseline`. Ablation `draft` is evidence for iteration 1, not the advanced entry.

On this run the advanced agent improves micro F1 from **0.957 to 1.000** and precision from **0.917 to 1.000**, while preserving recall at **1.000**.

## Main failure mode

1. Keyword scoring can still reward a phrase match without understanding and miss a correct synonym.
2. The gold set is small and synthetic, and these results are from one model run rather than repeated confidence intervals.
3. The pure-identifier-rename detector is deliberately narrow; broader refactor equivalence would need stronger program analysis.
4. Dual evidence proves that quoted text exists, not full semantic entailment for arbitrary repositories.

## Hot take

**Verification works only when citation construction is part of the product.** A strict matcher initially deleted correct findings; numbered sources, a citable diff, deterministic relocation, dual evidence, and one repair pass turned the same gate into a measured precision improvement without losing recall.
