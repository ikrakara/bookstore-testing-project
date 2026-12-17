# Troubleshooting Log — Sema Nur Yağcı

| Date | Who | Symptom | Cause | Fix |
|---|---|---|---|---|
| 2026-12-17 | Sema | py -0 listed only Python 3.13 (64-bit); Python 3.12 was not available. | Python 3.12 was not installed on the machine (project requires Python 3.12). | Installed stable Python 3.12 (64-bit Windows installer) and verified with py -3.12 --version. |
| 2026-12-17 | Sema | Python 3.12.16 release page showed only source release files, no Windows .exe installer. | That specific release page did not list pre-built Windows binaries; early alpha (3.12.0a6) was avoided. | Used a stable Python 3.12 Windows installer from the official Python downloads page. |
| 2026-12-17 | Sema | git clone returned Repository not found and invitation showed This invitation is invalid. alongside a GitHub 500 page. | Transient GitHub server error/invalidated invitation link before collaborator access was active. | Requested a fresh invite, accepted it on sema-nuryagci, and ran git clone again once GitHub responded normally. |
