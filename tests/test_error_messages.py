"""Exception-type contract for the public API (docs/design_pricing.md §7).

Each in-scope invalid call must raise exactly the exception class named in the
requirements: ValueError for invalid values and invalid transitions, KeyError for
unknown order IDs. Only the class is checked: the brief does not specify message
text, and the "nothing changed" assertions live in the orders test files.
Out-of-scope input types (floats, None, strings for numbers) are deliberately absent.
"""
import pytest

from bookstore.orders import Bookstore
from bookstore.pricing import discount_rate, order_total, shipping_fee


def fresh_shop():
    """A new Bookstore for every case: A has 5 items, Z is out of stock."""
    return Bookstore({"A": 5, "Z": 0})


def placed():
    shop = fresh_shop()
    shop.place("O1", "A", 1, 100)
    return shop


def shipped():
    shop = placed()
    shop.ship("O1")
    return shop


def cancelled():
    shop = placed()
    shop.cancel("O1")
    return shop


CASES = [
    # (id, setup, action, expected exception)
    ("discount_negative", fresh_shop, lambda s: discount_rate(-1, False, False), ValueError),
    ("shipping_negative", fresh_shop, lambda s: shipping_fee(-1, False, False), ValueError),
    ("total_negative", fresh_shop, lambda s: order_total(-1, False, False, False), ValueError),
    ("place_duplicate_id", placed, lambda s: s.place("O1", "A", 1, 100), ValueError),
    ("place_unknown_sku", fresh_shop, lambda s: s.place("O1", "NOPE", 1, 100), ValueError),
    ("place_qty_zero", fresh_shop, lambda s: s.place("O1", "A", 0, 100), ValueError),
    ("place_qty_negative", fresh_shop, lambda s: s.place("O1", "A", -1, 100), ValueError),
    ("place_price_zero", fresh_shop, lambda s: s.place("O1", "A", 1, 0), ValueError),
    ("place_price_negative", fresh_shop, lambda s: s.place("O1", "A", 1, -1), ValueError),
    ("place_out_of_stock", fresh_shop, lambda s: s.place("O1", "Z", 1, 100), ValueError),
    ("place_more_than_stock", fresh_shop, lambda s: s.place("O1", "A", 6, 100), ValueError),
    ("ship_unknown_id", fresh_shop, lambda s: s.ship("NOPE"), KeyError),
    ("cancel_unknown_id", fresh_shop, lambda s: s.cancel("NOPE"), KeyError),
    ("place_same_id_after_ship", shipped, lambda s: s.place("O1", "A", 1, 100), ValueError),
    ("place_same_id_after_cancel", cancelled, lambda s: s.place("O1", "A", 1, 100), ValueError),
    ("ship_shipped", shipped, lambda s: s.ship("O1"), ValueError),
    ("cancel_shipped", shipped, lambda s: s.cancel("O1"), ValueError),
    ("ship_cancelled", cancelled, lambda s: s.ship("O1"), ValueError),
    ("cancel_cancelled", cancelled, lambda s: s.cancel("O1"), ValueError),
]


@pytest.mark.req("PR-01", "ORD-01", "ORD-02", "ORD-03", "ORD-04", "ORD-05", "LC-01", "LC-04", "LC-05")
@pytest.mark.design("EP-P1", "BV-P1", "ST-02", "ST-03", "ST-04", "ST-07", "ST-08", "ST-09",
                    "ST-10", "ST-11", "ST-12", "EP-O4", "BV-O1", "BV-O5", "BV-O7", "BV-O8",
                    "BV-O10", "BV-O11")
@pytest.mark.parametrize("setup, action, expected", [c[1:] for c in CASES], ids=[c[0] for c in CASES])
def test_invalid_call_raises_specified_exception(setup, action, expected):
    shop = setup()
    with pytest.raises(expected) as info:
        action(shop)
    assert type(info.value) is expected   # exactly this class, not a subclass or another error
