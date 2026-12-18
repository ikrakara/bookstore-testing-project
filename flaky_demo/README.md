# Flaky-test demonstration

This folder belongs to Phase C of the project (report, Chapter 10). It is **not** part of the final suite: `pytest.ini` restricts collection to `tests/`, so neither `pytest` nor CI runs these files.

| Path | Content |
|---|---|
| `before/demo_order_dependent.py` | two tests that share module-level state; one of them fails when the other runs first (order-dependent, flaky) |
| `after/demo_order_independent.py` | the same tests after the repair: an `autouse` fixture resets the shared `SHARED_STATE` before and after every test, so the order no longer matters |
| `run_repeats.py` | runs a test file or folder several times, each time in a different seeded order, and records every run |
| `results/` | recorded runs: `demo_order_dependent.*` (before) and `demo_order_independent.*` (after) |

## Reproducing the recorded runs

    python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 12 --seed-base 0
    python flaky_demo/run_repeats.py flaky_demo/after/demo_order_independent.py --runs 12 --seed-base 0

Run *i* uses seed `seed-base + i`, so the same command always produces the same orders. Output: `results/<file stem>.csv` (run, seed, order, passed, failed) and `results/<file stem>.md` (table). Re-running overwrites these files.

`--order fixed` runs the tests in file order instead of a shuffled order.

## Order independence of the real suite

    python flaky_demo/run_repeats.py tests --runs 10 --seed-base 200

Seeds 201–210, all ten runs passed (recorded in `evidence/final/final_suite_shuffle_10runs.csv` and `.md`; a re-run writes `flaky_demo/results/tests.*`).
