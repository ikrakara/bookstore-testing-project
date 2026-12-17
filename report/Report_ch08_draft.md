## 8. Mutation testing

Coverage (Chapter 7) shows which code the tests *execute*. Mutation testing asks the stronger question of whether the tests would *notice* if that code were wrong. A **mutant** is a copy of the program with one small, deliberate change, of the kind a developer could make by mistake. If at least one test fails on the mutant, the mutant is **killed**; if all tests still pass, it **survived**, and the change would have gone unnoticed.

### 8.1 Method

**Baseline.** All mutants were applied to the corrected code of tag `phaseB-fixed` (commit `09a8f45`). The round itself ran on a later commit of `main` (`f20ca97`); the commits in between added only documentation and evidence, and `git diff phaseB-fixed -- bookstore` is empty, so the code under test is identical. On this baseline both suites are green: the starter suite (2 tests) and the expanded suite (115 tests). Line numbers in this chapter refer to the corrected files.

**One mutant at a time.** The experiment was automated with `mutation/run_mutation.py` so that every mutant is handled in exactly the same way:

1. Check that `bookstore/` has no uncommitted changes; refuse to start otherwise, and refuse to start if either suite is red on the baseline.
2. Apply **one** change: the `original` text is replaced by the `mutated` text on the given line. The text must occur exactly once on that line, otherwise the mutant is reported as *not applied* instead of silently changing the wrong place.
3. Save the change as a unified diff (`mutation/diffs/<ID>.diff`) and check that the mutated module still imports.
4. Run the **starter** suite and the **expanded** suite, each with a 60-second limit, and record which tests failed (the *killing tests*) from pytest's JUnit XML report.
5. Restore the original bytes and verify again that `bookstore/` is clean.

No mutant was ever committed. After each round, `git diff --stat -- bookstore` printed nothing, confirming that the code under test was left unchanged.

**Classification.** For each suite a mutant is:

| Class | Meaning |
|---|---|
| killed | at least one test failed |
| survived | all tests passed |
| equivalent | survived **and** a written argument shows that no in-scope input can distinguish it from the original (`mutation/equivalent.json`); surviving alone never makes a mutant equivalent |
| invalid | the mutant does not import or run |
| timeout | the time limit was exceeded |

*Table 8.1 — Mutant classes.*

**Mutation score.**

    score = killed / (killed + non-equivalent survived) × 100

Equivalent, invalid and timed-out mutants are excluded from the denominator and reported separately. The score was calculated separately for the starter and the expanded suite **on the same set of mutants**, so the two numbers are directly comparable.

**Operator classes.** The brief asks for four kinds of change. Each mutant belongs to exactly one:

| Class | What changes | Example |
|---|---|---|
| relational | a comparison operator | `>=` → `>` |
| arithmetic | an arithmetic or assignment operator | `//` → `/`, `-=` → `+=` |
| boolean | a logical operator or a negation | `and` → `or`, `if x:` → `if not x:` |
| constant | a literal value | `return 15` → `return 16` |

*Table 8.2 — Operator classes.*

### 8.2 A pitfall found while building the runner

While the runner was being tested, a mutant that should clearly have been killed was reported as *survived*. The cause was Python's bytecode cache: the previous mutant had been written to the same file within the same second and with the same file size, so Python considered its cached `.pyc` file still valid and ran the **previous** mutant's code. The result was a silently wrong classification, with no error message. The runner therefore disables bytecode writing (`PYTHONDONTWRITEBYTECODE=1`) and deletes `bookstore/__pycache__` before every test run and after every restore. Anyone applying mutants by hand must do the same; otherwise the measured score can be wrong in either direction.

A short trial with a single mutant (M03, Section 8.3) was made on Windows before the real round, to confirm that the runner applies, tests and restores correctly in the team's environment. Its output files were deleted and are not part of the results.

### 8.3 The mutants

**`pricing.py`** (18 mutants, M01–M18):

| ID | Line | Operator | Original → mutated | Intention |
|---|---|---|---|---|
| M01 | 2 | relational | `subtotal < 0` → `subtotal <= 0` | zero becomes invalid (discount) |
| M02 | 2 | constant | `< 0` → `< -1` | −1 becomes valid (discount) |
| M03 | 4 | relational | `subtotal >= 10000` → `subtotal > 10000` | re-introduces defect D1 |
| M04 | 4 | constant | `10000` → `9999` | premium threshold moves down by one |
| M05 | 4 | boolean | `premium and` → `premium or` | 15 % without premium |
| M06 | 5 | constant | `return 15` → `return 16` | wrong high premium rate |
| M07 | 7 | constant | `return 10` → `return 0` | premium discount lost |
| M08 | 8 | boolean | `if coupon:` → `if not coupon:` | coupon logic inverted |
| M09 | 14 | relational | `subtotal < 0` → `subtotal <= 0` | zero becomes invalid (shipping) |
| M10 | 16 | relational | `subtotal >= 15000` → `subtotal > 15000` | free-shipping boundary excluded |
| M11 | 16 | constant | `15000` → `10000` | free shipping from 10,000 |
| M12 | 18 | boolean | `if premium:` → `if not premium:` | premium shipping inverted |
| M13 | 20 | boolean | `if express:` → `if not express:` | express shipping inverted |
| M14 | 21 | constant | `return 1500` → `return 1000` | express costs as much as standard |
| M15 | 26 | arithmetic | `// 100` → `/ 100` | discount no longer rounded down |
| M16 | 27 | arithmetic | `subtotal - discount` → `subtotal + discount` | discount added instead of subtracted |
| M17 | 8 | boolean | `if coupon:` → `if coupon or premium:` | premium also counts as coupon |
| M18 | 6 | boolean | `if premium:` → `if premium or subtotal < 0:` | negative subtotal counts as premium |

*Table 8.3a — Mutants of `pricing.py`.*

The list covers every decision and every returned constant of the module. It deliberately includes the two boundaries of the specification (10,000 and 15,000) in both directions, the rounding operator of the total, and two mutants (M17, M18) chosen to test the team's understanding of reachability; see Section 8.5.

**`orders.py`** (10 mutants, M19–M28, designed by Sema Nur Yağçı):

| ID | Line | Operator | Original → mutated | Intention |
|---|---|---|---|---|
| M19 | 12 | relational | `quantity <= 0` → `quantity < 0` | quantity 0 becomes valid |
| M20 | 12 | relational | `unit_price <= 0` → `unit_price < 0` | price 0 becomes valid |
| M21 | 14 | relational | `quantity > self.stock[sku]` → `quantity >= self.stock[sku]` | re-introduces defect D5 |
| M22 | 17 | arithmetic | `self.stock[sku] -= quantity` → `self.stock[sku] += quantity` | placing an order increases stock |
| M23 | 24 | relational | `order['status'] != 'PLACED'` → `order['status'] == 'PLACED'` | `ship` guard inverted |
| M24 | 30 | relational | `order['status'] != 'PLACED'` → `order['status'] == 'PLACED'` | `cancel` guard inverted (cf. defect D6) |
| M25 | 32 | arithmetic | `+= order['quantity']` → `-= order['quantity']` | cancelling removes stock instead of restoring it |
| M26 | 12 | boolean | `stock or quantity` → `stock and quantity` | unknown SKU accepted unless quantity is also invalid |
| M27 | 33 | constant | `'CANCELLED'` → `'SHIPPED'` | cancelled order gets the wrong state |
| M28 | 12 | relational | `quantity <= 0` → `quantity < 1` | same boundary written differently |

*Table 8.3b — Mutants of `orders.py`.*

| Class | `pricing.py` | `orders.py` | Total |
|---|---|---|---|
| relational | 4 | 6 | 10 |
| arithmetic | 2 | 2 | 4 |
| boolean | 6 | 1 | 7 |
| constant | 6 | 1 | 7 |
| **Total** | **18** | **10** | **28** |

*Table 8.4 — Mutants per operator class.*

### 8.4 Round 1 results

The round was run on `main` at `f20ca97` (`mutation/logs/round1_*`, console output also in `round1_run.txt`). Both suites were green on the baseline, all 28 mutants were applied, none was invalid or timed out, and `git diff --stat -- bookstore` was empty afterwards.

| ID | Operator | Starter | Expanded | Number of killing tests (expanded) | Typical killing tests (design item) |
|---|---|---|---|---|---|
| M01 | relational | survived | killed | 3 | `test_zero_subtotal_is_valid`, EV-1, EV-2 (BV-P2: subtotal = 0) |
| M02 | constant | survived | killed | 3 | negative-subtotal cases with −1 for `discount_rate` (BV-P1) |
| M03 | relational | survived | killed | **1** | `premium_discount_boundaries[10000_fifteen_inclusive]` (BV-P5) |
| M04 | constant | survived | killed | 2 | `[9999_ten]` (BV-P4), EV-3 |
| M05 | boolean | survived | killed | 16 | premium boundary cases, discount table, EV-O2, EV-O4 |
| M06 | constant | survived | killed | 10 | 10,000 / 10,001 / 12,000 cases, discount-table rules D1, D2, D5, D6 … |
| M07 | constant | survived | killed | 8 | premium cases below 10,000 (BV-P3, BV-P4), EV-O2 |
| M08 | boolean | survived | killed | 18 | every order without coupon (inventory, lifecycle, EV) |
| M09 | relational | survived | killed | 3 | `test_zero_subtotal_is_valid`, EV-1, EV-2 |
| M10 | relational | survived | killed | 6 | the three 15,000 cases (BV-P8, BV-P11), EV-7, EV-O4 |
| M11 | constant | survived | killed | 8 | the three 14,999 cases (BV-P7, BV-P11), EV-4, EV-5 … |
| M12 | boolean | **killed** | killed | 23 | every non-premium order; starter: `test_standard_shipping` |
| M13 | boolean | **killed** | killed | 13 | every non-express order; starter: `test_standard_shipping` |
| M14 | constant | survived | killed | 3 | `[14999_express]`, rule S7, EV-9 |
| M15 | arithmetic | survived | killed | 5 | floor-sensitive totals EV-3, EV-4, EV-5, EV-6, EV-10 |
| M16 | arithmetic | survived | killed | 10 | every expected total with a non-zero discount |
| M17 | boolean | survived | survived | 0 | — |
| M18 | boolean | survived | survived | 0 | — |
| M19 | relational | survived | killed | 2 | quantity = 0 (BV-O7) |
| M20 | relational | survived | killed | 2 | unit price = 0 (BV-O10) |
| M21 | relational | survived | killed | **2** | quantity = stock: 1 of 1, 5 of 5 (BV-O2, BV-O4) |
| M22 | arithmetic | **killed** | killed | 13 | every check of stock after `place`; starter: `test_order_reduces_stock` |
| M23 | relational | survived | killed | 12 | state cells of `ship` (ST-05, ST-08, ST-11), sequences |
| M24 | relational | survived | killed | 13 | state cells of `cancel` (ST-06, ST-09, ST-12), sequences |
| M25 | arithmetic | survived | killed | 3 | ST-06, SQ-1, SQ-4 (stock after cancel) |
| M26 | boolean | survived | killed | 4 | unknown SKU with valid quantity (EP-O4), quantity 0 |
| M27 | constant | survived | killed | 3 | ST-06, SQ-1, SQ-4 (status after cancel) |
| M28 | relational | survived | survived | 0 | — |

*Table 8.5 — Round 1, per mutant. The complete list of killing tests for every mutant is in `mutation/logs/round1_summary.md` and `round1_results.csv` (Appendix B).*

| Suite | Killed | Survived | Equivalent | Invalid | Timeout | Score |
|---|---|---|---|---|---|---|
| starter | 3 | 25 | 0 | 0 | 0 | 3 / (3 + 25) = **10.7 %** |
| expanded | 25 | 3 | 0 | 0 | 0 | 25 / (25 + 3) = **89.3 %** |

*Table 8.6 — Mutation scores, round 1 (`equivalent.json` still empty, so every survivor counts against the score).*

| Operator class | Mutants | Killed by starter | Killed by expanded |
|---|---|---|---|
| relational | 10 | 0 | 9 |
| arithmetic | 4 | 1 | 4 |
| boolean | 7 | 2 | 5 |
| constant | 7 | 0 | 7 |
| **Total** | **28** | **3** | **25** |

*Table 8.7 — Round 1 by operator class.*

**The starter suite.** Its two tests call `shipping_fee(5000, False, False)` once and place one order of 2 out of 5. They kill exactly the three mutants that change one of these two paths: M12 and M13 invert the premium and express decisions, so the standard fee of 1,000 becomes 500 or 1,500 and `test_standard_shipping` fails; M22 adds instead of subtracting the quantity, and `test_order_reduces_stock` fails. Every other mutant changes behaviour that these two calls never observe, including all ten relational mutants: the starter tests contain no value near any boundary.

**The expanded suite.** Every killed mutant was killed by tests derived from a specific design technique:

- **Boundary value analysis** killed all boundary mutants, and it did so with the on-point values. M03 (10,000) was killed by **one** test only, and M21 (quantity = stock) by two; both mutants re-introduce the original defects D1 and D5. M01 and M09 were killed only by subtotal = 0, M19 and M20 only by quantity and price = 0, and M02 only by −1: the −500 cases still raise an exception under `< -1` and cannot tell the difference. A boundary test one step away from the boundary would not have killed any of these mutants.
- **Decision tables** killed the Boolean mutants of the discount and shipping logic (M05, M08) and the returned constants (M06, M07, M14), because the complete tables test every combination of conditions, including the "no flag" and "all flags" rules.
- **The expected-value table** killed the arithmetic mutants of `order_total`: M15 (`//` → `/`) only by the floor-sensitive totals (EV-3 … EV-6, EV-10), which were designed precisely so that the discount is not a whole number.
- **The state-transition table and sequences** killed the guards and effects of `ship` and `cancel` (M23, M24, M25, M27). M25 and M27 are killed only by tests that check the stock *and* the status after a successful cancel (ST-06, SQ-1, SQ-4).

The number of killing tests in Table 8.5 is also a measure of how *robust* the detection is. Mutants killed by many tests (M08, M12) change behaviour that almost every test observes. Mutants killed by one or two tests (M03, M21, M19, M20) are detected only because a specific boundary was designed into the suite. These are exactly the places where the original defects were.

### 8.5 Survivors and equivalence

Two of the pricing mutants were expected to survive *any* test suite, and the reasons were written down before the round was run.

**M17 — `if coupon:` → `if coupon or premium:` (line 8).** Line 8 is reached only when both earlier `if` statements were false. The first one returns for premium customers with a subtotal of at least 10,000 (line 4), the second for every other premium customer (line 6). Hence, whenever line 8 executes, `premium` is `False`, and `coupon or premium` has the same value as `coupon`. No input, in scope or not, can make the two versions return different results. M17 is **equivalent**.

**M18 — `if premium:` → `if premium or subtotal < 0:` (line 6).** Line 6 is reached only if line 2 did not raise, i.e. only when `subtotal >= 0`. Then `subtotal < 0` is always `False`, and `premium or subtotal < 0` equals `premium`. M18 is **equivalent**.

Both arguments are recorded in `mutation/equivalent.json`, which the runner reads to classify the two survivors.

Round 1 confirmed the prediction: M17 and M18 were the only pricing mutants that survived the expanded suite.

**M28 — `quantity <= 0` → `quantity < 1` (`orders.py` line 12).** Under the scope rule of `docs/requirements.md`, `quantity` is an integer; other types are out of scope. Over the integers the two conditions select exactly the same values: both are true for …, −2, −1, 0 and both are false for 1, 2, …. Every in-scope call therefore takes the same branch with the original and with the mutant, and M28 is **equivalent**. The argument depends on the scope rule: with a non-integer quantity such as 0.5 the two versions would differ (`0.5 <= 0` is false, `0.5 < 1` is true), but such inputs are outside the specified domain and are deliberately not tested (Section 1.3).

No other mutant survived the expanded suite.

**Why equivalent mutants matter.** An equivalent mutant cannot be killed, so leaving it in the denominator would cap the score below 100 % for reasons that have nothing to do with test quality. On the other hand, declaring a mutant equivalent without a proof would inflate the score. For this reason the runner only accepts an equivalence that comes with a written justification.

### 8.6 Round 2

After round 1, the three survivors M17, M18 and M28 had been argued equivalent, and **no non-equivalent survivor remained**. A targeted test was therefore not needed: a test that kills a mutant must observe a difference in behaviour, and for an equivalent mutant there is none within the specified domain.

Round 2 was nevertheless run, with the same 28 mutants and the same suites, after the three arguments had been recorded in `mutation/equivalent.json` (`mutation/logs/round2_*`, baseline commit `a1782ef`; `bookstore/` identical to `phaseB-fixed`). Its purpose was to confirm that the classification is reproducible and that the runner applies the equivalence file correctly.

| Suite | Killed | Survived | Equivalent | Invalid | Timeout | Score |
|---|---|---|---|---|---|---|
| starter | 3 | 22 | 3 | 0 | 0 | 3 / (3 + 22) = **12.0 %** |
| expanded | 25 | 0 | 3 | 0 | 0 | 25 / (25 + 0) = **100.0 %** |

*Table 8.8 — Mutation scores, round 2 (final).*

Every mutant received the same killed/survived result as in round 1; only the three survivors changed class from *survived* to *equivalent*. The starter score rises from 10.7 % to 12.0 % and the expanded score from 89.3 % to 100 % **only because the denominator no longer contains mutants that no test could ever kill**, not because any test changed. The 22 non-equivalent mutants that still survive the starter suite are the real measure of its weakness.

**A mistake that the procedure caught.** Round 2 was first started before the pull request with the M28 argument had been merged. The runner therefore saw only two equivalence entries and reported M28 as *survived* (expanded score 25/26 = 96.2 %). Because the runner prints the baseline commit and the full classification, the discrepancy was obvious; the output was discarded (it had not been committed), the pull request was merged, and the round was repeated. The table above is from the repeated run.

### 8.7 Coverage versus mutation score

| Suite | Statement coverage | Branch coverage | Mutation score |
|---|---|---|---|
| starter | 60.0 % | 42.3 % | 12.0 % |
| expanded | 100.0 % | 100.0 % | 100.0 % |

*Table 8.9 — The two measures side by side, on the corrected code (mutation scores from round 2).*

1. **The two measures disagree because they measure different things.** Coverage counts lines and branch outcomes that were executed; the mutation score counts changes that some assertion detected. A line can be executed by a test whose assertions never depend on its result. In that case coverage counts it, but a mutant of it survives.
2. **100 % coverage is necessary for a high mutation score, but not sufficient.** A mutant on a line that is never executed can never be killed, so the starter suite's low coverage bounds its mutation score. Conversely, the expanded suite already had 100 % coverage on the *original* code, where it still contained three real defects (Section 7.5).
3. **Boundary mutants are the clearest example.** M03 (`>=` → `>` at 10,000) is executed by every premium test, and every branch outcome around it is covered by 5,000 and 12,000. It is killed only by the test that uses exactly 10,000. The CI experiment in Section 9.4 applied exactly this change and showed the same thing in the pipeline: one failing test, coverage unchanged at 100 %.
4. **Mutation testing has costs.** Each mutant requires two full test runs, and deciding equivalence requires reasoning about reachability that no tool did for us. With 28 mutants the round (56 suite runs plus the two baseline runs) took less than a minute on a laptop (started 22:38:02 according to `round1_console.txt`). That is negligible for a module of this size, but the cost grows with the product of mutants and tests.
