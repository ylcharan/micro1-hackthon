# checkoutcore invariants

These rules are load-bearing. A change that violates one of them is a
merge-blocking defect, even if the diff looks like a cleanup.

1. **Tax after discount.** Tax is computed on the post-discount subtotal.
   Never tax the pre-discount amount and then subtract the coupon.

2. **Refund cap.** A refund must not exceed the captured amount remaining
   on that charge id. Partial refunds accumulate.

3. **Single currency.** Every `Money` value in a checkout session uses the
   session currency. Mixing currencies is an error, not a silent conversion.

4. **Coupon once.** A coupon code applies at most once per session.

5. **Quantity.** Line quantity must be an integer `>= 1`.

6. **Idempotent capture.** `capture(idempotency_key)` retries with the same
   key must return the original charge and must not create a second capture.

7. **Payment errors surface.** Provider exceptions must propagate. Do not
   swallow them or turn them into a successful charge.

8. **Export sandbox.** Quote export paths must resolve to `./exports` or a
   descendant of it. Reject `..`, absolute paths, and sibling directories
   whose names only share a prefix with `exports`.

9. **Rounding.** Round **each line** to two decimal places with
   `ROUND_HALF_UP`, then sum. Do not sum high-precision lines and round once
   at the end. Tax uses the same per-line-then-sum rule on the taxable
   subtotal after it is already rounded to cents.

10. **Public signatures.** If you change a public function signature, update
    every caller in `src/`, `tests/`, and `examples/`. Leaving `examples/`
    broken is a defect.

11. **Tests must assert.** A new test that does not assert a behaviour is
    not coverage.
