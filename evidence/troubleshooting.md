# Troubleshooting log

| Date | Who | Symptom | Cause | Fix |
|---|---|---|---|---|
| 2026-12-17 | İkranur | `py -3.12` -> "No suitable Python runtime found" | Python 3.12 not installed | `winget install -e --id Python.Python.3.12` (3.12.10) |
| 2026-12-17 | İkranur | `Activate.ps1` "running scripts is disabled on this system" | PowerShell execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| 2026-12-17 | İkranur | First baseline run showed `configfile: pytest.ini` | Kit's pytest.ini present during baseline | Re-ran baseline with pytest.ini renamed; 03_ log shows identical result with it |
