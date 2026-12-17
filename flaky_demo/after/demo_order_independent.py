from bookstore.orders import Bookstore


def test_order_total_standard():
    store = Bookstore({"B1": 5})
    total = store.place("O1", "B1", 1, 100)
    assert total == 1100
    assert store.stock["B1"] == 4


def test_order_reduces_stock_independently():
    store = Bookstore({"B1": 5})
    store.place("O2", "B1", 2, 100)
    assert store.stock["B1"] == 3
