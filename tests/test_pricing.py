"""Pricing tests derived from docs/design_pricing.md.

Oracle: project brief §4 (docs/requirements.md). Every expected value is a literal
calculated by hand in the design document; the system under test is never used to
compute its own expectation.
"""
import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee

T, F = True, False


# --- PR-01: negative subtotal --------------------------------------------------------

@pytest.mark.req("PR-01")
@pytest.mark.design("EP-P1", "BV-P1", "DT-D0", "DT-S0")
@pytest.mark.parametrize("subtotal", [-1, -500], ids=["minus_1", "minus_500"])
@pytest.mark.parametrize(
    "call",
    [
        lambda s: discount_rate(s, F, F),
        lambda s: discount_rate(s, T, T),
        lambda s: shipping_fee(s, F, F),
        lambda s: shipping_fee(s, T, T),
        lambda s: order_total(s, F, F, F),
        lambda s: order_total(s, T, T, T),
    ],
    ids=["discount_plain", "discount_premium_coupon", "shipping_plain",
         "shipping_premium_express", "total_plain", "total_all_flags"],
)
def test_negative_subtotal_raises_value_error(call, subtotal):
    with pytest.raises(ValueError):
        call(subtotal)


# --- PR-02: zero is valid --------------------------------------------------------------

@pytest.mark.req("PR-02", "TOT-01")
@pytest.mark.design("BV-P2", "EV-1", "EV-2")
def test_zero_subtotal_is_valid():
    assert discount_rate(0, F, F) == 0
    assert discount_rate(0, T, F) == 10
    assert shipping_fee(0, F, F) == 1000
    assert shipping_fee(0, T, F) == 500
    assert order_total(0, F, F, F) == 1000
    assert order_total(0, T, F, F) == 500


# --- Discount: boundaries --------------------------------------------------------------

@pytest.mark.req("PR-03", "PR-04")
@pytest.mark.design("EP-P2", "EP-P3", "EP-P5", "BV-P3", "BV-P4", "BV-P5", "BV-P6")
@pytest.mark.parametrize(
    "subtotal, expected_rate",
    [(1, 10), (5000, 10), (9999, 10), (10000, 15), (10001, 15), (12000, 15)],
    ids=["1_ten", "5000_ten", "9999_ten", "10000_fifteen_inclusive", "10001_fifteen", "12000_fifteen"],
)
def test_premium_discount_boundaries(subtotal, expected_rate):
    assert discount_rate(subtotal, T, F) == expected_rate


@pytest.mark.req("PR-05", "PR-06")
@pytest.mark.design("EP-P6", "EP-P7", "EP-P8", "BV-P10")
@pytest.mark.parametrize(
    "subtotal, coupon, expected_rate",
    [(9999, T, 5), (10000, T, 5), (9999, F, 0), (10000, F, 0)],
    ids=["9999_coupon", "10000_coupon", "9999_no_coupon", "10000_no_coupon"],
)
def test_coupon_discount_ignores_10000_threshold(subtotal, coupon, expected_rate):
    assert discount_rate(subtotal, F, coupon) == expected_rate


# --- Discount: complete decision table (all 8 rules) ----------------------------------

@pytest.mark.req("PR-03", "PR-04", "PR-05", "PR-06", "PR-07")
@pytest.mark.design("DT-D1", "DT-D2", "DT-D3", "DT-D4", "DT-D5", "DT-D6", "DT-D7", "DT-D8",
                    "DT-DR1", "DT-DR2", "DT-DR3", "DT-DR4", "EP-P5", "EP-P6", "EP-P7", "EP-P8")
@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected_rate",
    [
        (12000, T, T, 15),  # DT-D1
        (12000, T, F, 15),  # DT-D2
        (12000, F, T, 5),   # DT-D3
        (12000, F, F, 0),   # DT-D4
        (5000, T, T, 10),   # DT-D5
        (5000, T, F, 10),   # DT-D6
        (5000, F, T, 5),    # DT-D7
        (5000, F, F, 0),    # DT-D8
    ],
    ids=["D1_hi_prem_coup", "D2_hi_prem", "D3_hi_coup", "D4_hi_none",
         "D5_lo_prem_coup", "D6_lo_prem", "D7_lo_coup", "D8_lo_none"],
)
def test_discount_complete_decision_table(subtotal, premium, coupon, expected_rate):
    assert discount_rate(subtotal, premium, coupon) == expected_rate


# --- Shipping: boundaries --------------------------------------------------------------

@pytest.mark.req("SH-01", "SH-02", "SH-03", "SH-04")
@pytest.mark.design("EP-P4", "BV-P7", "BV-P8", "BV-P9", "BV-P11")
@pytest.mark.parametrize(
    "subtotal, premium, express, expected_fee",
    [
        (14999, F, F, 1000),
        (15000, F, F, 0),
        (15001, F, F, 0),
        (14999, F, T, 1500),
        (15000, F, T, 0),
        (14999, T, F, 500),
        (15000, T, F, 0),
        (20000, F, F, 0),
    ],
    ids=["14999_standard", "15000_free_inclusive", "15001_free", "14999_express",
         "15000_express_free", "14999_premium", "15000_premium_free", "20000_free"],
)
def test_shipping_boundaries(subtotal, premium, express, expected_fee):
    assert shipping_fee(subtotal, premium, express) == expected_fee


# --- Shipping: complete decision table (all 8 rules) ----------------------------------

@pytest.mark.req("SH-01", "SH-02", "SH-03", "SH-04")
@pytest.mark.design("DT-S1", "DT-S2", "DT-S3", "DT-S4", "DT-S5", "DT-S6", "DT-S7", "DT-S8",
                    "DT-SR1", "DT-SR2", "DT-SR3", "DT-SR4", "EP-P9", "EP-P10")
@pytest.mark.parametrize(
    "subtotal, premium, express, expected_fee",
    [
        (20000, T, T, 0),     # DT-S1
        (20000, T, F, 0),     # DT-S2
        (20000, F, T, 0),     # DT-S3
        (20000, F, F, 0),     # DT-S4
        (5000, T, T, 500),    # DT-S5 (premium + express -> 500)
        (5000, T, F, 500),    # DT-S6
        (5000, F, T, 1500),   # DT-S7
        (5000, F, F, 1000),   # DT-S8
    ],
    ids=["S1_hi_prem_exp", "S2_hi_prem", "S3_hi_exp", "S4_hi_none",
         "S5_lo_prem_exp", "S6_lo_prem", "S7_lo_exp", "S8_lo_none"],
)
def test_shipping_complete_decision_table(subtotal, premium, express, expected_fee):
    assert shipping_fee(subtotal, premium, express) == expected_fee


# --- Order total: formula, floor, original-subtotal shipping --------------------------

@pytest.mark.req("TOT-01", "TOT-02", "TOT-03", "PR-07")
@pytest.mark.design("EV-1", "EV-2", "EV-3", "EV-4", "EV-5", "EV-6", "EV-7", "EV-8",
                    "EV-9", "EV-10", "EV-11", "EV-12")
@pytest.mark.parametrize(
    "subtotal, premium, coupon, express, expected_total",
    [
        (0, F, F, F, 1000),       # EV-1
        (0, T, F, F, 500),        # EV-2
        (9999, T, F, F, 9500),    # EV-3  discount 999.9 -> 999
        (10001, T, F, F, 9001),   # EV-4  discount 1500.15 -> 1500
        (10003, T, F, F, 9003),   # EV-5  discount 1500.45 -> 1500
        (1999, F, T, F, 2900),    # EV-6  discount 99.95 -> 99
        (15000, T, F, F, 12750),  # EV-7  shipping 0 from ORIGINAL subtotal
        (15000, F, T, F, 14250),  # EV-8  shipping 0 from ORIGINAL subtotal
        (14999, F, F, T, 16499),  # EV-9
        (14999, T, F, T, 13250),  # EV-10 discount 2249.85 -> 2249, premium+express -> 500
        (12000, T, T, F, 10700),  # EV-11 no stacking
        (20000, F, F, T, 20000),  # EV-12 express ignored above 15,000
    ],
    ids=["EV1_zero", "EV2_zero_premium", "EV3_floor_9999", "EV4_floor_10001",
         "EV5_floor_10003", "EV6_floor_coupon", "EV7_orig_subtotal_premium",
         "EV8_orig_subtotal_coupon", "EV9_express", "EV10_premium_express",
         "EV11_no_stacking", "EV12_free_express"],
)
def test_order_total_expected_values(subtotal, premium, coupon, express, expected_total):
    assert order_total(subtotal, premium, coupon, express) == expected_total
