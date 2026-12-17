# CI evidence: green → injected fault (red) → revert (green)

Workflow: `.github/workflows/tests.yml` ("Bookstore tests"), unchanged from the starter. Every run below was triggered by a `push`.

| Run | Purpose | Branch | Commit | Result | Total duration | pytest summary line | Files |
|---|---|---|---|---|---|---|---|
| #43 (A) | baseline on corrected code | `main` | `0b0b5f6` | Success | 22 s | `115 passed in 0.29s` | `runA_43_main_green_summary.png`, `runA_43_main_green_pytest.png`, `runA_43_main_green_logs.zip` |
| #44 (B) | fault injected: D1 boundary defect re-introduced (`subtotal >= 10000` → `subtotal > 10000` in `bookstore/pricing.py` line 4) | `ci/injected-fault` | `79d184c` | **Failure** (exit code 1) | 25 s | `1 failed, 114 passed in 0.30s` | `runB_44_injected_fault_red_summary.png`, `runB_44_injected_fault_red_pytest.png`, `runB_44_injected_fault_red_logs.zip` |
| #45 (C) | `git revert` of the fault commit | `ci/injected-fault` | `a1e7ed4` | Success | 14 s | `115 passed in 0.41s` | `runC_45_revert_green_summary.png`, `runC_45_revert_green_pytest.png`, `runC_45_revert_green_logs.zip` |

## Observations

- **The injected fault was detected by exactly one test:** `tests/test_pricing.py::test_premium_discount_boundaries[10000_fifteen_inclusive]` (`assert 10 == 15`, design item BV-P5). This is the same test that originally exposed defect D1.
- **Coverage stayed at 100 % statement and 100 % branch in the red run (#44).** The faulty line was executed; only the on-boundary assertion revealed the wrong result.
- **The coverage artifact was uploaded even in the failing run** (Artifacts: 1 in #44), because the upload step runs regardless of the test result.
- **The fault never reached `main`.** It was committed only on `ci/injected-fault`, no pull request was opened, and `main` stayed green.
- All three runs show the annotation *"Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5 …"*. This is a GitHub platform warning about the action versions used by the starter workflow, not a test failure; the workflow file was intentionally left unchanged.
- The CI runner (Linux, Python 3.12.16) and the local machine (Windows, Python 3.12.10) produce the same result: 115 passed, 100 % / 100 %.
