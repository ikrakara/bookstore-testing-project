<!--
DRAFT — Chapter 7 (coverage measurement and interpretation).
Known numbers: C1 from evidence/phase0/02_baseline_coverage_xml.xml; C0' from evidence/phaseB/coverage/11_expanded_vs_original_coverage_xml.xml.
To fill after phaseB-fixed: C2 and C3 (evidence/phaseB/coverage/C2_*, C3_*).
-->

## 7. Coverage measurement and interpretation

### 7.1 Metrics and how they were calculated

The brief requires statement and branch coverage to be reported **separately**. coverage.py's terminal report prints a single "Cover" column that combines both, so that column is neither metric. Both metrics were therefore taken from the summary attributes on the first line of each `coverage.xml`:

| Metric | Formula | Unit counted |
|---|---|---|
| Statement coverage | `lines-covered / lines-valid × 100` | executable statements |
| Branch coverage | `branches-covered / branches-valid × 100` | branch **outcomes**: each two-way decision has two (true and false) |
| Combined (terminal "Cover") | `(lines-covered + branches-covered) / (lines-valid + branches-valid) × 100` | reported only to show why it differs from both |

The command was always the one prescribed by the brief, on one line:

    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

The package has 50 executable statements (`orders.py` 27, `pricing.py` 23, `__init__.py` 0) and 13 two-way decisions, i.e. 26 branch outcomes (`orders.py` 10, `pricing.py` 16). The defect corrections changed comparison operators only, so these totals are the same for the original and the corrected code.

### 7.2 Measurements

Four measurements isolate the two things that changed during the project, the code and the test suite:

| ID | Code | Test suite | Purpose | Evidence |
|---|---|---|---|---|
| C1 | original (`v0-original`) | starter (2 tests) | baseline | `evidence/phase0/02_baseline_cov.txt`, `…_coverage_xml.xml` |
| C1′ | original | expanded (115 tests) | what the new tests execute on the defective code | `evidence/phaseB/11_expanded_vs_original_cov.txt`, `coverage/11_…_xml.xml` |
| C2 | corrected (`phaseB-fixed`) | starter only | starter suite on the final code | `evidence/phaseB/coverage/C2_starter_cov.txt`, `C2_…_xml.xml` |
| C3 | corrected | expanded | final suite on the final code | `evidence/phaseB/coverage/C3_full_cov.txt`, `C3_…_xml.xml` |

*Table 7.1 — Coverage measurements.*

| ID | Statements covered | Statement coverage | Branch outcomes covered | Branch coverage | Combined ("Cover") | Tests failing |
|---|---|---|---|---|---|---|
| C1 | 30 / 50 | **60.0 %** | 11 / 26 | **42.3 %** | 41 / 76 = 53.9 % | 0 |
| C1′ | 50 / 50 | **100.0 %** | 26 / 26 | **100.0 %** | 76 / 76 = 100 % | 6 |
| C2 | 30 / 50 | **60.0 %** | 11 / 26 | **42.3 %** | 41 / 76 = 53.9 % | 0 |
| C3 | 50 / 50 | **100.0 %** | 26 / 26 | **100.0 %** | 76 / 76 = 100 % | 0 |

*Table 7.2 — Statement and branch coverage, calculated separately from `coverage.xml`.*

Per module (terminal report):

| ID | `orders.py` stmts miss / branch partial | `pricing.py` stmts miss / branch partial |
|---|---|---|
| C1 | 12 missed / 3 partial (49 %) | 8 missed / 8 partial (59 %) |
| C1′ | 0 / 0 (100 %) | 0 / 0 (100 %) |
| C2 | 12 missed / 3 partial (49 %) | 8 missed / 8 partial (59 %) |
| C3 | 0 / 0 (100 %) | 0 / 0 (100 %) |

*Table 7.3 — Coverage per module.*

### 7.3 What the starter suite missed

At baseline (C1) the following code was never executed (`term-missing` column):

| Module | Missed lines | Meaning | Branch outcomes never taken | Covered later by (design items) |
|---|---|---|---|---|
| `pricing.py` | 3, 15 | `ValueError` for negative subtotal (discount, shipping) | `subtotal < 0` true, twice | EP-P1, BV-P1, DT-D0, DT-S0 |
| `pricing.py` | 5, 7 | premium 15 % / 10 % returns | both premium decisions true | BV-P4…P6, DT-D1, DT-D2, DT-D5, DT-D6 |
| `pricing.py` | 9 | coupon 5 % return | `coupon` true | DT-D3, DT-D7, BV-P10 |
| `pricing.py` | 17, 19, 21 | free, premium and express shipping | `≥ 15,000`, `premium`, `express` true | DT-S1…S7, BV-P8, BV-P9, BV-P11 |
| `orders.py` | 11, 13, 15 | the three `ValueError`s of `place` | duplicate ID, invalid input, insufficient stock | EP-O2, EP-O4, EP-O6, EP-O7, EP-O9, BV-O1, BV-O5, BV-O7, BV-O8, BV-O10, BV-O11 |
| `orders.py` | 23–26 | all of `ship` | both outcomes of the status check | ST-05, ST-08, ST-11 |
| `orders.py` | 29–33 | all of `cancel` | both outcomes of the status check | ST-06, ST-09, ST-12, SQ-1 |

*Table 7.4 — Statements and branch outcomes missed by the starter suite, with the design items whose tests execute them.*

In `pricing.py` each of the eight two-way decisions had only one outcome exercised (8 of 16 branch outcomes). The starter test `shipping_fee(5000, False, False)` always takes the "false" path. In `orders.py`, `ship` and `cancel` were never called at all.

Note that the targeted tests were not written to raise coverage: they come from the design (Chapter 4). Table 7.4 checks the opposite direction, namely that every gap of the starter suite is closed by at least one *designed* test.

### 7.4 Remaining gaps

None. On the corrected code (C3) the expanded suite executes all 50 statements and all 26 branch outcomes (`lines-covered="50"`, `branches-covered="26"` in `C3_full_coverage_xml.xml`), and the `Missing` column of the terminal report is empty for both modules. No line had to be excluded with `# pragma: no cover`, and no test was added only to reach a line.

### 7.5 Interpretation: what coverage does and does not tell

1. **Coverage rose from 60.0 % / 42.3 % to 100 % / 100 %.** All of the increase comes from the tests: C1 → C1′ changes only the test suite, and C2 → C3 shows exactly the same jump on the corrected code. The three one-line corrections do not change which lines exist, so the code changes alone barely affect coverage (C1 and C2 are identical: 30/50 statements, 11/26 branch outcomes, and the same missed lines 11, 13, 15, 23–26, 29–33 in `orders.py` and 3, 5, 7, 9, 15, 17, 19, 21 in `pricing.py`).
2. **100 % coverage with six failing tests (C1′).** On the original code every statement and every branch outcome was executed, and three defects were still present. Coverage measures what the tests *execute*, not what they *check*. The defects were found only because specific inputs (subtotal = 10,000; quantity = stock; cancel after ship) were combined with assertions against the oracle.
3. **Branch coverage is the stricter metric, but it is not enough either.** At baseline it was 17.7 percentage points below statement coverage, because the starter tests run each decision in one direction only. Even 100 % branch coverage does not require the *boundary* value of a condition: `subtotal >= 10000` is fully covered by 5,000 and 12,000, neither of which can tell `>=` from `>`. D1 and D5 are exactly such defects.
4. **The combined figure hides the difference.** The terminal's 54 % at baseline lies between the two real metrics (60.0 % and 42.3 %) and describes neither, which is why the brief asks for them separately.

Chapter 8 measures what coverage cannot: whether the tests would *notice* a change in the code.
