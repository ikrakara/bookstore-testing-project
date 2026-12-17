import pytest
from bookstore.orders import Bookstore

SHARED_STATE = {"promo_active": False}


@pytest.fixture(autouse=True)
def reset_shared_state():
    SHARED_STATE["promo_active"] = False
    yield
    SHARED_STATE["promo_active"] = False


def test_toggle_promo_state():
    SHARED_STATE["promo_active"] = not SHARED_STATE["promo_active"]
    assert SHARED_STATE["promo_active"] is True


def test_order_total_expects_clean_promo():
    store = Bookstore({"B1": 5})
    total = store.place("O1", "B1", 1, 100)
    assert total == 1100
    assert SHARED_STATE["promo_active"] is False
