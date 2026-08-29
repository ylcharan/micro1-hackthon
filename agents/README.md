# Agent instructions

These files are the prompts that shape each agent. The pipeline loads them
from disk; do not duplicate them in Python.

| File | Role |
|---|---|
| `baseline.md` | One-shot reviewer. Diff only. No tools. |
| `reviewer.md` | Draft findings from the explore pack (diff, invariants, pytest, excerpts, callers). |
| `synthesizer.md` | Rewrite **verified** findings into a paste-ready GitHub review. Cannot add claims. |

Exploration and citation checks are deterministic code (`mergecite.tools`,
`mergecite.verify`), not LLM agents. That is intentional: the expensive
model proposes, the working tree disposes.
