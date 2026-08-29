from __future__ import annotations

from dataclasses import dataclass

from checkoutcore.money import CheckoutError, Money


@dataclass(frozen=True)
class LineItem:
    sku: str
    quantity: int
    unit_price: Money

    def __post_init__(self) -> None:
        if self.quantity < 1:
            raise CheckoutError("quantity must be >= 1")
        if not self.sku:
            raise CheckoutError("sku is required")

    def line_total(self) -> Money:
        return self.unit_price.mul(self.quantity).rounded()
