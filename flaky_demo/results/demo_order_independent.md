# Repeat runs: `flaky_demo/after/demo_order_independent.py`

2026-12-17T22:29:58+03:00 | python 3.12.2 | Windows-11-10.0.26300-SP0 | mode shuffle, seeds 1..12

**12/12 runs passed, 0/12 failed.**

| Run | Seed | Order | Passed | Failed | Failing tests | Outcome |
|---|---|---|---|---|---|---|
| 1 | 1 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 2 | 2 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 3 | 3 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 4 | 4 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 5 | 5 | test_order_total_standard > test_order_reduces_stock_independently | 2 | 0 |  | PASS |
| 6 | 6 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 7 | 7 | test_order_total_standard > test_order_reduces_stock_independently | 2 | 0 |  | PASS |
| 8 | 8 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 9 | 9 | test_order_total_standard > test_order_reduces_stock_independently | 2 | 0 |  | PASS |
| 10 | 10 | test_order_reduces_stock_independently > test_order_total_standard | 2 | 0 |  | PASS |
| 11 | 11 | test_order_total_standard > test_order_reduces_stock_independently | 2 | 0 |  | PASS |
| 12 | 12 | test_order_total_standard > test_order_reduces_stock_independently | 2 | 0 |  | PASS |

| Test | Runs failed |
|---|---|
| test_order_total_standard | 0/12 |
| test_order_reduces_stock_independently | 0/12 |
