"""These tests exist so a PR can add a vacuous sibling without touching them."""

from checkoutcore.tax import TAX_RATES


def test_known_regions():
    assert set(TAX_RATES) == {"US", "EU", "AU"}
