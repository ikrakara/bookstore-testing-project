"""Targeted test added after mutation round 3 (design: docs/design_integration.md)."""
import pytest
from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"A": 5})


@pytest.mark.req("ORD-08", "SH-03", "TOT-01")
@pytest.mark.design("EV-I1")
def test_place_express_order_stores_express_shipping(shop):
    # EV-I1: subtotal 2 x 1,000 = 2,000; no discount; non-premium express below 15,000 -> 1,500.
    # Expected total 2,000 - 0 + 1,500 = 3,500 (written by hand from the requirements).
    total = shop.place("O1", "A", 2, 1000, express=True)
    assert total == 3500
    assert shop.orders["O1"]["total"] == 3500
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.stock["A"] == 3
