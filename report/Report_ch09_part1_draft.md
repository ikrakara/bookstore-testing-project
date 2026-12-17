<!--
DRAFT — Chapter 9 (continuous integration), sections 9.1–9.2.
9.3 (the three required runs) and 9.4 (how CI supported regression testing) are added in Phase C.
Source: evidence/phaseC/workflow_review.md and the screenshots in evidence/phaseC/.
-->

## 9. Continuous integration (Phase C)

### 9.1 The supplied workflow

The repository contains the CI workflow supplied with the starter, `.github/workflows/tests.yml`. It was inspected without modification; it is byte-for-byte identical to the file at tag `v0-original`.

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

*Listing 9.1 — The supplied workflow.*

| Element | Setting | Effect | Observed in our runs |
|---|---|---|---|
| Trigger | `on: [push, pull_request]` | runs on every push to any branch **or tag**, and on every pull request | push to `main` (#1, #3), push to a feature branch (#4), push of tag `phase0-complete` (#2); a pull request produced a second check, `test (pull_request)`, next to `test (push)` |
| Runner | `runs-on: ubuntu-latest` | fresh GitHub-hosted Linux VM per run | log: `platform linux` |
| Checkout | `actions/checkout@v4` | tests exactly the pushed commit | each run names its commit (e.g. #4 → `6c5c7a4`) |
| Python | `actions/setup-python@v5`, `'3.12'` | latest 3.12.x | Python 3.12.16 in CI, 3.12.10 locally: same minor version, different patch |
| Install | `pip install -r requirements.txt` | `pytest>=8,<9`, `pytest-cov>=5,<8` | version *ranges*, so CI may resolve newer patch releases than the local `pip freeze` |
| Test + coverage | the brief's command plus `-v` | statement and branch coverage of `bookstore/`, missed lines in the log, `coverage.xml` | run #4: `2 failed, 78 passed`, coverage table printed, step exit code 1, job **Failure** |
| Artifact | `upload-artifact@v4`, `if: always()` | uploads `coverage.xml` | uploaded **even when the tests fail** (run #4: "Artifacts: 1") |

*Table 9.1 — Inspection of the workflow.*

### 9.2 Observations

1. **A failing test fails the pipeline.** pytest's non-zero exit code marks the step, the job and the commit red. This is the mechanism that makes the workflow a regression gate (Section 9.3).
2. **Tag pushes trigger runs.** `on: push` without a branch filter includes tags, so `git push --tags` re-tested an already tested commit (#2 and #3 both ran on `89b5bf4`). This is harmless but costs CI time; a `branches:` filter would avoid it.
3. **One change can run twice.** For a pull request from a branch of the same repository, both the `push` and the `pull_request` event fire, producing two checks for the same commit.
4. **Coverage is reported, not enforced.** Without `--cov-fail-under`, a fall in coverage alone does not fail the build.
5. **Artifacts survive failures.** Because of `if: always()`, the coverage report of a red run is still available for diagnosis.
6. **No caching and no matrix.** Dependencies are installed from scratch on every run (about 13–16 s per run here), and only Linux with Python 3.12 is tested. Windows behaviour is covered by the team's local runs.
7. **The flaky demo stays out of CI.** The project's `pytest.ini` sets `testpaths = tests`, so the deliberately unstable demonstration in `flaky_demo/` is never collected by the workflow.

### 9.3 Runs before Phase C

Even before the three required runs, CI recorded the course of the project:

| Run | Commit | Branch / tag | Content | Result |
|---|---|---|---|---|
| #1 | `59d503c` | `main` | original starter, 2 tests | green |
| #2 | `89b5bf4` | tag `phase0-complete` | Phase 0 infrastructure | green |
| #3 | `89b5bf4` | `main` | same commit as #2 | green |
| #4 | `6c5c7a4` | `feat/ikranur-pricing` | pricing tests on the original code | **red**: `2 failed, 78 passed` (D1 and D6 detected) |

*Table 9.2 — First CI runs (`evidence/phaseC/actions_overview_phaseA.png`, `run4_summary.png`, `run4_feature_branch_red.png`).*

Run #4 is a regression gate working as intended: the new tests made CI red because the code violated the requirements, and the log names the two failing tests and the observed values (`assert 10 == 15`, `DID NOT RAISE ValueError`). It also showed 100 % statement and branch coverage on the defective code, the same observation as in Section 7.5.

[[9.4 The three required runs: green → injected fault (red) → restored (green). 9.5 How CI supported regression testing.]]
