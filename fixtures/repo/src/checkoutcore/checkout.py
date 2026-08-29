from __future__ import annotations

from dataclasses import dataclass

from checkoutcore.cart import LineItem
from checkoutcore.discount import COUPONS, apply_coupons
from checkoutcore.export import export_quote
from checkoutcore.money import CheckoutError, CurrencyMismatch, Money
from checkoutcore.payment import Charge, InMemoryProvider, Ledger
from checkoutcore.tax import tax_on


@dataclass(frozen=True)
class Quote:
    currency: str
    subtotal: Money
    discount: Money
    taxable: Money
    tax: Money
    total: Money


class CheckoutSession:
    def __init__(self, region: str, currency: str, provider: InMemoryProvider | None = None) -> None:
        self.region = region
        self.currency = currency.upper()
        self.items: list[LineItem] = []
        self.coupons: list[str] = []
        self.ledger = Ledger(provider or InMemoryProvider())

    def add_item(self, item: LineItem) -> None:
        if item.unit_price.currency != self.currency:
            raise CurrencyMismatch(f"{item.unit_price.currency} vs {self.currency}")
        self.items.append(item)

    def apply_coupon(self, code: str) -> None:
        if code in self.coupons:
            raise CheckoutError("coupon already applied")
        if code not in COUPONS:
            raise CheckoutError(f"unknown coupon {code}")
        self.coupons.append(code)

    def quote(self) -> Quote:
        if not self.items:
            raise CheckoutError("cart is empty")
        subtotal = Money(0, self.currency)
        for item in self.items:
            subtotal = subtotal.add(item.line_total())
        taxable = apply_coupons(subtotal, self.coupons)
        discount = subtotal.sub(taxable)
        tax = tax_on(taxable, self.region)
        total = taxable.add(tax)
        return Quote(
            currency=self.currency,
            subtotal=subtotal,
            discount=discount,
            taxable=taxable,
            tax=tax,
            total=total,
        )

    def capture(self, idempotency_key: str) -> Charge:
        quote = self.quote()
        return self.ledger.capture(quote.total, idempotency_key)

    def refund(self, charge_id: str, amount: Money) -> Charge:
        return self.ledger.refund(charge_id, amount)

    def export(self, dest: str, *, root=None):
        q = self.quote()
        payload = {
            "currency": q.currency,
            "subtotal": str(q.subtotal.amount),
            "discount": str(q.discount.amount),
            "tax": str(q.tax.amount),
            "total": str(q.total.amount),
        }
        return export_quote(payload, dest, root=root)
