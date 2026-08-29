from decimal import Decimal

import pytest

from checkoutcore import CheckoutSession, LineItem, Money
from checkoutcore.money import CheckoutError, CurrencyMismatch
from checkoutcore.payment import PaymentError


def _session() -> CheckoutSession:
    s = CheckoutSession("US", "USD")
    s.add_item(LineItem("sku-a", 2, Money(Decimal("10.00"), "USD")))
    return s


def test_tax_after_discount():
    s = _session()
    s.apply_coupon("SAVE10")
    q = s.quote()
    # subtotal 20, 10% off -> 18 taxable, 8% tax -> 1.44, total 19.44
    assert q.subtotal.amount == Decimal("20.00")
    assert q.taxable.amount == Decimal("18.00")
    assert q.tax.amount == Decimal("1.44")
    assert q.total.amount == Decimal("19.44")


def test_coupon_once():
    s = _session()
    s.apply_coupon("SAVE10")
    with pytest.raises(CheckoutError):
        s.apply_coupon("SAVE10")


def test_quantity_rejected_at_line():
    with pytest.raises(CheckoutError):
        LineItem("sku-a", 0, Money(Decimal("1.00"), "USD"))


def test_currency_mismatch_on_add():
    s = CheckoutSession("US", "USD")
    with pytest.raises(CurrencyMismatch):
        s.add_item(LineItem("sku-a", 1, Money(Decimal("1.00"), "EUR")))


def test_idempotent_capture():
    s = _session()
    a = s.capture("key-1")
    b = s.capture("key-1")
    assert a.charge_id == b.charge_id
    assert len(s.ledger.provider.captures) == 1


def test_refund_cap():
    s = _session()
    charge = s.capture("key-1")
    with pytest.raises(CheckoutError):
        s.refund(charge.charge_id, Money(Decimal("999.00"), "USD"))


def test_provider_error_surfaces():
    s = _session()
    s.ledger.provider.fail_next = True
    with pytest.raises(PaymentError):
        s.capture("key-fail")


def test_per_line_rounding():
    s = CheckoutSession("US", "USD")
    s.add_item(LineItem("a", 1, Money(Decimal("0.125"), "USD")))
    s.add_item(LineItem("b", 1, Money(Decimal("0.125"), "USD")))
    q = s.quote()
    # each line rounds to 0.13, subtotal 0.26 not 0.25
    assert q.subtotal.amount == Decimal("0.26")
