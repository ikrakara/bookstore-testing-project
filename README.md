# Online Bookstore — testing project

Team: **İkranur Kara** (220316032) · **Sema Nur Yağçı** (220316067) — CSE 3238 Software Testing, Dr. Öğr. Üyesi Didem Abidin
Repository: https://github.com/ikrakara/bookstore-testing-project (private)

This project evaluates and improves the reliability of the supplied Online Bookstore application (`bookstore/`). The functional requirements of the project brief were used as the test oracle; the implementation was treated as the system under test. Test designs, defect reports, coverage and mutation results, CI evidence and the flaky-test investigation are described in the final report.

The original starter code is preserved unchanged at the Git tag **`v0-original`**.

## 1. Setup (Python 3.12)

Run all commands from this directory (the one that contains `requirements.txt`).

Windows (PowerShell):

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

Linux / macOS:

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## 2. Running the final tests

    python -m pytest -v

Expected result on the corrected code: **116 passed** (115 designed in Phase A plus one targeted test added in mutation round 3). `pytest.ini` restricts collection to `tests/`, so the flaky-test demonstration in `flaky_demo/` is never part of this run (or of CI). The CI run of the submitted commit (116 passed, 100 % statement and branch coverage) is saved in `evidence/final/ci_final_run.txt`, with screenshots `ci_final_run_summary.png` and `ci_final_run_pytest.png`.

Coverage (statement and branch), exactly as required by the brief:

    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

The terminal "Cover" column combines statements and branches. Statement coverage is `lines-covered / lines-valid` and branch coverage is `branches-covered / branches-valid`, both read from the first line of `coverage.xml`.

Run only the supplied starter tests:

    python -m pytest -v tests/test_starter.py

## 3. Traceability

Every test carries `@pytest.mark.req(...)` (requirement IDs from `docs/requirements.md`) and `@pytest.mark.design(...)` (design items from `docs/design_*.md`). Generate the requirement ↔ design item ↔ test matrix:

    python tools/traceability.py evidence/final/traceability_matrix_final.md

(`evidence/phaseA/traceability_matrix.md` is the Phase A version and should not be overwritten.)

The script exits with an error and lists the gaps if a requirement or design item has no test, a test has no markers, or a marker names an unknown ID.

## 4. Mutation experiment

Requires a Git working copy (the tool uses `git diff` to verify that every mutant is removed again). When running from the submitted ZIP, create a local snapshot first:

    git init
    git add -A
    git -c user.name=snapshot -c user.email=snapshot@example.com commit -m "snapshot"

Then, on the corrected code with all tests passing:

    python mutation/run_mutation.py --round 11 --equivalent mutation/none.json   # round 1: no equivalence file (25/28)
    python mutation/run_mutation.py --round 12                                   # round 2: with mutation/equivalent.json (25/25)
    python mutation/run_mutation.py --round 14 --mutants mutation/mutants_pricing.json mutation/mutants_orders.json mutation/mutants_round3.json

The third command repeats round 4 (32 mutants, 116 tests). Round 3 (115 tests) is the same command with `tests/test_integration.py` temporarily moved out of `tests/`; M29 then survives (28/29). The commands use new round numbers (11, 12, 14) because re-running a round overwrites its logs in `mutation/logs/`; the recorded rounds 1–4 stay intact. `mutation/none.json` does not exist on purpose: without an equivalence file the runner treats the list as empty, as in round 1.

- Mutant definitions: `mutation/mutants_pricing.json`, `mutation/mutants_orders.json`, `mutation/mutants_round3.json` (interface mutants M29–M32)
- Equivalence arguments: `mutation/equivalent.json`
- Output: `mutation/logs/round<N>_results.csv`, `round<N>_summary.md`, `round<N>_console.txt`; diffs in `mutation/diffs/`

One mutant is applied at a time, both the starter suite and the expanded suite are run against it, and the original file is restored and verified before the next mutant. Bytecode caching is disabled during the experiment.

## 5. Flaky-test demonstration (not part of the final suite)

    python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 12 --seed-base 0
    python flaky_demo/run_repeats.py flaky_demo/after/demo_order_independent.py --runs 12 --seed-base 0

Order-independence check of the final suite (seeds 201–210; the recorded result is `evidence/final/final_suite_shuffle_10runs.*`, a re-run writes `flaky_demo/results/tests.*`):

    python flaky_demo/run_repeats.py tests --runs 10 --seed-base 200

Each run executes the demo tests in a different, seeded order. Results: `flaky_demo/results/`. Explanation: `flaky_demo/README.md`.

## 6. Repository structure

| Path | Content |
|---|---|
| `bookstore/` | application (corrected; original at tag `v0-original`) |
| `tests/` | `test_starter.py` (unchanged) and the expanded suite: `test_pricing.py`, `test_error_messages.py`, `test_inventory.py`, `test_lifecycle.py`, and `test_integration.py` (targeted test EV-I1, added after mutation round 3) |
| `docs/` | `requirements.md` (requirement IDs), `design_pricing.md`, `design_orders.md`, `design_integration.md`, `state_diagram.png`, `defects/D*.md` |
| `tools/` | `log_run.py` (runs a command and saves its output with a reproducibility header), `traceability.py` |
| `mutation/` | mutation tool, mutant lists, equivalence arguments, logs, diffs |
| `flaky_demo/` | order-dependent demo before/after the repair, repeat runner, results |
| `evidence/` | outputs of every recorded run, by phase (`phase0`, `phaseA`, `phaseB`, `phaseC`, `final`), and `troubleshooting.md` |
| `report/` | final report (PDF) |
| `.github/workflows/tests.yml` | supplied CI workflow (unchanged) |

## 7. Git tags

| Tag | Meaning |
|---|---|
| `v0-original` | unmodified starter code |
| `phase0-complete` | baseline recorded, test infrastructure added |
| `phaseA-complete` | designs and expanded suite merged, before any fix |
| `fix-D1`, `fix-D5`, `fix-D6` | one commit per defect correction |
| `phaseB-fixed` | all defects fixed, all tests passing (mutation baseline) |
| `mutation-complete` | mutation rounds 1 and 2 recorded |
| `final` | submitted version (116 tests, mutation rounds 3 and 4, final report) |
