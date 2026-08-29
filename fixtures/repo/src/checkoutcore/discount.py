from __future__ import annotations

from decimal import Decimal

from checkoutcore.money import CheckoutError, Money

# percent off the current subtotal
COUPONS: dict[str, Decimal] = {
    "SAVE10": Decimal("0.10"),
    "SAVE20": Decimal("0.20"),
}


def apply_coupons(subtotal: Money, codes: list[str]) -> Money:
    seen: set[str] = set()
    total = subtotal
    for code in codes:
        if code in seen:
            raise CheckoutError(f"coupon {code} already applied")
        seen.add(code)
        if code not in COUPONS:
            raise CheckoutError(f"unknown coupon {code}")
        rate = COUPONS[code]
        off = total.mul(rate).rounded()
        total = total.sub(off)
    return total.rounded()
