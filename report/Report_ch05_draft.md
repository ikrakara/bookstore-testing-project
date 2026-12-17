<!--
DRAFT — Chapter 5 (test implementation and traceability).
Numbers from evidence/phaseA/collect_only.txt and evidence/phaseA/traceability_matrix.md (regenerate the matrix with the updated tools/traceability.py before submission).
-->

## 5. Test implementation and traceability

### 5.1 Structure of the expanded suite

The expanded suite consists of four new test files next to the unchanged starter file. Each file has one owner (Section 2.2) and covers one area of the requirements.

| File | Owner | Test functions | Collected cases | Focus |
|---|---|---|---|---|
| `tests/test_pricing.py` | İkranur | 8 | 59 | EP, BVA, both decision tables (all 8 + 8 complete rules), expected values for `order_total` |
| `tests/test_error_messages.py` | İkranur | 1 | 19 | exception-type contract of the whole public API |
| `tests/test_inventory.py` | Sema | 12 | 18 | `place()` validation, stock changes, stored total, PLACED status |
| `tests/test_lifecycle.py` | Sema | 17 | 17 | all 12 state × event cells and 5 multi-step sequences |
| `tests/test_starter.py` | supplied (unchanged) | 2 | 2 | one shipping value, one stock decrease |
| **Total** | | **40** | **115** | |

*Table 5.1 — Test files (`evidence/phaseA/collect_only.txt`: "115 tests collected").*

The suite grew from 2 to 115 test cases. The numbers alone say little; what matters is that every case was derived from a design item and every design item from a requirement (Section 5.3).

### 5.2 Conventions

All four new files follow the same rules. These rules make the tests meaningful as an oracle check and independent of each other.

**1. Every test is linked to requirements and design items.** Two pytest markers are mandatory:

```python
@pytest.mark.req("PR-03", "PR-04")                      # requirement IDs (docs/requirements.md)
@pytest.mark.design("EP-P2", "EP-P3", "EP-P5",
                    "BV-P3", "BV-P4", "BV-P5", "BV-P6")  # design items (docs/design_pricing.md)
@pytest.mark.parametrize(
    "subtotal, expected_rate",
    [(1, 10), (5000, 10), (9999, 10), (10000, 15), (10001, 15), (12000, 15)],
    ids=["1_ten", "5000_ten", "9999_ten", "10000_fifteen_inclusive", "10001_fifteen", "12000_fifteen"],
)
def test_premium_discount_boundaries(subtotal, expected_rate):
    assert discount_rate(subtotal, T, F) == expected_rate
```

*Listing 5.1 — A boundary-value test (`tests/test_pricing.py`). The case `10000_fifteen_inclusive` is the one that detected defect D1.*

`pytest.ini` registers both markers and enables `--strict-markers`, so a misspelt marker name is an error rather than a silently ignored decorator.

**2. Expected values are literals derived from the requirements.** The system under test is never used to compute its own expectation. The expected total in Listing 5.2 is the hand-calculated value from Table 4.8 (EV-3: 9,999 − ⌊999.9⌋ + 500 = 9,500), not a second call to `order_total`. If the implementation were wrong, a test that recomputed its expectation with the same implementation would reproduce the error and pass.

```python
@pytest.mark.parametrize("subtotal, premium, coupon, express, expected_total", [
    ...
    (9999, T, F, F, 9500),    # EV-3  discount 999.9 -> 999
    (15000, T, F, F, 12750),  # EV-7  shipping 0 from ORIGINAL subtotal
    ...
])
def test_order_total_expected_values(subtotal, premium, coupon, express, expected_total):
    assert order_total(subtotal, premium, coupon, express) == expected_total
```

*Listing 5.2 — Literal expectations with the design ID and the reason in a comment (`tests/test_pricing.py`, excerpt).*

**3. Errors are checked by type, then the absence of side effects is checked.** `pytest.raises` asserts the exception class named in the requirements (ValueError or KeyError). The message text is not asserted, because the brief does not specify it. For every failing operation on a `Bookstore`, the test takes a snapshot of the complete state before the call and compares it afterwards. The snapshot covers stock, the order dictionary and every order's fields, including `status`:

```python
def snapshot(store):
    return dict(store.stock), copy.deepcopy(store.orders)

@pytest.mark.req("LC-01", "LC-04")
@pytest.mark.design("ST-09")
def test_st09_cancel_from_shipped_rejected(shop):
    shop.place("O1", "A", 2, 1000)
    shop.ship("O1")
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert snapshot(shop) == before
```

*Listing 5.3 — State-transition test for an invalid cell (`tests/test_lifecycle.py`). This test detected defect D6.*

This separates two requirements that are easy to conflate: that an invalid operation raises the specified exception, and that it changes nothing (ORD-06, LC-04). An implementation that raises the right exception *after* modifying stock would pass the first check and fail the second.

**4. Every test uses fresh objects.** Each file defines its own fixture that returns a new `Bookstore` for every test. There is deliberately no shared `conftest.py` and no module-level state, so the result of a test cannot depend on which tests ran before it. (Chapter 10 demonstrates what goes wrong when this rule is broken, and the final suite is checked in shuffled order in Section 10.5.)

**5. One concern per test, readable identifiers.** Parametrized cases carry explicit `ids` (`stock5_qty5_exact`, `EV7_orig_subtotal_premium`, `cancel_shipped`), so a failure report names the design case without the reader having to open the code.

**6. No skipped, expected-to-fail or weakened tests.** Tests that failed on the original code were left failing until the defect was fixed (Chapter 6). No `xfail`, `skip` or relaxed assertion was used at any point.

**7. Only in-scope inputs.** In line with Section 1.3, no test passes values of types outside the brief's scope.

### 5.3 The exception-type contract

`tests/test_error_messages.py` checks one property across the whole public API: every in-scope invalid call raises *exactly* the exception class the requirements name. Every case gets a fresh shop prepared to the required state (`fresh_shop`, `placed`, `shipped`, `cancelled`):

| Call | Cases | Expected class |
|---|---|---|
| negative subtotal in `discount_rate`, `shipping_fee`, `order_total` | 3 | ValueError |
| `place` with duplicate ID, unknown SKU, quantity 0 / −1, price 0 / −1, stock 0, quantity > stock | 8 | ValueError |
| `ship` / `cancel` with an unknown order ID | 2 | KeyError |
| `place` with an existing ID after ship / after cancel | 2 | ValueError |
| `ship` / `cancel` from SHIPPED; `ship` / `cancel` from CANCELLED | 4 | ValueError |

*Table 5.2 — Cases of the exception-type contract (19).*

The assertion `type(info.value) is expected` additionally rejects subclasses and unrelated errors. A `KeyError` where a `ValueError` is required, or an `IndexError` caused by a bug, would fail the test.

### 5.4 Traceability

Traceability was not maintained by hand. `tools/traceability.py` reads the two markers from every test function, without executing any test, and cross-checks them against `docs/requirements.md` and every ID-labelled table row in `docs/design_*.md`. It produces the matrix in `evidence/phaseA/traceability_matrix.md` (full version in Appendix B). It also lists every gap: an unknown ID in a marker, a test without markers, a requirement without a test, or a design item without a test. The script exits with an error code if any gap exists.

**Requirements.** All 28 requirements are verified by at least one test function:

| Requirement group | Requirements | Test functions per requirement (min–max) |
|---|---|---|
| Pricing / discount (PR-01…PR-07) | 7 | 1–2 |
| Shipping (SH-01…SH-04) | 4 | 2–3 |
| Order total (TOT-01…TOT-03) | 3 | 2–3 |
| Order creation (ORD-01…ORD-09) | 9 | 2–10 |
| Lifecycle (LC-01…LC-05) | 5 | 3–10 |

*Table 5.3 — Requirement coverage by test functions (from the matrix; per-requirement counts in Appendix B).*

The counts are test *functions*; a parametrized function contributes several cases. For example, PR-03 is verified by two functions that together run 14 cases.

**Design items.** All 102 design items are implemented by at least one test:

| Type | Items | Source |
|---|---|---|
| Equivalence classes (EP-) | 21 | EP-P1…P10, EP-O1…O11 |
| Boundary values (BV-) | 22 | BV-P1…P11, BV-O1…O11 |
| Decision-table rules (DT-) | 26 | DT-D0…D8, DT-DR1…DR4, DT-S0…S8, DT-SR1…SR4 |
| Expected-value rows (EV-) | 16 | EV-1…EV-12, EV-O1…EV-O4 |
| State-transition cells (ST-) | 12 | ST-01…ST-12 |
| Sequences (SQ-) | 5 | SQ-1…SQ-5 |
| **Total** | **102** | |

*Table 5.4 — Design items implemented by tests.*

**Gaps found by the tool.** The generator was more than a reporting step; it found real problems before the merge:

1. When the two branches were first combined, the matrix reported nine design IDs used in tests (SQ-1…SQ-5, EV-O1…EV-O4) that did not exist in `docs/design_orders.md`. The tests were correct, but the design document lacked the sequence and expected-total tables. The tables were added, with the hand calculations, before the merge.
2. The tool itself crashed on the orders test files: they had been saved on Windows as UTF-8 *with* a byte-order mark, which pytest accepts but Python's `ast` parser did not. The tool was changed to read files as `utf-8-sig` (commit `abd08fd`, `evidence/troubleshooting.md`).
3. The case count in the first matrix (commit `f9ed04e`) disagreed with pytest (97 vs 115), because the 19 cases of the exception contract are built at run time and cannot be counted without executing the module. The tool now marks such functions as "dynamic", and the authoritative number is taken from `collect_only.txt`.

After these corrections the final matrix lists **no gaps**.

### 5.5 Evidence that the tests check what they claim

Three observations from the later phases support the validity of the tests:

- **They fail where the requirements and the code disagree, and only there.** Against the original code exactly 6 of 115 cases failed (Chapter 6), each on a boundary or a state-transition cell that the design had singled out (subtotal = 10,000; quantity = stock; cancel after ship). No test failed for a reason unrelated to a defect.
- **They pass after the minimal corrections.** Each defect was fixed by a one-line change, and the reproducing tests turned green without any change to a test (Chapter 6).
- **They detect injected faults.** In the mutation experiment the expanded suite killed all 25 non-equivalent mutants (100 %), compared with 3 of 25 (12.0 %) for the starter suite (Chapter 8).

The tests also do not depend on the platform or on their order: the final suite gives the same result (115 passed) on Windows (Python 3.12.10) and on the Linux CI runner (Python 3.12.16), in ten random orders, and with each file run on its own (Chapters 9 and 10).
