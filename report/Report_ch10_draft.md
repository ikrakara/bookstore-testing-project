## 10. Flaky-test investigation (Phase C)

A *flaky* test passes or fails without any change to the code or the test. The brief asks for one such test to be demonstrated, diagnosed and repaired, with at least ten repeated runs before and after the repair. This chapter documents a deliberately order-dependent test on the `orders` module, the diagnosis of its cause, the repair, and a check that the project's real suite does not suffer from the same problem.

### 10.1 Set-up

The demonstration is kept outside the real suite. Its files live in `flaky_demo/` and are named `demo_*.py`; because `pytest.ini` sets `testpaths = tests`, a normal `python -m pytest` (locally or in CI) never collects them.

| File | Purpose |
|---|---|
| `flaky_demo/before/demo_order_dependent.py` | two tests that share mutable state (the flaky version) |
| `flaky_demo/after/demo_order_independent.py` | the same two tests, isolated by a fixture (the repaired version) |
| `flaky_demo/run_repeats.py` | runs a file *N* times, each time in a random but seeded order, and records the outcome of every test |
| `flaky_demo/results/demo_order_dependent.*`, `demo_order_independent.*` | results of the repeated runs (CSV and Markdown) |
| `evidence/phaseC/flaky/*.txt` | single runs used in the diagnosis: file order before and after, failing test alone |

*Table 10.1 — Files of the flaky-test demonstration.*

`run_repeats.py` makes every run reproducible: run *i* shuffles the collected tests with the seed *i*, passes them to pytest **in that explicit order**, and reads the outcome of each test from pytest's JUnit XML report. Running the script again with the same seeds repeats exactly the same orders.

### 10.2 The flaky test

```python
from bookstore.orders import Bookstore

SHARED_STATE = {"promo_active": False}


def test_toggle_promo_state():
    SHARED_STATE["promo_active"] = not SHARED_STATE["promo_active"]
    assert SHARED_STATE["promo_active"] is True


def test_order_total_expects_clean_promo():
    store = Bookstore({"B1": 5})
    total = store.place("O1", "B1", 1, 100)
    assert total == 1100
    assert SHARED_STATE["promo_active"] is False
```

*Listing 10.1 — `flaky_demo/before/demo_order_dependent.py`.*

Each test is correct on its own. The first toggles a promotion flag and checks that it is on; the second places an order (subtotal 100, standard shipping 1,000, total 1,100) and checks that no promotion is active. The problem is the module-level dictionary `SHARED_STATE`: it is created once when pytest imports the file and is **shared by every test in the module**, and the first test changes it without restoring it.

This pattern is a simplified version of a real and common cause of flakiness: tests that share a module-level object, a class attribute, a singleton, a cache or a database, where one test leaves behind state that another test silently relies on.

### 10.3 Symptom: twelve shuffled runs

The file was run 12 times with seeds 1–12 (`python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 12`):

| Seed | Order | Result (before) |
|---|---|---|
| 1 | clean_promo → toggle | PASS |
| 2 | clean_promo → toggle | PASS |
| 3 | clean_promo → toggle | PASS |
| 4 | clean_promo → toggle | PASS |
| 5 | toggle → clean_promo | **FAIL** (`test_order_total_expects_clean_promo`) |
| 6 | clean_promo → toggle | PASS |
| 7 | toggle → clean_promo | **FAIL** (`test_order_total_expects_clean_promo`) |
| 8 | clean_promo → toggle | PASS |
| 9 | toggle → clean_promo | **FAIL** (`test_order_total_expects_clean_promo`) |
| 10 | clean_promo → toggle | PASS |
| 11 | toggle → clean_promo | **FAIL** (`test_order_total_expects_clean_promo`) |
| 12 | toggle → clean_promo | **FAIL** (`test_order_total_expects_clean_promo`) |

*Table 10.2 — Repeated runs of the flaky version: **7 of 12 passed, 5 failed** (`flaky_demo/results/demo_order_dependent.md`, Python 3.12.2, Windows 11).*

Without knowing the order, this looks exactly like a flaky test: the same code and the same tests passed in 7 runs and failed in 5. `test_toggle_promo_state` never failed (0/12); `test_order_total_expects_clean_promo` failed in 5/12 runs.

### 10.4 Diagnosis

The recorded orders make the cause visible, and four observations confirm it:

1. **The failure depends only on the order.** `test_order_total_expects_clean_promo` failed in all 5 runs in which `test_toggle_promo_state` ran first, and in none of the 7 runs in which it ran first itself. No other variable changed between the runs.
2. **The failure is reproducible.** Because each run uses a fixed seed, the failing orders can be repeated at will; a test that fails "randomly" but reproducibly for a given order is order-dependent, not random.
3. **The failing test passes on its own.** Run alone, `test_order_total_expects_clean_promo` passes (`1 passed`, `evidence/phaseC/flaky/before_alone_clean_promo.txt`). Its assertion on the total (1,100) is never the one that fails; the failing assertion is `SHARED_STATE["promo_active"] is False`.
4. **The file's own order always fails.** pytest's default order is the order in the file, which puts the toggle test first; run that way, the file fails (`1 failed, 1 passed`, `evidence/phaseC/flaky/before_file_order.txt`), and since no randomness is involved it fails in this order every time. The "flakiness" therefore appears only when the order varies, as it does under a randomising plugin, with parallel execution, or when a developer runs a single test.

**Root cause:** `test_toggle_promo_state` mutates module-level state and does not restore it; `test_order_total_expects_clean_promo` implicitly assumes that state is in its initial value. The test depends on its predecessor, which violates the requirement that each test set up everything it needs.

### 10.5 Repair

```python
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
```

*Listing 10.2 — `flaky_demo/after/demo_order_independent.py`.*

The two tests and their assertions are **unchanged**. The only addition is an `autouse` fixture that puts the shared state into its known initial value before every test (set-up) and again after every test (tear-down, after `yield`). Every test therefore starts from the same state, whatever ran before it.

Why this repair and not another:

| Alternative | Why it was rejected |
|---|---|
| Fix the order (e.g. run `clean_promo` first) | hides the dependency instead of removing it; it returns as soon as the order changes |
| Re-run failing tests automatically (retry plugins) | makes the build green without making the test correct, and also hides real intermittent defects |
| Delete or weaken the failing assertion | removes the check the test exists for |
| Make each test restore what it changed | works, but relies on every future test remembering to do it; the fixture enforces it in one place |

*Table 10.3 — Alternatives to the fixture-based repair.*

### 10.6 Verification

The repaired file was run with the **same 12 seeds**, i.e. in exactly the same 12 orders as before:

| Seed | Order | Before | After |
|---|---|---|---|
| 1, 2, 3, 4, 6, 8, 10 | clean_promo → toggle | PASS | PASS |
| 5, 7, 9, 11, 12 | toggle → clean_promo | **FAIL** | PASS |
| **Total** | | **7 / 12 passed** | **12 / 12 passed** |

*Table 10.4 — Before and after, same seeds (`flaky_demo/results/demo_order_dependent.md`, `demo_order_independent.md`; the after runs were made at 22:36:57 with the repaired file).*

The five orders that failed before now pass, and the seven that passed before still pass. Because the orders are identical, the change in the result can only come from the repair. Run in the file's own order the repaired file also passes (`2 passed`, `evidence/phaseC/flaky/after_file_order.txt`).

### 10.7 Order independence of the real suite

The same tool was then applied to the project's actual suite, to check that it does not contain a hidden dependency of the same kind:

| Check | Result | Evidence |
|---|---|---|
| All 115 tests, 10 runs in 10 random orders (seeds 101–110) | **10 / 10 passed** | `evidence/phaseC/isolation/final_suite_shuffle_10runs.md` |
| Each test file run on its own | 19, 18, 17, 59 and 2 passed (115) | `evidence/phaseC/isolation/alone_test_*.txt` |
| Linux CI runner, file order | 115 passed (run #43) | `evidence/phaseC/ci_runs/` |

*Table 10.5 — Order-independence checks of the final suite.*

This result is expected from the way the suite was written (Chapter 5): there is no shared `conftest.py`, every test creates its own `Bookstore` object through a per-file fixture or inside the test, and the pricing functions are pure and keep no state. No test can see another test's orders or stock. Ten random orders cannot prove independence for 115 tests, but together with this construction they give strong evidence for it.

### 10.8 Lessons

1. **A flaky test is often a deterministic test with a hidden input.** Here the hidden input was the order; recording the order of every run turned an apparently random failure into a reproducible one.
2. **Seeded shuffling is a cheap and effective detector.** Twelve runs were enough to expose the dependency 5 times.
3. **Repair the isolation, not the symptom.** Ordering, retries and weakened assertions would all have produced a green build while leaving the dependency in place. Resetting state in a fixture removes the dependency for every present and future test in the module.
