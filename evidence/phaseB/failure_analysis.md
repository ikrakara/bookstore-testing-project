# Failure analysis — expanded suite against the original code

Source run: `evidence/phaseB/10_expanded_vs_original.txt` (JUnit: `10_expanded_vs_original_junit.xml`), recorded on `main` at commit `abe7476` (tag `phaseA-complete`). `git diff v0-original -- bookstore tests/test_starter.py` was empty, so the code under test is the unmodified original.

**Result: 115 tests, 109 passed, 6 failed.** Coverage of the same run (`11_expanded_vs_original_cov.txt`): 50/50 statements and 26/26 branch outcomes, i.e. 100 % statement and 100 % branch coverage, with 6 failing tests.

## 1. Failing tests

| # | Failing test | Requirement(s) | Expected (oracle) | Actual (original code) |
|---|---|---|---|---|
| F1 | `test_pricing.py::test_premium_discount_boundaries[10000_fifteen_inclusive]` | PR-03 | `discount_rate(10000, True, False)` = 15 | 10 (`assert 10 == 15`) |
| F2 | `test_inventory.py::test_place_exact_stock_of_one_accepted` | ORD-05, ORD-07 | stock B = 1, `place("O1","B",1,100)` accepted, stock → 0 | `ValueError: insufficient stock` |
| F3 | `test_inventory.py::test_place_up_to_available_stock_is_accepted[stock5_qty5_exact]` | ORD-05, ORD-07 | stock A = 5, ordering 5 accepted, stock → 0 | `ValueError: insufficient stock` |
| F4 | `test_lifecycle.py::test_st09_cancel_from_shipped_rejected` | LC-01, LC-04 | `cancel` on a SHIPPED order raises ValueError, nothing changes | no exception (`DID NOT RAISE ValueError`) |
| F5 | `test_lifecycle.py::test_sq2_place_ship_cancel_rejected` | LC-01, LC-02, LC-04 | place → ship → cancel: the cancel raises ValueError | no exception |
| F6 | `test_error_messages.py::test_invalid_call_raises_specified_exception[cancel_shipped]` | LC-01, LC-04 | ValueError | no exception |

## 2. Grouping by root cause

| Defect | Failing tests | Root cause (located after the failures were recorded) | Owner |
|---|---|---|---|
| **D1** | F1 | `bookstore/pricing.py` line 4 uses `subtotal > 10000`; the requirement says "at least 10,000" (`>=`) | İkranur |
| **D5** | F2, F3 | `bookstore/orders.py` line 14 rejects `quantity >= stock`; the requirement allows ordering exactly the available stock, so the check must be `quantity > stock` | Sema |
| **D6** | F4, F5, F6 | `bookstore/orders.py` line 30 only blocks cancelling a CANCELLED order; a SHIPPED order is cancelled, its stock is restored and its status becomes CANCELLED. Only PLACED orders may be cancelled | Sema |

Six failing tests come from **three** defects: several tests failing for one root cause are counted as one defect. (Defect IDs follow the team's reservation: D1–D4 pricing, D5–D9 orders.)

## 3. Tests that passed although they exercise the defective code

| Defect | Passing tests that reach the faulty line | Why they could not detect it |
|---|---|---|
| D1 | `9999_ten`, `10001_fifteen`, `12000_fifteen`, all `DT-D*` rules (12,000 / 5,000), EV-4, EV-5, EV-7 | `>` and `>=` give the same result for every subtotal except exactly 10,000 |
| D5 | `stock5_qty4`, BV-O5 (qty 6), BV-O6 (qty 1) and all lifecycle tests with qty 2 of 5 | `>=` and `>` agree whenever quantity ≠ stock |
| D6 | ST-12 / SQ-1 (cancel from CANCELLED), ST-08 (ship from SHIPPED) | the code does block the CANCELLED→cancel and SHIPPED→ship cells; only the SHIPPED→cancel cell is wrong |

The starter suite (2 tests) reaches none of the three faulty cases: `shipping_fee(5000, …)` and an order of 2 out of 5.

## 4. Why 100 % coverage did not reveal these defects

Every faulty line was executed by the expanded suite. The defects were found only by tests whose *inputs* sit exactly on the faulty case (subtotal = 10,000; quantity = stock; cancel after ship) and whose *assertions* compare with the value the requirements prescribe. Coverage measures execution, not checking; this is analysed further with mutation testing in Chapter 8.
