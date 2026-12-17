<!--
DRAFT — Chapter 8 (mutation testing).
Written before round 1 was run: method, mutant catalogue (pricing), equivalence analysis prepared in advance.
To fill from mutation/logs/round1_summary.md and round2_summary.md: every [[...]].
The orders catalogue (Table 8.3) is filled once Sema's final mutants_orders.json is merged.
-->

## 8. Mutation testing

Coverage (Chapter 7) shows which code the tests *execute*. Mutation testing asks the stronger question of whether the tests would *notice* if that code were wrong. A **mutant** is a copy of the program with one small, deliberate change, of the kind a developer could make by mistake. If at least one test fails on the mutant, the mutant is **killed**; if all tests still pass, it **survived**, and the change would have gone unnoticed.

### 8.1 Method

**Baseline.** All mutants were applied to the corrected code of tag `phaseB-fixed` (commit `09a8f45`). The round itself ran on a later commit of `main` ([[hash from round1_baseline.txt]]); the commits in between added only documentation and evidence, and `git diff phaseB-fixed -- bookstore` is empty, so the code under test is identical. On this baseline both suites are green: the starter suite (2 tests) and the expanded suite (115 tests). Line numbers in this chapter refer to the corrected files.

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

**`orders.py`** ([[n]] mutants, M19–[[M..]]):

[[Table 8.3b — filled from the final mutation/mutants_orders.json: ID, line, operator, original → mutated, intention.]]

| Class | `pricing.py` | `orders.py` | Total |
|---|---|---|---|
| relational | 4 | [[ ]] | [[ ]] |
| arithmetic | 2 | [[ ]] | [[ ]] |
| boolean | 6 | [[ ]] | [[ ]] |
| constant | 6 | [[ ]] | [[ ]] |
| **Total** | **18** | [[ ]] | [[ ]] |

*Table 8.4 — Mutants per operator class.*

### 8.4 Round 1 results

[[Table 8.5 — per-mutant results copied from mutation/logs/round1_summary.md: ID · file:line · operator · original → mutated · starter result · starter killers · expanded result · expanded killers · final classification.]]

| Suite | Killed | Survived | Equivalent | Invalid | Timeout | Score |
|---|---|---|---|---|---|---|
| starter | [[ ]] | [[ ]] | [[ ]] | [[ ]] | [[ ]] | [[k / (k + s)]] = [[ ]] % |
| expanded | [[ ]] | [[ ]] | [[ ]] | [[ ]] | [[ ]] | [[k / (k + s)]] = [[ ]] % |

*Table 8.6 — Mutation scores, round 1.*

[[Interpretation paragraph: how many mutants the starter suite killed and why (it calls shipping_fee once with standard inputs and place once), what the expanded suite adds; which design techniques produced the killing tests (BVA kills the boundary mutants M01–M04, M09–M11, M21…; the decision tables kill the boolean mutants; EV tests kill M15/M16; the state-transition table kills M23/M24…).]]

### 8.5 Survivors and equivalence

Two of the pricing mutants were expected to survive *any* test suite, and the reasons were written down before the round was run.

**M17 — `if coupon:` → `if coupon or premium:` (line 8).** Line 8 is reached only when both earlier `if` statements were false. The first one returns for premium customers with a subtotal of at least 10,000 (line 4), the second for every other premium customer (line 6). Hence, whenever line 8 executes, `premium` is `False`, and `coupon or premium` has the same value as `coupon`. No input, in scope or not, can make the two versions return different results. M17 is **equivalent**.

**M18 — `if premium:` → `if premium or subtotal < 0:` (line 6).** Line 6 is reached only if line 2 did not raise, i.e. only when `subtotal >= 0`. Then `subtotal < 0` is always `False`, and `premium or subtotal < 0` equals `premium`. M18 is **equivalent**.

Both arguments are recorded in `mutation/equivalent.json`, which the runner reads to classify the two survivors.

[[If round 1 shows these two (and only these) surviving in the expanded suite: "Round 1 confirmed the prediction: M17 and M18 were the only pricing survivors of the expanded suite." Otherwise describe what happened.]]

[[Orders survivors: for each one, either an equivalence argument of the same kind (e.g. `quantity <= 0` → `quantity < 1`: in scope, quantities are integers, and for integers `q <= 0` and `q < 1` are the same set) or "not equivalent → round 2".]]

**Why equivalent mutants matter.** An equivalent mutant cannot be killed, so leaving it in the denominator would cap the score below 100 % for reasons that have nothing to do with test quality. On the other hand, declaring a mutant equivalent without a proof would inflate the score. For this reason the runner only accepts an equivalence that comes with a written justification.

### 8.6 Round 2: targeted tests

[[For each non-equivalent survivor: the new design item (ID, technique, input, expected value), the test function with its req/design markers, and why the existing tests missed it. Then the round 2 score table (same mutants, re-run) and the change in score.]]

[[If no non-equivalent survivor remained after round 1, state this explicitly: "After round 1 every surviving mutant of the expanded suite was equivalent, so no targeted test was required. Round 2 was nevertheless run to confirm the classification with equivalent.json in place."]]

### 8.7 Coverage versus mutation score

| Suite | Statement coverage | Branch coverage | Mutation score |
|---|---|---|---|
| starter | 60.0 % | 42.3 % | [[ ]] % |
| expanded | 100.0 % | 100.0 % | [[ ]] % |

*Table 8.7 — The two measures side by side, on the corrected code.*

1. **The two measures disagree because they measure different things.** Coverage counts lines and branch outcomes that were executed; the mutation score counts changes that some assertion detected. A line can be executed by a test whose assertions never depend on its result. In that case coverage counts it, but a mutant of it survives.
2. **100 % coverage is necessary for a high mutation score, but not sufficient.** A mutant on a line that is never executed can never be killed, so the starter suite's low coverage bounds its mutation score. Conversely, the expanded suite already had 100 % coverage on the *original* code, where it still contained three real defects (Section 7.5).
3. **Boundary mutants are the clearest example.** M03 (`>=` → `>` at 10,000) is executed by every premium test, and every branch outcome around it is covered by 5,000 and 12,000. It is killed only by the test that uses exactly 10,000. The CI experiment in Section 9.4 applied exactly this change and showed the same thing in the pipeline: one failing test, coverage unchanged at 100 %.
4. **Mutation testing has costs.** Each mutant requires two full test runs, and deciding equivalence requires reasoning about reachability that no tool did for us. With [[N]] mutants the round took about [[ ]] minutes, which is acceptable for a module of this size but grows with every mutant and every test.
