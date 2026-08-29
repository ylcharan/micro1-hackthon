from decimal import Decimal

import pytest

from checkoutcore.money import CheckoutError, CurrencyMismatch, Money


def test_add_same_currency():
    a = Money(Decimal("1.10"), "usd")
    b = Money(Decimal("2.20"), "USD")
    assert a.add(b).amount == Decimal("3.30")


def test_mismatch_raises():
    with pytest.raises(CurrencyMismatch):
        Money(1, "USD").add(Money(1, "EUR"))


def test_negative_rejected():
    with pytest.raises(CheckoutError):
        Money(Decimal("-0.01"), "USD")
