# Online Bookstore â€” testing project

Team: **Ä°kranur Kara** (220316032) Â· **Sema Nur YaÄŸÃ§Ä±** (220316067) â€” CSE 3238 Software Test Engineering, Dr. Ã–ÄŸr. Ãœyesi Didem Abidin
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

Expected result on the corrected code: **116 passed** (115 designed in Phase A plus one targeted test added in mutation round 3). `pytest.ini` restricts collection to `tests/`, so the flaky-test demonstration in `flaky_demo/` is never part of this run (or of CI).

Coverage (statement and branch), exactly as required by the brief:

    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

The terminal "Cover" column combines statements and branches. Statement coverage is `lines-covered / lines-valid` and branch coverage is `branches-covered / branches-valid`, both read from the first line of `coverage.xml`.

Run only the supplied starter tests:

    python -m pytest -v tests/test_starter.py

## 3. Traceability

Every test carries `@pytest.mark.req(...)` (requirement IDs from `docs/requirements.md`) and `@pytest.mark.design(...)` (design items from `docs/design_*.md`). Generate the requirement â†” design item â†” test matrix:

    python tools/traceability.py evidence/phaseA/traceability_matrix.md

The script exits with an error and lists the gaps if a requirement or design item has no test, a test has no markers, or a marker names an unknown ID.

## 4. Mutation experiment

Requires a Git working copy (the tool uses `git diff` to verify that every mutant is removed again). When running from the submitted ZIP, create a local snapshot first:

    git init
    git add -A
    git -c user.name=snapshot -c user.email=snapshot@example.com commit -m "snapshot"

Then, on the corrected code with all tests passing:

    python mutation/run_mutation.py --round 1
    python mutation/run_mutation.py --round 2      # after the equivalence arguments are in mutation/equivalent.json
    python mutation/run_mutation.py --round 4 --mutants mutation/mutants_pricing.json mutation/mutants_orders.json mutation/mutants_round3.json

- Mutant definitions: `mutation/mutants_pricing.json`, `mutation/mutants_orders.json`, `mutation/mutants_round3.json` (interface mutants M29–M32)
- Equivalence arguments: `mutation/equivalent.json`
- Output: `mutation/logs/round<N>_results.csv`, `round<N>_summary.md`, `round<N>_console.txt`; diffs in `mutation/diffs/`

One mutant is applied at a time, both the starter suite and the expanded suite are run against it, and the original file is restored and verified before the next mutant. Bytecode caching is disabled during the experiment.

## 5. Flaky-test demonstration (not part of the final suite)

    python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 10
    python flaky_demo/run_repeats.py flaky_demo/after/demo_order_independent.py --runs 10

Each run executes the demo tests in a different, seeded order. Results: `flaky_demo/results/`. Explanation: `flaky_demo/README.md`.

## 6. Repository structure

| Path | Content |
|---|---|
| `bookstore/` | application (corrected; original at tag `v0-original`) |
| `tests/` | `test_starter.py` (unchanged) and the expanded suite: `test_pricing.py`, `test_error_messages.py`, `test_inventory.py`, `test_lifecycle.py` |
| `docs/` | `requirements.md` (requirement IDs), `design_pricing.md`, `design_orders.md`, `state_diagram.png`, `defects/D*.md` |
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
