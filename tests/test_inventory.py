import copy
import pytest
from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"A": 5, "B": 1, "Z": 0})


def snapshot(store):
    return dict(store.stock), copy.deepcopy(store.orders)


@pytest.mark.req("ORD-01", "ORD-03", "ORD-04", "ORD-05", "ORD-07", "ORD-08", "ORD-09")
@pytest.mark.design("EP-O1", "EP-O3", "EP-O5", "EP-O8", "EP-O11")
def test_place_valid_order_decreases_stock_and_sets_placed(shop):
    shop.place("O1", "A", 3, 200)
    assert shop.stock["A"] == 2
    assert "O1" in shop.orders
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.orders["O1"]["total"] == 1600


@pytest.mark.req("ORD-01", "ORD-06")
@pytest.mark.design("EP-O2")
def test_place_duplicate_order_id_rejected(shop):
    shop.place("O1", "A", 1, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, 100)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-02", "ORD-06")
@pytest.mark.design("EP-O4")
def test_place_unknown_sku_rejected(shop):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "UNKNOWN", 1, 100)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-05", "ORD-06", "ORD-07")
@pytest.mark.design("EP-O10", "BV-O1")
def test_place_from_zero_stock_rejected(shop):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "Z", 1, 100)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-05", "ORD-07")
@pytest.mark.design("BV-O2")
def test_place_exact_stock_of_one_accepted(shop):
    shop.place("O1", "B", 1, 100)
    assert shop.stock["B"] == 0
    assert shop.orders["O1"]["status"] == "PLACED"


@pytest.mark.req("ORD-05", "ORD-07")
@pytest.mark.design("BV-O3", "BV-O4")
@pytest.mark.parametrize(
    "qty, expected_stock",
    [(4, 1), (5, 0)],
    ids=["stock5_qty4", "stock5_qty5_exact"],
)
def test_place_up_to_available_stock_is_accepted(shop, qty, expected_stock):
    shop.place("O1", "A", qty, 100)
    assert shop.stock["A"] == expected_stock
    assert shop.orders["O1"]["status"] == "PLACED"


@pytest.mark.req("ORD-05", "ORD-06")
@pytest.mark.design("EP-O7", "BV-O5")
def test_place_exceeding_stock_rejected(shop):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 6, 100)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-03", "ORD-07")
@pytest.mark.design("BV-O6")
def test_place_minimum_valid_quantity_accepted(shop):
    shop.place("O1", "A", 1, 100)
    assert shop.stock["A"] == 4
    assert shop.orders["O1"]["status"] == "PLACED"


@pytest.mark.req("ORD-03", "ORD-06")
@pytest.mark.design("EP-O6", "BV-O7", "BV-O8")
@pytest.mark.parametrize("qty", [0, -1], ids=["qty_zero", "qty_minus_one"])
def test_place_invalid_quantity_rejected(shop, qty):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", qty, 100)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-04", "ORD-07")
@pytest.mark.design("BV-O9")
def test_place_minimum_valid_price_accepted(shop):
    shop.place("O1", "A", 1, 1)
    assert shop.stock["A"] == 4
    assert shop.orders["O1"]["status"] == "PLACED"


@pytest.mark.req("ORD-04", "ORD-06")
@pytest.mark.design("EP-O9", "BV-O10", "BV-O11")
@pytest.mark.parametrize("price", [0, -1], ids=["price_zero", "price_minus_one"])
def test_place_invalid_unit_price_rejected(shop, price):
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, price)
    assert snapshot(shop) == before


@pytest.mark.req("ORD-08", "ORD-09", "TOT-01", "TOT-02", "TOT-03")
@pytest.mark.design("EV-O1", "EV-O2", "EV-O3", "EV-O4")
@pytest.mark.parametrize(
    "order_id, sku, qty, unit_price, kwargs, expected_total",
    [
        ("O1", "A", 2, 1000, {}, 3000),
        ("O2", "A", 2, 1000, {"premium": True}, 2300),
        ("O3", "A", 2, 1000, {"coupon": True}, 2900),
        ("O4", "A", 3, 5000, {}, 15000),
    ],
    ids=["ev_o1_standard", "ev_o2_premium", "ev_o3_coupon", "ev_o4_free_shipping"],
)
def test_place_stores_expected_total_and_placed_status(
    shop, order_id, sku, qty, unit_price, kwargs, expected_total
):
    shop.place(order_id, sku, qty, unit_price, **kwargs)
    assert shop.orders[order_id]["status"] == "PLACED"
    assert shop.orders[order_id]["total"] == expected_total
