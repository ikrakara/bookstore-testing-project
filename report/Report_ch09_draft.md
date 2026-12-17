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

1. **A failing test fails the pipeline.** pytest's non-zero exit code marks the step, the job and the commit red. This is the mechanism that makes the workflow a regression gate (Section 9.4).
2. **Tag pushes trigger runs.** `on: push` without a branch filter includes tags, so `git push --tags` re-tested an already tested commit (#2 and #3 both ran on `89b5bf4`). This is harmless but costs CI time; a `branches:` filter would avoid it.
3. **One change can run twice.** For a pull request from a branch of the same repository, both the `push` and the `pull_request` event fire, producing two checks for the same commit.
4. **Coverage is reported, not enforced.** Without `--cov-fail-under`, a fall in coverage alone does not fail the build.
5. **Artifacts survive failures.** Because of `if: always()`, the coverage report of a red run is still available for diagnosis.
6. **No caching and no matrix.** Dependencies are installed from scratch on every run (about 13–16 s per run here), and only Linux with Python 3.12 is tested. Windows behaviour is covered by the team's local runs.
7. **Platform warning about action versions.** Every recent run carries the annotation *"Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5 …"*. It is a notice from GitHub about the JavaScript runtime of the pinned action versions, not a test result. Following the brief, the workflow file was left unchanged; in a maintained project the actions would be updated to versions built for the newer runtime.
8. **The flaky demo stays out of CI.** The project's `pytest.ini` sets `testpaths = tests`, so the deliberately unstable demonstration in `flaky_demo/` is never collected by the workflow.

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

### 9.4 The three required runs

The brief asks for three CI runs: one green, one in which a fault is deliberately injected, and one after the fault is removed. All three were made after Phase B, on the corrected code with the complete suite of 115 tests.

| Run | Branch | Commit | Change | Result | pytest summary |
|---|---|---|---|---|---|
| #43 (A) | `main` | `0b0b5f6` | none (corrected code, tag `phaseB-fixed` + report commits) | **Success**, 22 s | `115 passed in 0.29s`, 100 % / 100 % |
| #44 (B) | `ci/injected-fault` | `79d184c` | `bookstore/pricing.py` line 4: `subtotal >= 10000` → `subtotal > 10000` | **Failure**, 25 s, exit code 1 | `1 failed, 114 passed in 0.30s`, 100 % / 100 % |
| #45 (C) | `ci/injected-fault` | `a1e7ed4` | `git revert` of `79d184c` | **Success**, 14 s | `115 passed in 0.41s`, 100 % / 100 % |

*Table 9.3 — The three required runs (`evidence/phaseC/ci_runs/`: summary screenshot, pytest screenshot and full log archive for each run).*

**Choice of the injected fault.** The fault re-introduces defect D1, the off-by-one boundary in the premium discount. It is a realistic regression: a single character, the kind of change a developer could make while "tidying" a condition, and invisible to every test that does not use the exact boundary value. It was committed on a separate branch, `ci/injected-fault`, so that `main` was never broken; no pull request was opened for that branch.

**What run #44 shows.**

```text
FAILED tests/test_pricing.py::test_premium_discount_boundaries[10000_fifteen_inclusive] - assert 10 == 15
 +  where 10 = discount_rate(10000, True, False)
======================= 1 failed, 114 passed in 0.30s ========================
Error: Process completed with exit code 1.
```

*Listing 9.2 — End of the pytest step in run #44.*

1. *The pipeline turned red within one push.* The failing test names the function, the inputs and the wrong value, so the cause can be located without running anything locally.
2. *Only one of 115 tests detected the fault*: the on-boundary case BV-P5. The neighbouring values 9,999 and 10,001, the eight rules of the discount decision table (which use 5,000 and 12,000) and all expected-value tests passed. A suite without this single boundary test would have let the regression through.
3. *Coverage did not change*: the coverage table of run #44 still reports 100 % statement and 100 % branch coverage, because the faulty line is executed. This is the CI counterpart of the observation in Section 7.5 and anticipates mutant M03 in Chapter 8, which applies exactly this change.
4. *The diagnostic artifact was still produced.* Thanks to `if: always()`, `coverage.xml` was uploaded for the failing run (Artifacts: 1).

**Run #45** reverts the fault with `git revert`, which keeps both the fault and its removal in the history instead of rewriting it. The pipeline is green again with the full 115 tests.

### 9.5 How CI supported regression testing

- **Every change was re-tested automatically, on a clean machine.** Each run starts from a fresh Linux VM, installs the dependencies from `requirements.txt` and runs the whole suite. Results therefore do not depend on a team member's local state (installed packages, leftover `__pycache__`, uncommitted files). The local runs on Windows (Python 3.12.10) and the CI runs on Linux (Python 3.12.16) gave identical results throughout.
- **The defect fixes were verified by CI as well.** On Sema's branch the run of the D5 fix was still red (the D6 tests failed), and the run of the D6 fix was green; pull request #4 was merged only after its checks had passed (`evidence/phaseC/pr4_merged_green.png`).
- **Pull requests showed the result before merging.** Each pull request displayed its checks, so a red branch could not be merged unnoticed. Pull request #4 (D5 and D6) was merged with all checks green.
- **The injected-fault experiment confirms that the gate is sharp.** A one-character regression was caught at the first push (Section 9.4).
- **Limits.** The gate is only as strong as the suite: run #44 was caught by a single boundary test, and coverage would not have caught it at all. Coverage is not enforced (no `--cov-fail-under`), only one platform and one Python version are tested, and the workflow does not block a merge by itself; this requires branch protection, which was not configured in this repository.

