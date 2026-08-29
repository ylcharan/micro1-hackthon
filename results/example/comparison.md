# MergeCite evaluation

Primary metric: **defect F1** on 12 gold pull requests (same cases, same model).

| Metric | Simple baseline (diff-only prompt) | Draft (tools, no verify) | Agent (explore + verify) | Change vs baseline |
|---|---: |---:|---:|---:|
| Micro F1 | 0.957 | 0.957 | 1.000 | +0.043 |
| Micro precision | 0.917 | 0.917 | 1.000 | +0.083 |
| Micro recall | 1.000 | 1.000 | 1.000 | +0.000 |
| Mean per-case F1 | 0.972 | 0.972 | 1.000 | +0.028 |
| Verdict accuracy | 1.000 | 1.000 | 1.000 | +0.000 |
| Mean citation rate | 1.000 | 1.000 | 1.000 | +0.000 |

## Per case

| Case | Baseline F1 | Draft F1 | Agent F1 | Baseline misses | Agent misses |
|---|---:|---:|---:|---|---|
| `01-style-rename` | 1.000 | 1.000 | 1.000 | — | — |
| `02-tax-before-discount` | 0.667 | 1.000 | 1.000 | — | — |
| `03-refund-exceeds-capture` | 1.000 | 1.000 | 1.000 | — | — |
| `04-currency-mismatch` | 1.000 | 1.000 | 1.000 | — | — |
| `05-coupon-double-apply` | 1.000 | 1.000 | 1.000 | — | — |
| `06-swallow-payment-error` | 1.000 | 1.000 | 1.000 | — | — |
| `07-vacuous-test` | 1.000 | 1.000 | 1.000 | — | — |
| `08-qty-zero` | 1.000 | 1.000 | 1.000 | — | — |
| `09-path-escape` | 1.000 | 0.667 | 1.000 | — | — |
| `10-signature-drift` | 1.000 | 1.000 | 1.000 | — | — |
| `11-idempotency-broken` | 1.000 | 1.000 | 1.000 | — | — |
| `12-sum-then-round` | 1.000 | 1.000 | 1.000 | — | — |
