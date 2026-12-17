<!--
DRAFT — Chapter 11 (discussion and conclusion) and Chapter 12 (reproducibility and evidence index).
To fill after mutation rounds and the flaky demo: every [[...]].
-->

## 11. Discussion and conclusion

### 11.1 What was achieved

| Goal of the brief | Result | Where |
|---|---|---|
| Systematic test design | 28 requirements, 102 design items (EP, BVA, two complete and reduced decision tables, 12-cell state-transition table, 5 sequences, 16 expected-value cases) | Ch. 4, `docs/design_*.md` |
| Traceable test suite | 2 → 115 test cases; every new test carries `req` and `design` markers (the two starter tests are mapped to SH-04 and ORD-07); no requirement and no design item without a test | Ch. 5, `evidence/phaseA/traceability_matrix.md` |
| Defects found and corrected | 6 failing tests on the original code, 3 root causes (D1, D5, D6), 3 one-line corrections, each in its own tagged commit | Ch. 6, `docs/defects/` |
| Coverage | statement 60.0 % → 100 %, branch 42.3 % → 100 % | Ch. 7 |
| Mutation | 28 mutants in four operator classes; round 1: 10.7 % (starter) vs 89.3 % (expanded); the 3 survivors argued equivalent; [[round 2 score]] | Ch. 8 |
| CI | supplied workflow reviewed; green → injected fault (red) → revert (green) | Ch. 9 |
| Flaky test | order-dependent test demonstrated, diagnosed and repaired: 7/12 shuffled runs passed before, 12/12 after; final suite 10/10 in random order | Ch. 10 |

*Table 11.1 — Results against the goals of the project.*

### 11.2 Which tests were most effective

Each of the three defects was exposed by one design item that targeted exactly its fault; many other tests executed the faulty line and passed:

| Defect | Decisive design item | Technique | Tests that executed the faulty line but passed |
|---|---|---|---|
| D1 (`> 10000` instead of `>= 10000`) | BV-P5: premium, subtotal = 10,000 | boundary value analysis, on-point | 9,999, 10,001, all 8 discount-table rules, EV-3…EV-5 |
| D5 (`>=` instead of `>` against stock) | BV-O2 / BV-O4: quantity = stock | boundary value analysis, on-point | quantity 4 of 5, 6 of 5, every lifecycle test |
| D6 (cancel allowed after ship) | ST-09: SHIPPED × cancel; SQ-2 | state-transition table, invalid cell | CANCELLED × cancel, SHIPPED × ship, SQ-1 |

*Table 11.2 — The tests that mattered.*

Two lessons follow. First, **boundary value analysis was the most productive technique**: two of three defects were off-by-one errors at exactly the boundary the specification defines, and only the on-point value revealed them. Values just inside and just outside the boundary passed. Second, **the full state-transition table found what the happy path never would**: the original `cancel` checked only for the one invalid state that a developer naturally thinks of (already cancelled) and forgot the other (already shipped). Enumerating all 12 state × event cells made the forgotten cell impossible to skip.

The mutation experiment confirms this picture from the opposite direction: the mutants that re-introduce D1 and D5 (M03, M21) were killed by only one and two tests respectively, all of them on-point boundary cases; the zero-boundary mutants M01, M09, M19 and M20 were killed only by the value 0; and the guards of `ship` and `cancel` (M23, M24) only by the state-transition cells and sequences. The starter suite, which contains no boundary value and never calls `ship` or `cancel`, killed 3 of 28 mutants.

### 11.3 Coverage is not fault detection

The project produced three independent pieces of evidence that high coverage and effective testing are different things:

1. **The defective original had 100 % coverage.** The expanded suite executed all 50 statements and all 26 branch outcomes of the original code, and six of its tests failed (Section 7.5).
2. **The injected CI fault did not move coverage.** Run #44 was red with 1 failed test and still reported 100 % / 100 % (Section 9.4).
3. **The 100 %-coverage suite let 3 of 28 mutants survive in round 1** (score 89.3 %). All three turned out to be equivalent, so here the gap was in the mutants rather than the tests; but the score could only be trusted after each survivor had been argued individually (Chapter 8).

Coverage answers "was this line executed?"; only assertions with a correct expected value answer "was its result right?". Coverage is useful as a *lower bound*, because it points to code that no test can possibly check: the starter suite's 60 % / 42.3 % correctly warned that half of the behaviour was untested. It cannot serve as a quality target on its own.

### 11.4 The role of CI

CI turned the suite into an automatic regression gate. Every push was tested on a clean Linux machine, independently of the state of the developer's computer, and every pull request showed its result before merging. The injected-fault experiment showed that a one-character regression is caught at the first push. The gate, however, is only as strong as the suite behind it: run #44 was caught by a single boundary test, and without that test the pipeline would have stayed green with 100 % coverage.

### 11.5 Limitations

- **The specification was interpreted by the team.** Where the brief was silent (for example, whether the premium + express combination costs 500), the team fixed one reading in `docs/requirements.md` and tested against it. A different reading would change some expected values.
- **Scope.** Only the public API with valid Python types was tested; wrong types, concurrency and persistence are out of scope by design.
- **Mutation operators were chosen by hand.** 28 hand-written mutants cover every decision of the two modules, but they are not exhaustive. A mutation tool would generate more, and also more equivalent ones.
- **One platform in CI.** CI tests only Linux with Python 3.12; Windows was covered by local runs only.
- **Order independence was checked, not proven.** Ten runs of the complete suite in ten different random orders (seeds 101–110) all passed, and each test file also passed when run alone (19, 18, 17, 59 and 2 tests). This strongly suggests, but cannot guarantee, that no test depends on another; 115 tests have far more orders than any number of runs can cover.

### 11.6 Lessons learned

1. **Write expected values from the specification, never from the code.** Every expected value was computed by hand (Section 4.6). Had the team used the implementation as an oracle, D1, D5 and D6 would have been "confirmed" instead of found.
2. **Record before you fix.** Running the complete suite on the unmodified code first, and committing that evidence, made the defect analysis reproducible and kept the three fixes independent.
3. **Automate repetitive experiments, and test the automation.** The mutation runner made 2 × 28 test runs identical and repeatable, but its first version silently misclassified a mutant because of Python's bytecode cache (Section 8.2).
4. **Small, owned units of work prevent conflicts.** With one owner per file and feature branches merged through pull requests, the two members worked in parallel without a single merge conflict.
5. **Evidence should be produced by the tool, not copied by hand.** All logs in `evidence/` were written by `tools/log_run.py` with the command, time, Python version and commit in the header. This makes every number in this report traceable to a run.

### 11.7 Conclusion

Starting from two tests that executed 60 % of the statements and 42 % of the branch outcomes, the team derived 115 test cases from 28 explicit requirements, using equivalence partitioning, boundary value analysis, decision tables and a state-transition model. Run against the original code, these tests exposed three real defects: two off-by-one boundary errors and one missing state check. Each was corrected with a one-line change, documented and verified. Coverage of the final suite is 100 % for both statements and branches. The more demanding mutation analysis [[result sentence]], and the CI experiment confirmed that the suite catches a realistic regression at the first push. The project's central finding is that the tests which found the defects were not the ones that raised coverage, but the ones designed to probe the exact boundaries and states named in the specification.

---

## 12. Reproducibility

### 12.1 Reproducing the results

All commands are run from the repository root with the virtual environment active.

```powershell
git clone https://github.com/ikrakara/bookstore-testing-project.git
cd bookstore-testing-project
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python -m pytest -v                                    # 115 passed
python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
python tools/traceability.py                           # requirement / design traceability matrix
python mutation/run_mutation.py --round 1              # mutation experiment (bookstore/ must be clean)
python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 12 --seed-base 0
python flaky_demo/run_repeats.py flaky_demo/after/demo_order_independent.py --runs 12 --seed-base 0
python flaky_demo/run_repeats.py tests --runs 10 --seed-base 100   # final suite in random orders
```

*Listing 12.1 — Reproduction commands (Windows PowerShell; on Linux/macOS use `python3 -m venv .venv` and `source .venv/bin/activate`).*

To see the original, defective behaviour, check out the tag `v0-original` (starter code and tests only) or `phaseA-complete` (original code with the full suite: 6 failed, 109 passed).

### 12.2 Tags

| Tag | Commit | State |
|---|---|---|
| `v0-original` | `59d503c` | unmodified starter |
| `phase0-complete` | `89b5bf4` | baseline evidence and test infrastructure |
| `phaseA-complete` | `abe7476` | designs and 115 tests merged, original code |
| `fix-D1` | `30b8bff` | D1 corrected |
| `fix-D5` | `620b2ba` | D5 corrected |
| `fix-D6` | `e45d298` | D6 corrected |
| `phaseB-fixed` | `09a8f45` | all defects fixed, 115 passed; mutation baseline |
| [[`final`]] | [[hash]] | submitted version |

*Table 12.1 — Tags.*

### 12.3 Evidence index

| File | What it proves |
|---|---|
| `evidence/phase0/00_env.txt` | Python, pip and package versions used locally |
| `evidence/phase0/01_baseline_pytest_v.txt`, `01_baseline_screenshot.png` | starter suite on the original code: 2 passed |
| `evidence/phase0/02_baseline_cov.txt`, `02_baseline_coverage_xml.xml` | baseline coverage C1: 30/50 statements, 11/26 branch outcomes |
| `evidence/phase0/03_pytest_v_with_pytest_ini.txt` | the project's `pytest.ini` does not change the baseline result |
| `evidence/phase0/sema_01_baseline_pytest_v.txt` | baseline reproduced on the second team member's machine |
| `evidence/troubleshooting.md`, `evidence/troubleshooting_sema.md` | problems met during setup and how they were solved |
| `evidence/phaseA/collect_only.txt` | 115 test cases collected |
| `evidence/phaseA/traceability_matrix.md` | every requirement and design item has a test |
| `evidence/phaseB/10_expanded_vs_original.txt`, `junit.xml` | expanded suite on the original code: 6 failed, 109 passed |
| `evidence/phaseB/11_expanded_vs_original_cov.txt`, `coverage/11_expanded_vs_original_coverage_xml.xml` | coverage C1′: 100 % / 100 % on the defective code |
| `evidence/phaseB/failure_analysis.md` | grouping of the six failures into three defects |
| `evidence/phaseB/pricing/after_fix_D1.txt` | after D1: 5 failed, 110 passed |
| `evidence/phaseB/orders/after_fix_D5.txt` | after D5: 3 failed, 112 passed |
| `evidence/phaseB/orders/after_fix_D6.txt` | after D6: 115 passed |
| `evidence/phaseB/20_corrected_full_suite.txt` | final suite on `main`: 115 passed |
| `evidence/phaseB/21_diff_vs_original.txt` | the complete code change: exactly three lines |
| `evidence/phaseB/coverage/C2_*`, `C3_*` | coverage C2 (starter, corrected) and C3 (full, corrected) |
| `docs/defects/D1.md`, `D5.md`, `D6.md` | defect cards |
| `mutation/mutants_pricing.json`, `mutants_orders.json`, `equivalent.json` | the mutants and the equivalence arguments |
| `mutation/logs/round1_*`, `round2_*`, `mutation/diffs/` | mutation results, per-mutant killing tests, the diff of every mutant |
| `evidence/phaseC/workflow_review.md` | inspection of the CI workflow |
| `evidence/phaseC/actions_overview_phaseA.png`, `run4_*.png`, `pr4_merged_green.png` | CI during Phases A and B |
| `evidence/phaseC/ci_runs/` | the three required runs #43, #44, #45: screenshots and complete log archives |
| `flaky_demo/results/demo_order_dependent.*`, `demo_order_independent.*` | flaky demo: 7/12 runs passed before the repair, 12/12 after, with the same 12 seeds |
| `evidence/phaseC/isolation/final_suite_shuffle_10runs.md`, `.csv` | the final suite in 10 random orders: 10/10 passed |
| `evidence/phaseC/isolation/alone_test_*.txt` | each test file passes when run on its own |

*Table 12.2 — Evidence index.*

### 12.4 Submission archive

The submitted ZIP was created from the tagged commit with `git archive`, so it contains exactly the committed files and nothing from the local environment (`.venv/`, `__pycache__/`, `.pytest_cache/`, `.coverage`):

```powershell
git archive --format=zip --output=[[archive name]].zip [[final tag]]
```
