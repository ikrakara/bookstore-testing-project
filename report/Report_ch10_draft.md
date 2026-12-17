### Before (`flaky_demo/results/demo_order_dependent.md`)
# 10. Flaky-Test Investigation

This section documents a controlled flaky-test demonstration on the `orders` module, diagnoses the root cause, applies a proper isolation fix, and verifies that the final test suite passes reliably regardless of execution order.

## 10.1 Demo Code (`before` vs. `after`)

To avoid polluting the main test suite (`testpaths = tests`), the demo files are placed under `flaky_demo/` and named `demo_*.py`.

**Before (`flaky_demo/before/demo_order_dependent.py`) — excerpt:**

```python
SHARED_STATE = {"promo_active": False}


def test_toggle_promo_state():
    SHARED_STATE["promo_active"] = not SHARED_STATE["promo_active"]
    assert SHARED_STATE["promo_active"] is True


def test_order_total_expects_clean_promo():
    store = Bookstore({"B1": 5})
    total = store.place("O1", "B1", 1, 100)
    assert total == 1100
    assert SHARED_STATE["promo_active"] is False# Repeat runs: `flaky_demo/before/demo_order_dependent.py`

2026-12-17T22:29:35+03:00 | python 3.12.2 | Windows-11-10.0.26300-SP0 | mode shuffle, seeds 1..12

**7/12 runs passed, 5/12 failed.**

| Run | Seed | Order | Passed | Failed | Failing tests | Outcome |
|---|---|---|---|---|---|---|
| 1 | 1 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 2 | 2 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 3 | 3 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 4 | 4 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 5 | 5 | test_toggle_promo_state > test_order_total_expects_clean_promo | 1 | 1 | test_order_total_expects_clean_promo | FAIL |
| 6 | 6 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 7 | 7 | test_toggle_promo_state > test_order_total_expects_clean_promo | 1 | 1 | test_order_total_expects_clean_promo | FAIL |
| 8 | 8 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 9 | 9 | test_toggle_promo_state > test_order_total_expects_clean_promo | 1 | 1 | test_order_total_expects_clean_promo | FAIL |
| 10 | 10 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 11 | 11 | test_toggle_promo_state > test_order_total_expects_clean_promo | 1 | 1 | test_order_total_expects_clean_promo | FAIL |
| 12 | 12 | test_toggle_promo_state > test_order_total_expects_clean_promo | 1 | 1 | test_order_total_expects_clean_promo | FAIL |

| Test | Runs failed |
|---|---|
| test_toggle_promo_state | 0/12 |
| test_order_total_expects_clean_promo | 5/12 |

### After (laky_demo/results/demo_order_independent.md)

# Repeat runs: `flaky_demo/after/demo_order_independent.py`

2026-12-17T22:36:57+03:00 | python 3.12.2 | Windows-11-10.0.26300-SP0 | mode shuffle, seeds 1..12

**12/12 runs passed, 0/12 failed.**

| Run | Seed | Order | Passed | Failed | Failing tests | Outcome |
|---|---|---|---|---|---|---|
| 1 | 1 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 2 | 2 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 3 | 3 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 4 | 4 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 5 | 5 | test_toggle_promo_state > test_order_total_expects_clean_promo | 2 | 0 |  | PASS |
| 6 | 6 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 7 | 7 | test_toggle_promo_state > test_order_total_expects_clean_promo | 2 | 0 |  | PASS |
| 8 | 8 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 9 | 9 | test_toggle_promo_state > test_order_total_expects_clean_promo | 2 | 0 |  | PASS |
| 10 | 10 | test_order_total_expects_clean_promo > test_toggle_promo_state | 2 | 0 |  | PASS |
| 11 | 11 | test_toggle_promo_state > test_order_total_expects_clean_promo | 2 | 0 |  | PASS |
| 12 | 12 | test_toggle_promo_state > test_order_total_expects_clean_promo | 2 | 0 |  | PASS |

| Test | Runs failed |
|---|---|
| test_toggle_promo_state | 0/12 |
| test_order_total_expects_clean_promo | 0/12 |

## 10.6 Main Suite Isolation Verification

In addition to the controlled demo, the final expanded test suite was verified for order independence and file-level isolation. The suite passed **10/10** runs across 10 randomized orders, and every test file passed when executed individually. The logs for these verification runs are recorded under `evidence/phaseC/isolation/`.


