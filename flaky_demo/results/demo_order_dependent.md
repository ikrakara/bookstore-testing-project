# Repeat runs: `flaky_demo/before/demo_order_dependent.py`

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
