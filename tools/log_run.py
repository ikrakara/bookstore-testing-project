"""Run a command and save its output as evidence, with a reproducibility header.

Usage (from bookstore_project/, venv active):
    python tools/log_run.py <output-file> -- <command ...>
Example:
    python tools/log_run.py evidence/phase0/01_baseline_pytest_v.txt -- python -m pytest -v

Writes UTF-8 on every OS (avoids PowerShell's UTF-16 redirection), echoes the
output to the console, and exits with the command's own exit code.
"""
import datetime
import os
import platform
import subprocess
import sys


def git(*args):
    try:
        out = subprocess.run(["git", *args], capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else "n/a"
    except (OSError, subprocess.SubprocessError):
        return "n/a"


def main(argv):
    if len(argv) < 3 or "--" not in argv:
        sys.exit(__doc__)
    sep = argv.index("--")
    out_path, cmd = argv[1], argv[sep + 1:]
    if not cmd:
        sys.exit("no command given after --")
    run_cmd = [sys.executable, *cmd[1:]] if cmd[0] in ("python", "python3", "py") else cmd
    proc = subprocess.run(run_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    body = proc.stdout + (("\n[stderr]\n" + proc.stderr) if proc.stderr.strip() else "")
    dirty = git("status", "--porcelain", "--untracked-files=no")
    header = "\n".join([
        "# evidence log",
        f"# command   : {' '.join(cmd)}",
        f"# timestamp : {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"# python    : {platform.python_version()} ({sys.executable})",
        f"# platform  : {platform.platform()}",
        f"# git branch: {git('rev-parse', '--abbrev-ref', 'HEAD')}",
        f"# git commit: {git('rev-parse', '--short', 'HEAD')}"
        + (" (+ uncommitted changes)" if dirty not in ("", "n/a") else ""),
        f"# exit code : {proc.returncode}",
        "#" + "-" * 70,
        "",
    ])
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + body)
    sys.stdout.write(body)
    print(f"\n[log_run] saved -> {out_path} (exit code {proc.returncode})")
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main(sys.argv)
