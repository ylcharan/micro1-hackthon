"""Example caller of the public checkout API. Must keep compiling."""

from decimal import Decimal

from checkoutcore import CheckoutSession, LineItem, Money


def quote_demo() -> str:
    session = CheckoutSession("US", "USD")
    session.add_item(LineItem("sku-a", 2, Money(Decimal("19.99"), "USD")))
    session.apply_coupon("SAVE10")
    q = session.quote()
    return f"{q.total.amount} {q.currency}"


if __name__ == "__main__":
    print(quote_demo())
