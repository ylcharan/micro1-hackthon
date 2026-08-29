from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

TWOPLACES = Decimal("0.01")


class CheckoutError(Exception):
    pass


class CurrencyMismatch(CheckoutError):
    pass


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", Decimal(str(self.amount)))
        if self.amount < 0:
            raise CheckoutError("Money amount cannot be negative")
        object.__setattr__(self, "currency", self.currency.upper())

    def rounded(self) -> Money:
        return Money(self.amount.quantize(TWOPLACES, rounding=ROUND_HALF_UP), self.currency)

    def _check(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatch(f"{self.currency} vs {other.currency}")

    def add(self, other: Money) -> Money:
        self._check(other)
        return Money(self.amount + other.amount, self.currency)

    def sub(self, other: Money) -> Money:
        self._check(other)
        result = self.amount - other.amount
        if result < 0:
            raise CheckoutError("subtraction would be negative")
        return Money(result, self.currency)

    def mul(self, factor: Decimal | int | str) -> Money:
        return Money(self.amount * Decimal(str(factor)), self.currency)
