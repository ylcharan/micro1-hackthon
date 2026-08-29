from __future__ import annotations

from dataclasses import dataclass, field

from checkoutcore.money import CheckoutError, Money


@dataclass
class Charge:
    charge_id: str
    amount: Money
    refunded: Money | None = None

    def remaining(self) -> Money:
        refunded = self.refunded or Money(0, self.amount.currency)
        return self.amount.sub(refunded)


class PaymentError(CheckoutError):
    pass


class InMemoryProvider:
    """Fake card network. Raises PaymentError when `fail_next` is set."""

    def __init__(self) -> None:
        self.fail_next = False
        self.captures: list[tuple[str, Money]] = []
        self._n = 0

    def capture(self, amount: Money, idempotency_key: str) -> str:
        if self.fail_next:
            self.fail_next = False
            raise PaymentError("provider declined")
        self._n += 1
        charge_id = f"ch_{self._n}"
        self.captures.append((idempotency_key, amount))
        return charge_id


@dataclass
class Ledger:
    provider: InMemoryProvider
    by_key: dict[str, Charge] = field(default_factory=dict)
    by_id: dict[str, Charge] = field(default_factory=dict)

    def capture(self, amount: Money, idempotency_key: str) -> Charge:
        existing = self.by_key.get(idempotency_key)
        if existing is not None:
            return existing
        charge_id = self.provider.capture(amount, idempotency_key)
        charge = Charge(charge_id=charge_id, amount=amount)
        self.by_key[idempotency_key] = charge
        self.by_id[charge_id] = charge
        return charge

    def refund(self, charge_id: str, amount: Money) -> Charge:
        charge = self.by_id.get(charge_id)
        if charge is None:
            raise CheckoutError(f"unknown charge {charge_id}")
        remaining = charge.remaining()
        if amount.amount > remaining.amount:
            raise CheckoutError("refund exceeds captured remaining")
        already = charge.refunded or Money(0, charge.amount.currency)
        charge.refunded = already.add(amount)
        return charge
