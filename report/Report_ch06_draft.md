<!--
DRAFT — Chapter 6 (defect discovery, reproduction and correction).
Sources: evidence/phaseB/10_expanded_vs_original.txt, evidence/phaseB/failure_analysis.md, docs/defects/D1.md, D5.md, D6.md, evidence/phaseB/pricing|orders/after_fix_*.txt.
-->

## 6. Defect discovery, reproduction and correction (Phase B)

### 6.1 Procedure

The brief requires the expanded tests to be run against the original implementation, and every failure to be recorded, *before* any defect is fixed. The team followed this order strictly:

1. **Record.** On `main` at tag `phaseA-complete`, `git diff v0-original -- bookstore tests/test_starter.py` was empty, so the code under test was still the unmodified original. The full suite was run once with verbose output and a JUnit XML report, and once with coverage. Both runs were committed before anyone touched `bookstore/` (commit `e45a316`).
2. **Analyse.** The failing tests were grouped by root cause into defects (`evidence/phaseB/failure_analysis.md`). Only at this step was the source code opened, to locate each cause.
3. **Document.** Each defect received a card in `docs/defects/` with the requirement, the reproducing tests, expected and actual results, root cause, correction and severity.
4. **Correct.** Each defect was corrected in its own commit, by the owner of the module, with a one-line change. Each fix commit is tagged `fix-Dn`. After every fix the full suite was run and the output saved.

Tests were never changed to make them pass: no expected value was edited, and no assertion was weakened or skipped.

### 6.2 Failures on the original code

| Run | Result | Statement coverage | Branch coverage |
|---|---|---|---|
| Expanded suite on original code (`10_expanded_vs_original.txt`, `11_expanded_vs_original_cov.txt`) | **6 failed, 109 passed** (115) | 50 / 50 = 100 % | 26 / 26 = 100 % |

*Table 6.1 — Expanded suite against the original implementation.*

| # | Failing test | Requirement | Expected | Actual |
|---|---|---|---|---|
| F1 | `test_premium_discount_boundaries[10000_fifteen_inclusive]` | PR-03 | 15 | 10 |
| F2 | `test_place_exact_stock_of_one_accepted` | ORD-05 | accepted, stock → 0 | `ValueError: insufficient stock` |
| F3 | `test_place_up_to_available_stock_is_accepted[stock5_qty5_exact]` | ORD-05 | accepted, stock → 0 | `ValueError: insufficient stock` |
| F4 | `test_st09_cancel_from_shipped_rejected` | LC-01, LC-04 | ValueError | no exception |
| F5 | `test_sq2_place_ship_cancel_rejected` | LC-02, LC-04 | ValueError | no exception |
| F6 | `test_invalid_call_raises_specified_exception[cancel_shipped]` | LC-01, LC-04 | ValueError | no exception |

*Table 6.2 — The six failing test cases.*

Two observations matter for the later chapters:

- **Every line and every branch outcome was executed, yet six tests failed.** Full coverage did not mean the code was correct; Chapter 7 returns to this point.
- **The starter suite passed on the same code.** Its two tests reach none of the faulty cases (Section 6.6).

### 6.3 From failures to defects

Six failing tests do not mean six defects. Failures were grouped by root cause: several tests failing for the same reason count as one defect.

| Defect | Failing tests | Root cause | Module / owner |
|---|---|---|---|
| **D1** | F1 | Premium threshold uses `>` instead of `>=` | `pricing.py` / İkranur |
| **D5** | F2, F3 | Stock check rejects `quantity >= stock` instead of `quantity > stock` | `orders.py` / Sema |
| **D6** | F4, F5, F6 | `cancel` blocks only CANCELLED, not SHIPPED | `orders.py` / Sema |

*Table 6.3 — Grouping of failures into defects. Defect numbers follow the team's reservation (D1–D4 pricing, D5–D9 orders); D2–D4 and D7–D9 were not needed.*

### 6.4 Defect reports

#### D1 — Premium discount not applied at exactly 10,000 cents

| Field | Value |
|---|---|
| Requirement | PR-03 — premium customer, subtotal **at least** 10,000 cents: 15 % |
| Location | `bookstore/pricing.py`, line 4 |
| Reproducing test | `test_premium_discount_boundaries[10000_fifteen_inclusive]` (BV-P5) |
| Input / expected / actual | `discount_rate(10000, True, False)` → expected 15, actual 10 |
| Root cause | `premium and subtotal > 10000`; "at least" means `>=` |
| Correction | `>` → `>=` |
| Severity | Medium — every premium order of exactly 100.00 is overcharged by 5 % (500 cents) |

Effect on the order total: `order_total(10000, True, False, False)` should be 10,000 − 1,500 + 500 = 9,000; the original code returns 9,500.

#### D5 — Ordering exactly the available stock is rejected

| Field | Value |
|---|---|
| Requirement | ORD-05 — ordering exactly the available stock is allowed |
| Location | `bookstore/orders.py`, line 14 |
| Reproducing tests | `test_place_exact_stock_of_one_accepted` (BV-O2), `…[stock5_qty5_exact]` (BV-O4) |
| Input / expected / actual | stock 1, quantity 1 (and stock 5, quantity 5) → expected accepted, stock 0; actual `ValueError: insufficient stock` |
| Root cause | `if quantity >= self.stock[sku]:` treats quantity = stock as insufficient |
| Correction | `>=` → `>` |
| Severity | High — the last units of every SKU can never be sold; a SKU with stock 1 cannot be ordered at all |

#### D6 — A SHIPPED order can be cancelled and its stock is restored

| Field | Value |
|---|---|
| Requirement | LC-01 (only PLACED can be cancelled), LC-04 (terminal states, no change on invalid transition) |
| Location | `bookstore/orders.py`, line 30 |
| Reproducing tests | `test_st09_cancel_from_shipped_rejected` (ST-09), `test_sq2_place_ship_cancel_rejected` (SQ-2), `…[cancel_shipped]` |
| Input / expected / actual | place 2 of 5 → ship → cancel: expected ValueError, stock stays 3, status SHIPPED; actual: no exception, status CANCELLED, stock back to 5 |
| Root cause | `if order['status'] == 'CANCELLED':` blocks only one of the two terminal states |
| Correction | `== 'CANCELLED'` → `!= 'PLACED'` |
| Severity | High — a terminal state can be left and inventory is corrupted: shipped goods become available again |

The complete cards, with detection notes, are in Appendix C and `docs/defects/`.

### 6.5 Corrections and their history

| Step | Commit / tag | Change | Suite result after the step | Evidence |
|---|---|---|---|---|
| Original code | `phaseA-complete` | — | 6 failed, 109 passed | `evidence/phaseB/10_expanded_vs_original.txt` |
| Fix D1 | `30b8bff` / `fix-D1` | `pricing.py` line 4: `>` → `>=` | 5 failed, 110 passed | `evidence/phaseB/pricing/after_fix_D1.txt` |
| Fix D5 | `620b2ba` / `fix-D5` | `orders.py` line 14: `>=` → `>` | 3 failed, 112 passed | `evidence/phaseB/orders/after_fix_D5.txt` |
| Fix D6 | `e45d298` / `fix-D6` | `orders.py` line 30: `== 'CANCELLED'` → `!= 'PLACED'` | 115 passed | `evidence/phaseB/orders/after_fix_D6.txt` |

*Table 6.4 — Correction history. Each fix commit contains exactly the one-line code change, the defect card and the evidence of the run after the fix.*

Two properties of this history are worth stating explicitly:

- **Each fix turned exactly its own reproducing tests from red to green, and no test from green to red.** After D1 the number of failures dropped from 6 to 5, and the remaining five were precisely the orders tests of D5 and D6. This shows both that the fixes have no side effects and that the defects are independent of each other.
- **The original code remains accessible.** Tag `v0-original` points to the unmodified starter; `git diff v0-original -- bookstore` shows exactly the three corrected lines (Listing 6.1, saved as `evidence/phaseB/21_diff_vs_original.txt`). The two orders fixes were merged into `main` by pull request #4 (merge commit `19794a9`).

```diff
diff --git a/bookstore/orders.py b/bookstore/orders.py
@@ -11,7 +11,7 @@ class Bookstore:
             raise ValueError('duplicate order')
         if sku not in self.stock or quantity <= 0 or unit_price <= 0:
             raise ValueError('invalid order')
-        if quantity >= self.stock[sku]:
+        if quantity > self.stock[sku]:
             raise ValueError('insufficient stock')
@@ -27,7 +27,7 @@ class Bookstore:
     def cancel(self, order_id):
         order = self.orders[order_id]
-        if order['status'] == 'CANCELLED':
+        if order['status'] != 'PLACED':
             raise ValueError('invalid transition')
diff --git a/bookstore/pricing.py b/bookstore/pricing.py
@@ -1,7 +1,7 @@
 def discount_rate(subtotal, premium, coupon):
     if subtotal < 0:
         raise ValueError('negative subtotal')
-    if premium and subtotal > 10000:
+    if premium and subtotal >= 10000:
         return 15
```

*Listing 6.1 — `git diff v0-original -- bookstore` on the final code (shortened context; full output in the evidence file). After the three fixes the complete suite reports 115 passed (`evidence/phaseB/20_corrected_full_suite.txt`).*

### 6.6 Which tests found the defects — and which could not

| Defect | Found by | Neighbouring tests that passed on the defective code | Why the starter suite missed it |
|---|---|---|---|
| D1 | BVA, on-boundary value 10,000 (BV-P5) | 9,999 and 10,001 (BV-P4, BV-P6), all 8 discount-table rules (12,000 / 5,000), EV-4, EV-5 | never calls `discount_rate` with `premium=True` |
| D5 | BVA, quantity = stock (BV-O2, BV-O4) | quantity 4 of 5 (BV-O3), 6 of 5 (BV-O5), every lifecycle test (2 of 5) | orders 2 of 5 |
| D6 | State-transition table, cell SHIPPED × cancel (ST-09) and sequence SQ-2 | CANCELLED × cancel (ST-12), SHIPPED × ship (ST-08), double cancel (SQ-1) | never calls `ship` or `cancel` |

*Table 6.5 — Detection of each defect.*

The pattern is the same for all three defects: each lives at a single point of the input or state space, at a boundary or in one specific cell of a table. Tests one step away from that point pass. Systematic design techniques are what put a test exactly on that point: BVA tests *on* the boundary, not just near it, and the complete state × event table tests every cell, not only the obvious "cancel twice". Equivalence partitioning with mid-range representatives would have missed all three.

### 6.7 Defects not found

No test failed for any other reason, and no requirement was found to be violated outside these three defects. This does not prove that the corrected code is free of defects: it shows that no defect remains that the designed tests can reveal. The mutation experiment in Chapter 8 measures how strong those tests are.
