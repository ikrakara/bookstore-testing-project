# Systematic Testing, Defect Correction and Mutation Analysis of an Online Bookstore Application

**CSE 3238 Software Test Engineering — Term Project Final Report**

| | |
|---|---|
| Team | İkranur Kara (220316032) · Sema Nur Yağçı (220316067) |
| Course | CSE 3238 Software Test Engineering |
| Instructor | Dr. Öğr. Üyesi Didem Abidin |
| Repository | https://github.com/ikrakara/bookstore-testing-project (private; access granted on request) |

---

## Abstract

This report describes the systematic testing of a small Python online-bookstore application consisting of a pricing module (discounts, shipping fees, order totals) and an order-management module (stock, order placement, shipping and cancellation). The two supplied starter tests executed 60.0 % of the statements and 42.3 % of the branch outcomes. From 28 explicitly numbered requirements, the team derived 102 test-design items using equivalence partitioning, boundary value analysis, complete and reduced decision tables, a 12-cell state-transition table, operation sequences and hand-computed expected values, and implemented them as 115 traceable pytest cases. Run against the original code, six cases failed; they were traced to three defects (an off-by-one premium-discount threshold, an off-by-one stock check and a missing state check in order cancellation), each corrected with a one-line change in its own tagged commit. The final suite reaches 100 % statement and 100 % branch coverage. In a mutation experiment with 28 single-change mutants, the expanded suite killed all 25 non-equivalent mutants (score 100 %, starter suite 12.0 %); the three survivors were shown to be equivalent. A GitHub Actions experiment (green, injected fault, revert) and an order-dependent flaky-test demonstration (7/12 shuffled runs passing before the repair, 12/12 after) complete the work. The central finding is that the defects were found by on-boundary and invalid-state tests, not by coverage.

---

## 1. Introduction

### 1.1 Goal of the project

The project evaluates and improves the reliability of a small, existing Python application: the back end of an online bookstore that prices orders and manages inventory and the order lifecycle. The supplied implementation was **not** treated as the specification. The authoritative functional requirements of the project brief were used as the test oracle, and the implementation was treated as the *system under test* (SUT), which might contain defects.

The work followed three phases:

- **Phase A — systematic test design:** equivalence partitioning (EP), boundary value analysis (BVA), complete and reduced decision tables, and a state-transition table. Each was turned into automated pytest tests traceable to the requirements.
- **Phase B — test effectiveness:** running the expanded suite against the original code to discover defects, correcting each confirmed defect in a separate commit, measuring statement and branch coverage before and after, and a controlled mutation experiment comparing the starter suite with the expanded suite.
- **Phase C — continuous integration and reliability:** inspecting the supplied GitHub Actions workflow, recording a passing run, a run with an injected fault and a restored run, and investigating an order-dependent (flaky) test.

### 1.2 System under test

The SUT consists of two modules in the package `bookstore/`.

| Module | Public interface | Responsibility |
|---|---|---|
| `bookstore/pricing.py` | `discount_rate(subtotal, premium, coupon)` → discount percentage<br>`shipping_fee(subtotal, premium, express)` → fee in cents<br>`order_total(subtotal, premium, coupon, express)` → total in cents | Discount, shipping and order-total rules |
| `bookstore/orders.py` | `Bookstore(stock)` with attributes `stock` and `orders`<br>`place(order_id, sku, quantity, unit_price, premium=False, coupon=False, express=False)`<br>`ship(order_id)`, `cancel(order_id)` | Inventory, order creation and the order lifecycle (PLACED → SHIPPED / CANCELLED) |

The starter package also contained `tests/test_starter.py` with two tests, `requirements.txt` (pytest and pytest-cov) and the CI workflow `.github/workflows/tests.yml`.

### 1.3 Scope and assumptions

The following assumptions come directly from the brief and define the input domain of all test designs:

- Monetary values are **integer cents**.
- `premium`, `coupon` and `express` are **Boolean** flags.
- Quantities and unit prices are **integers**; order IDs and SKUs are **strings**.
- Initial stock quantities are **non-negative integers**.
- **Other input types are outside the required scope.** No test passes floats, `None`, or strings in place of numbers. Invalid *values* of the correct type (for example −1, 0, an unknown SKU or a duplicate order ID) are in scope and are tested systematically.

One requirement needed an explicit reading. The brief states that below 15,000 cents "premium shipping costs 500 cents; **non-premium** express shipping costs 1,500 cents; other shipping costs 1,000 cents." Because the 1,500-cent rule is restricted to non-premium customers, a premium customer below 15,000 cents pays 500 cents **whether or not express shipping is selected**. This reading is recorded in `docs/requirements.md` and is tested as its own decision-table rule (Section 4).

### 1.4 Requirement catalogue

To make traceability checkable, every requirement sentence of the brief was given a fixed identifier. The catalogue (`docs/requirements.md`) was frozen at the start of Phase A; every test refers to these IDs through the marker `@pytest.mark.req(...)`.

| ID | Area | Requirement |
|---|---|---|
| PR-01 | Pricing | A negative subtotal raises ValueError (discount_rate, shipping_fee, order_total). |
| PR-02 | Pricing | A subtotal of 0 is valid. |
| PR-03 | Discount | Premium customer, subtotal ≥ 10,000 cents: 15% discount. |
| PR-04 | Discount | Premium customer, subtotal < 10,000 cents: 10% discount. |
| PR-05 | Discount | Non-premium customer with coupon: 5% discount. |
| PR-06 | Discount | Non-premium customer without coupon: 0% discount. |
| PR-07 | Discount | Premium and coupon discounts do not stack. |
| SH-01 | Shipping | Subtotal ≥ 15,000 cents: shipping is 0. |
| SH-02 | Shipping | Subtotal < 15,000, premium: shipping is 500 cents. |
| SH-03 | Shipping | Subtotal < 15,000, non-premium, express: shipping is 1,500 cents. |
| SH-04 | Shipping | Subtotal < 15,000, non-premium, not express: shipping is 1,000 cents. |
| TOT-01 | Total | Order total = subtotal − discount + shipping. |
| TOT-02 | Total | The discount amount is rounded down (floor) to whole cents. |
| TOT-03 | Total | Shipping eligibility is based on the original subtotal (before discount). |
| ORD-01 | Order | A new order needs a unique order ID; a duplicate raises ValueError. |
| ORD-02 | Order | The SKU must exist; an unknown SKU raises ValueError. |
| ORD-03 | Order | Quantity must be positive; 0 or negative raises ValueError. |
| ORD-04 | Order | Unit price must be positive; 0 or negative raises ValueError. |
| ORD-05 | Order | Stock must be sufficient; ordering exactly the available stock is allowed. |
| ORD-06 | Order | An invalid order raises ValueError and changes neither inventory nor orders. |
| ORD-07 | Order | A valid order decreases stock by its quantity. |
| ORD-08 | Order | A valid order stores its calculated total. |
| ORD-09 | Order | A valid order enters PLACED status. |
| LC-01 | Lifecycle | Only PLACED orders can be shipped or cancelled. |
| LC-02 | Lifecycle | Ship: PLACED → SHIPPED, stock unchanged. |
| LC-03 | Lifecycle | Cancel: PLACED → CANCELLED, reserved stock restored exactly once. |
| LC-04 | Lifecycle | SHIPPED and CANCELLED are terminal; an invalid transition raises ValueError and changes neither state nor inventory. |
| LC-05 | Lifecycle | Shipping or cancelling an unknown order ID raises KeyError. |

*Table 1.1 — Requirement catalogue (28 requirements).*

### 1.5 Environment

| Item | Local development | Continuous integration |
|---|---|---|
| Operating system | Windows 11 (PowerShell, VS Code) | `ubuntu-latest` GitHub-hosted runner |
| Python | 3.12.10 | 3.12.16 (latest 3.12.x chosen by `actions/setup-python@v5`) |
| pytest | 8.4.2 | from `pytest>=8,<9` |
| pytest-cov / coverage.py | 7.1.0 / 7.18.0 | from `pytest-cov>=5,<8` |
| Other packages | colorama 0.4.6, iniconfig 2.3.1, packaging 26.4, pluggy 1.7.0, Pygments 2.21.0 | resolved by pip at run time |
| Version control | Git 2.49.0, private GitHub repository | GitHub Actions |

*Table 1.2 — Test environment. Local versions from `evidence/phase0/00_env.txt` (`pip freeze`); CI versions from the run logs in `evidence/phaseC/`.*

The minor Python version (3.12) is the same in both environments, as required by the brief; the patch level differs. Identical test outcomes in both environments (Chapter 9) are evidence that the results are reproducible across operating systems.

### 1.6 Structure of this report

Chapter 2 describes the team organisation and contribution. Chapter 3 records the setup and the baseline. Chapters 4 and 5 present the test designs and their implementation with traceability. Chapter 6 reports the defects, Chapter 7 the coverage measurements and Chapter 8 the mutation experiment. Chapters 9 and 10 cover continuous integration and the flaky-test investigation. Chapter 11 discusses the results and Chapter 12 explains how to reproduce everything. Full tables are in the appendices.

---

## 2. Team organisation and contribution statement

### 2.1 Team and approval

The project was carried out by a team of two: **İkranur Kara** and **Sema Nur Yağçı**. Team work is subject to instructor approval (brief §1); the team composition was approved by the instructor in person on 17 December 2026.

### 2.2 Division of work

The work was divided so that each file in the repository has exactly one owner. This allowed both members to work in parallel on separate computers without merge conflicts.

| Area | İkranur Kara | Sema Nur Yağçı |
|---|---|---|
| Repository and setup | GitHub repository, initial commit of the unmodified starter, tags, baseline evidence (Phase 0), test infrastructure (`pytest.ini`, `tools/`, `docs/requirements.md`) | Independent reproduction of the baseline on a second machine |
| Test design (Phase A) | Pricing: EP, BVA, discount and shipping decision tables, expected-value table (`docs/design_pricing.md`) | Inventory and lifecycle: EP, BVA, state-transition table and diagram (`docs/design_orders.md`, `docs/state_diagram.png`) |
| Tests (Phase A) | `tests/test_pricing.py`, `tests/test_error_messages.py` | `tests/test_inventory.py`, `tests/test_lifecycle.py` |
| Defects (Phase B) | Defects in `bookstore/pricing.py` | Defects in `bookstore/orders.py` |
| Coverage and mutation (Phase B) | Coverage calculations, mutation tool, pricing mutants | Orders mutants and equivalence arguments |
| CI and reliability (Phase C) | Workflow review, three recorded CI runs, final isolation check | Flaky / order-dependent test demonstration |
| Integration and report | Merging, traceability matrix, final report | Report sections on orders design, orders defects and the flaky demo |

*Table 2.1 — Ownership of work packages.*

**Contributions in the members' own words.**

**İkranur Kara.** I set up and administered the GitHub repository, committed the unmodified starter and recorded the baseline, and was responsible for the pricing module: its test design, its tests, the defect D1 and the pricing mutants. I ran every command whose output appears in this report on my own computer, except for my teammate's own runs (her baseline reproduction and the flaky-test repetitions), so the evidence files, coverage measurements, CI runs, mutation rounds and order-independence checks come from my runs. I reviewed and merged all pull requests, checked my teammate's designs, mutant list and flaky-test demonstration against the brief before merging, and assembled the final report. The pricing design, the test code, the helper tools and the report text were prepared with AI assistance as described in Section 2.4; I reviewed them and checked the reported results against the evidence files.

**Sema Nur Yağçı.** In Phase A I designed the inventory and lifecycle tests (equivalence classes, boundary values, the 12-cell state-transition table and diagram, and five sequences in `docs/design_orders.md`) and implemented them in `tests/test_inventory.py` and `tests/test_lifecycle.py` (35 test cases). I was responsible for defect fixing, mutation design, equivalence analysis, and the flaky-test investigation for the orders module. I fixed defects D5 and D6 in `bookstore/orders.py` on branch `feat/sema-orders` with supporting evidence (`after_fix_D5.txt`, `after_fix_D6.txt`) and tagged them (`fix-D5`, `fix-D6`). For mutation testing, I authored the orders mutation candidates M19–M28 in `mutation/mutants_orders.json` covering relational, arithmetic, boolean, and constant operators, and provided the domain-based equivalence justification for M28 in `mutation/equivalent.json`. Finally, I implemented the `flaky_demo/` before/after suites using an autouse fixture to eliminate shared-state order dependence, verified them across 12 seeded shuffle runs (7/12 → 12/12 pass), and drafted Chapter 10 of this report.

Commit statistics (`git shortlog -sn --all`, before the final report commits): İkranur Kara 34 commits (28 under her full name and 6 under her GitHub user name `ikrakara`), Sema Nur Yağçı 7 commits (5 of them recorded under the spelling "Yağcı" before she corrected her Git configuration). Pull-request merge commits are counted for the person who merged them.

### 2.3 Branching model and integration workflow

Both members worked on their own feature branch and integrated through GitHub pull requests with merge commits, so that each person's commits remain visible in the history.

| Branch / tag | Purpose |
|---|---|
| `main` | Integrated, reviewed state |
| `feat/ikranur-pricing` | İkranur's pricing design and tests, CI evidence |
| `feat/sema-orders` | Sema's orders design and tests, flaky demo |
| tag `v0-original` | The unmodified starter code, kept permanently accessible |
| tag `phase0-complete` | Baseline recorded, test infrastructure in place |
| tag `phaseA-complete` | Designs and expanded suite merged, before any fix |
| tags `fix-Dn` | One tag per defect correction (Phase B) |

*Table 2.2 — Branches and tags.*

Rules that kept the two branches conflict-free:

1. every file has exactly one owner, and nobody edits the other member's files;
2. shared configuration (`pytest.ini`, `docs/requirements.md`, `requirements.txt`, the workflow and `tests/test_starter.py`) is frozen after Phase 0;
3. there is no shared `conftest.py`, so each test file defines its own fixtures (which also keeps the tests independent);
4. files are staged by name, never with `git add -A`, and `git diff --name-only origin/main...HEAD` is checked before every push.

Integration at the end of Phase A: both branches were merged into `main` through pull requests #1 (merge commit `a7b7f02`) and #2 (`abe7476`, tagged `phaseA-complete`). The combined suite was then collected (115 cases) and the traceability matrix generated on `main`. Later work followed the same pattern: pull request #3 (D1 fix), #4 (D5 and D6 fixes), #5 and #6 (tools, report drafts, a name correction), the mutant and flaky-demo branch, and #8 (equivalence argument).

### 2.4 Use of AI assistance

We used an AI assistant (Claude, Anthropic) throughout the project, not only for planning: it drafted the test designs, the test code, the helper tools in `tools/`, `mutation/` and `flaky_demo/`, the mutant lists and much of the text of this report. Every command was run by the team on our own computers, and every result, measurement and screenshot in this report comes from those runs; no output was generated or edited by the AI. We reviewed the AI-drafted material, decided what to keep and checked every reported result against the evidence files.

---

## 3. Setup and baseline

### 3.1 Procedure

The starter archive was extracted and the project placed under version control **before any command was run**, so that the first commit contains the starter byte for byte:

```powershell
git init -b main
git add -A
git commit -m "chore: original starter code (unmodified baseline)"
git tag -a v0-original -m "Original starter, before any change"
git push -u origin main --tags
```

The commit `59d503c` contains exactly the eight files of the starter, including the hidden workflow file `.github/workflows/tests.yml`. The tag `v0-original` keeps the original implementation accessible throughout the project, as the brief requires.

A Python 3.12 virtual environment was then created and the dependencies were installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3.2 Evidence logging

Every command whose output is used as evidence was run through a small wrapper, `tools/log_run.py`. The wrapper runs the command and saves its complete output as UTF-8, preceded by a header with the command, timestamp, Python version, operating system, Git branch, commit and exit code. Plain PowerShell redirection writes UTF-16, which is hard to read on GitHub, and the header makes each evidence file self-describing. Example header (from `evidence/phase0/01_baseline_pytest_v.txt`):

```
# evidence log
# command   : python -m pytest -v
# timestamp : 2026-12-17T18:48:32+03:00
# python    : 3.12.10 (C:\Users\ikran\Desktop\bookstore_project\.venv\Scripts\python.exe)
# platform  : Windows-11-10.0.26300-SP0
# git branch: main
# git commit: 59d503c
# exit code : 0
#----------------------------------------------------------------------
```

*Listing 3.1 — Header of the baseline evidence file, as written by `tools/log_run.py`.*

### 3.3 Baseline test results

The baseline was recorded with the starter exactly as supplied. In particular, the project's own `pytest.ini` (added later) was temporarily disabled, so that the first runs used no configuration file at all.

```
$ python -m pytest -v
platform win32 -- Python 3.12.10, pytest-8.4.2, pluggy-1.7.0
collected 2 items
tests/test_starter.py::test_standard_shipping PASSED      [ 50%]
tests/test_starter.py::test_order_reduces_stock PASSED    [100%]
2 passed
```

*Figure 3.1 — Baseline test run (`evidence/phase0/01_baseline_pytest_v.txt`, screenshot `evidence/phase0/01_baseline_screenshot.png`).*

Both starter tests pass against the original implementation. That does not mean the implementation is correct: the two tests check only one shipping value (`shipping_fee(5000, False, False) == 1000`) and one stock decrease. Chapter 6 shows that the original code contains defects that these two tests cannot detect.

After the test configuration `pytest.ini` was added (it sets `testpaths = tests`, the import path and registers the `req` and `design` markers), the same run was repeated. The result was identical: 2 passed (`evidence/phase0/03_pytest_v_with_pytest_ini.txt`). The configuration therefore does not change the behaviour of the starter tests.

### 3.4 Baseline coverage

```
$ python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
Name                    Stmts   Miss Branch BrPart  Cover   Missing
-------------------------------------------------------------------
bookstore\__init__.py       0      0      0      0   100%
bookstore\orders.py        27     12     10      3    49%   11, 13, 15, 23-26, 29-33
bookstore\pricing.py       23      8     16      8    59%   3, 5, 7, 9, 15, 17, 19, 21
-------------------------------------------------------------------
TOTAL                      50     20     26     11    54%
```

*Figure 3.2 — Baseline coverage, starter suite on original code (`evidence/phase0/02_baseline_cov.txt`).*

The brief requires statement and branch coverage to be calculated **separately**. The terminal's "Cover" column is neither: it combines both. The two metrics were therefore taken from the summary attributes of `coverage.xml` (`evidence/phase0/02_baseline_coverage_xml.xml`):

| Metric | Definition | Baseline value |
|---|---|---|
| Statement coverage | `lines-covered / lines-valid` | 30 / 50 = **60.0 %** |
| Branch coverage | `branches-covered / branches-valid` (branch outcomes; each two-way decision has two) | 11 / 26 = **42.3 %** |
| Combined ("Cover" column) | (covered statements + covered branch outcomes) / (statements + branch outcomes) | (30 + 11) / (50 + 26) = 41 / 76 = **53.9 % ≈ 54 %** |

*Table 3.1 — Baseline coverage metrics. Source: first line of `02_baseline_coverage_xml.xml`: `lines-valid="50" lines-covered="30" line-rate="0.6" branches-valid="26" branches-covered="11" branch-rate="0.4231"`.*

Missed code at baseline, per module:

- **`pricing.py`:** the negative-subtotal checks (lines 3 and 15), both premium discount returns (5, 7), the coupon return (9), free shipping (17), premium shipping (19) and express shipping (21) are never executed. Each of the 8 two-way decisions has only one of its two outcomes exercised, so 8 of 16 branch outcomes are covered (branch coverage of this module: 50 %).
- **`orders.py`:** the three validation errors of `place()` (lines 11, 13, 15) and the whole of `ship()` (23–26) and `cancel()` (29–33) are never executed; 3 of 10 branch outcomes are covered (30 %).

These gaps are exactly the areas the Phase A designs target. Chapter 7 compares these numbers with the coverage of the expanded suite.

### 3.5 Reproduction on a second machine

To check reproducibility, the second team member cloned the repository on her own computer, created a fresh virtual environment, installed the same requirements and repeated the baseline run (`evidence/phase0/sema_01_baseline_pytest_v.txt`, run at 19:19 on commit `89b5bf4`, tag `phase0-complete`, whose code under test is identical to `v0-original`). The result was the same: both starter tests passed (exit code 0). Her machine used **Python 3.12.2** with pytest 8.4.2, against 3.12.10 on the first member's machine; the identical result on two patch versions of Python 3.12 is a first, small piece of evidence that the tests do not depend on the exact interpreter. Sema's later evidence, including the flaky-test runs, was produced on the same 3.12.2 installation.

### 3.6 First CI runs

Pushing the initial commit triggered the supplied workflow on GitHub Actions. Run #1 (commit `59d503c`) passed with the two starter tests, so the original code also passes CI. Runs #2 and #3 (commit `89b5bf4`, Phase 0 infrastructure) passed as well; run #2 was triggered by pushing the tag `phase0-complete`, a workflow behaviour analysed in Chapter 9.

*Figure 3.3 — GitHub Actions run history after Phase A (`evidence/phaseC/actions_overview_phaseA.png`).*

### 3.7 Problems encountered during setup

| Symptom | Cause | Resolution |
|---|---|---|
| `py -3.12` → "No suitable Python runtime found" | Python 3.12 was not installed | Installed Python 3.12.10 with `winget install -e --id Python.Python.3.12` |
| `Activate.ps1` → "running scripts is disabled on this system" | PowerShell execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| First baseline run showed `configfile: pytest.ini` | The project's configuration file was already present | The baseline was re-recorded with the file disabled; a separate run shows identical results with it |

*Table 3.2 — Setup problems and their resolution (full log: `evidence/troubleshooting.md`).*
