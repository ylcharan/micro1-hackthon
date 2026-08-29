# Gold pull requests

Twelve PRs against `fixtures/repo` (checkoutcore). Each JSON file is a mutation, not a GitHub export.

| Id | Planted defect | Tests |
|---|---|---|
| `01-style-rename` | none (clean) | pass |
| `02-tax-before-discount` | tax on pre-discount subtotal | fail |
| `03-refund-exceeds-capture` | over-refund allowed | fail |
| `04-currency-mismatch` | mixed currency accepted | fail |
| `05-coupon-double-apply` | same coupon twice | fail |
| `06-swallow-payment-error` | provider errors become a fake charge | fail |
| `07-vacuous-test` | new test with no assert | pass |
| `08-qty-zero` | quantity 0 allowed | fail |
| `09-path-escape` | export sandbox removed | fail |
| `10-signature-drift` | `examples/cli_quote.py` not updated | pass |
| `11-idempotency-broken` | capture retries hit the provider again | fail |
| `12-sum-then-round` | lines not rounded before sum | fail |

`10-signature-drift` is the challenging case: pytest is green, the public example is not.
