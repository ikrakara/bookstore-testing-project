# Workflow review — `.github/workflows/tests.yml`

The supplied workflow was inspected without modification (it is identical to the file in tag `v0-original`). Observations are backed by the CI runs recorded so far (runs #1–#4, see `evidence/phaseC/actions_overview_phaseA.png` and `run4_feature_branch_red.png`).

## 1. The file

```yaml
name: Bookstore tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -r requirements.txt
      - run: python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: coverage
          path: coverage.xml
```

## 2. Element-by-element inspection

| Element | YAML | What it does | Observed in our runs |
|---|---|---|---|
| Trigger | `on: [push, pull_request]` | Runs on every push to any branch **or tag**, and on every pull request | Run #1 (push to `main`), #3 (push to `main`) and #4 (push to `feat/ikranur-pricing`); run #2 was triggered by pushing the tag `phase0-complete`, so the same commit `89b5bf4` was tested twice (#2 and #3) |
| Runner | `runs-on: ubuntu-latest` | A fresh GitHub-hosted Ubuntu VM per run | Log of run #4: `platform linux` |
| Checkout | `actions/checkout@v4` | Clones the pushed commit | Each run tests exactly the commit listed in the run (e.g. #4 → `6c5c7a4`) |
| Python version | `actions/setup-python@v5`, `python-version: '3.12'` | Installs the latest 3.12.x patch release | Run #4 used **Python 3.12.16**; local development uses 3.12.10. The minor version matches the brief; the patch level differs |
| Installation | `python -m pip install -r requirements.txt` | Installs `pytest>=8,<9` and `pytest-cov>=5,<8` | Version ranges, not pins: CI may pick newer patch versions than local `pip freeze` (`evidence/phase0/00_env.txt`) |
| Tests + coverage | `python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | Same command as the brief, plus `-v`; statement and branch coverage of `bookstore/`, missed lines in the log, `coverage.xml` written | Run #4: `2 failed, 78 passed`, coverage table printed, step exits with code 1 and the job is marked **Failure** |
| Artifact | `actions/upload-artifact@v4`, `if: always()`, `name: coverage`, `path: coverage.xml` | Uploads `coverage.xml` as a downloadable artifact | Because of `if: always()` the upload ran **even though the test step failed** (run #4 shows "Artifacts: 1") |

## 3. Observations and limitations

1. **Tag pushes trigger the workflow.** `on: push` without a branch filter includes tags, so `git push --tags` produces an extra run of an already-tested commit (#2 duplicates #3). This is harmless but costs CI time.
2. **Push and pull request can both trigger for one change.** A pull request from a branch in the same repository runs once for the push and once for the `pull_request` event.
3. **A failing test fails the pipeline.** pytest's non-zero exit code marks the step and the job red; this is the regression-detection mechanism used in Phase C (injected fault → red run).
4. **Coverage is reported but not enforced.** There is no `--cov-fail-under` threshold, so a drop in coverage alone does not fail the build.
5. **Artifacts survive failures.** `if: always()` keeps `coverage.xml` available for failed runs, which helps diagnose them.
6. **No dependency caching and no OS/Python matrix.** Each run installs packages from scratch (~13–16 s per run here) and tests only Linux with Python 3.12; Windows behaviour is covered only by our local runs.
7. **The workflow runs everything under `testpaths`.** With our `pytest.ini` (`testpaths = tests`), the flaky demo in `flaky_demo/` is never collected by CI.

The workflow was not changed. All observations above concern the supplied file as is.
