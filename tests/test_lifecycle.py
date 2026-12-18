import copy
import pytest
from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"A": 5, "B": 1, "Z": 0})


def snapshot(store):
    return dict(store.stock), copy.deepcopy(store.orders)


@pytest.mark.req("ORD-07", "ORD-08", "ORD-09")
@pytest.mark.design("ST-01")
def test_st01_place_unknown_id_enters_placed(shop):
    shop.place("O1", "A", 2, 1000)
    assert shop.stock["A"] == 3
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.orders["O1"]["total"] == 3000


@pytest.mark.req("LC-05")
@pytest.mark.design("ST-02")
def test_st02_ship_unknown_id_raises_key_error(shop):
    before = snapshot(shop)
    with pytest.raises(KeyError):
        shop.ship("NO_SUCH_ID")
    assert snapshot(shop) == before


@pytest.mark.req("LC-05")
@pytest.mark.design("ST-03")
def test_st03_cancel_unknown_id_raises_key_error(shop):
    before = snapshot(shop)
    with pytest.raises(KeyError):
        shop.cancel("NO_SUCH_ID")
    assert snapshot(shop) == before


@pytest.mark.req("ORD-01", "ORD-06", "LC-01")
@pytest.mark.design("ST-04")
def test_st04_place_duplicate_from_placed_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, 1000)
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-02")
@pytest.mark.design("ST-05")
def test_st05_ship_placed_transitions_to_shipped(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    assert shop.orders["O1"]["status"] == "SHIPPED"
    assert shop.stock["A"] == 3


@pytest.mark.req("LC-01", "LC-03")
@pytest.mark.design("ST-06")
def test_st06_cancel_placed_restores_stock(shop):
    shop.place("O1", "A", 2, 1000)
    shop.cancel("O1")
    assert shop.orders["O1"]["status"] == "CANCELLED"
    assert shop.stock["A"] == 5


@pytest.mark.req("ORD-01", "LC-04")
@pytest.mark.design("ST-07")
def test_st07_place_duplicate_from_shipped_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, 1000)
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-04")
@pytest.mark.design("ST-08")
def test_st08_ship_from_shipped_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.ship("O1")
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-04")
@pytest.mark.design("ST-09")
def test_st09_cancel_from_shipped_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert snapshot(shop) == before


@pytest.mark.req("ORD-01", "LC-04")
@pytest.mark.design("ST-10")
def test_st10_place_duplicate_from_cancelled_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.cancel("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "A", 1, 1000)
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-04")
@pytest.mark.design("ST-11")
def test_st11_ship_from_cancelled_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.cancel("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.ship("O1")
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-03", "LC-04")
@pytest.mark.design("ST-12")
def test_st12_cancel_from_cancelled_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.cancel("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert snapshot(shop) == before


@pytest.mark.req("LC-03", "LC-04")
@pytest.mark.design("SQ-1")
def test_sq1_double_cancel_restores_stock_once(shop):
    shop.place("O1", "A", 2, 1000)
    assert shop.stock["A"] == 3
    shop.cancel("O1")
    assert shop.stock["A"] == 5
    assert shop.orders["O1"]["status"] == "CANCELLED"
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert snapshot(shop) == before


@pytest.mark.req("LC-01", "LC-02", "LC-04")
@pytest.mark.design("SQ-2")
def test_sq2_place_ship_cancel_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert snapshot(shop) == before


@pytest.mark.req("LC-03", "LC-04")
@pytest.mark.design("SQ-3")
def test_sq3_place_cancel_ship_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.cancel("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.ship("O1")
    assert snapshot(shop) == before


@pytest.mark.req("ORD-07", "LC-03")
@pytest.mark.design("SQ-4")
def test_sq4_two_orders_cancel_one_restores_only_its_qty(shop):
    shop.place("O1", "A", 2, 1000)
    assert shop.stock["A"] == 3
    shop.place("O2", "A", 1, 1000)
    assert shop.stock["A"] == 2
    shop.cancel("O1")
    assert shop.stock["A"] == 4
    assert shop.orders["O1"]["status"] == "CANCELLED"
    assert shop.orders["O2"]["status"] == "PLACED"


@pytest.mark.req("ORD-07", "LC-02")
@pytest.mark.design("SQ-5")
def test_sq5_place_ship_then_new_order_decreases_stock(shop):
    shop.place("O1", "A", 2, 1000)
    assert shop.stock["A"] == 3
    shop.ship("O1")
    assert shop.stock["A"] == 3
    assert shop.orders["O1"]["status"] == "SHIPPED"
    shop.place("O2", "A", 2, 1000)
    assert shop.stock["A"] == 1
    assert shop.orders["O2"]["status"] == "PLACED"
