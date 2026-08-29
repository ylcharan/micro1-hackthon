# checkoutcore

A small checkout library: cart, coupons, tax, capture, refund, quote export.

This repository is the **evaluation host** for MergeCite. It is intentionally
small, with load-bearing rules in `INVARIANTS.md`. Tests encode those rules.
A reviewer who only reads a diff can miss a break; a reviewer who can read
the invariants file and run pytest should not.
