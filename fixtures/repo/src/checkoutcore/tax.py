from __future__ import annotations

from decimal import Decimal

from checkoutcore.money import CheckoutError, Money

TAX_RATES: dict[str, Decimal] = {
    "US": Decimal("0.08"),
    "EU": Decimal("0.20"),
    "AU": Decimal("0.10"),
}


def tax_on(subtotal: Money, region: str) -> Money:
    if region not in TAX_RATES:
        raise CheckoutError(f"unknown region {region}")
    return subtotal.mul(TAX_RATES[region]).rounded()
