"""Controlled mutation experiment: one single-change mutant at a time, always restored.

Usage (from bookstore_project/, venv active, on the CORRECTED baseline with a clean `bookstore/`):
    python mutation/run_mutation.py --round 1
    python mutation/run_mutation.py --round 2 --mutants mutation/mutants_pricing.json mutation/mutants_orders.json
    python mutation/run_mutation.py --round 1 --only M03 M07          # re-run selected mutants

Mutant file format (JSON list), one object per mutant:
    {"id": "M01", "file": "bookstore/pricing.py", "line": 15,
     "original": ">= 15000", "mutated": "> 15000", "operator": "relational"}
`original` must occur exactly once on that line (1-based line numbers).
operator: relational | arithmetic | boolean | constant

For each mutant: check bookstore/ is clean -> apply -> save diff -> import check ->
run starter suite and expanded suite (with a time limit) -> record failing tests ->
restore the original bytes -> verify bookstore/ is clean again.

Classification per suite: killed / survived / equivalent / invalid / timeout.
A survivor counts as equivalent ONLY if mutation/equivalent.json gives a justification:
    {"M12": "Why no in-scope input can tell the mutant from the original ..."}
Mutation score = killed / (killed + non-equivalent survived) x 100.

Outputs (mutation/logs/): round<N>_baseline.txt, round<N>_results.csv,
round<N>_summary.md, round<N>_console.txt; diffs in mutation/diffs/<ID>.diff.
"""
import argparse
import csv
import datetime
import json
import os
import pathlib
import platform
import subprocess
import sys
import tempfile
import shutil
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUITES = {"starter": ["tests/test_starter.py"], "expanded": ["tests"]}
DEFAULT_MUTANT_FILES = ["mutation/mutants_pricing.json", "mutation/mutants_orders.json"]
LOG_LINES = []


def log(msg=""):
    print(msg, flush=True)
    LOG_LINES.append(msg)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def bookstore_is_clean():
    return git("diff", "--quiet", "--", "bookstore").returncode == 0


# Never let Python reuse cached bytecode: two mutants written within the same second with the
# same file size would otherwise run the PREVIOUS mutant's .pyc (a silent wrong result).
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def drop_bytecode():
    for cache in (ROOT / "bookstore").rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)


def run_suite(paths, timeout):
    """Return (status, failed_tests, summary). status: ok | failed | timeout | error."""
    drop_bytecode()
    with tempfile.TemporaryDirectory() as tmp:
        junit = os.path.join(tmp, "junit.xml")
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               f"--junitxml={junit}", *paths]
        try:
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, env=ENV)
        except subprocess.TimeoutExpired:
            return "timeout", [], f"timeout after {timeout}s"
        failed, total = [], 0
        if os.path.exists(junit):
            for case in ET.parse(junit).getroot().iter("testcase"):
                total += 1
                if case.find("failure") is not None or case.find("error") is not None:
                    cls = case.get("classname", "").replace(".", "/")
                    failed.append(f"{cls}.py::{case.get('name')}" if cls else case.get("name"))
        if proc.returncode in (0, 1):
            return ("ok" if proc.returncode == 0 else "failed"), failed, f"{total - len(failed)}/{total} passed"
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-3:]
        return "error", failed, f"pytest exit {proc.returncode}: " + " | ".join(tail)


def load_mutants(files, only):
    mutants, seen = [], set()
    for f in files:
        p = ROOT / f
        if not p.exists():
            log(f"note: {f} not found, skipped")
            continue
        for m in json.loads(p.read_text(encoding="utf-8")):
            for key in ("id", "file", "line", "original", "mutated", "operator"):
                if key not in m:
                    sys.exit(f"{f}: mutant {m.get('id', '?')} lacks '{key}'")
            if m["id"] in seen:
                sys.exit(f"duplicate mutant id {m['id']}")
            if m["original"] == m["mutated"]:
                sys.exit(f"{m['id']}: original and mutated are identical")
            seen.add(m["id"])
            if not only or m["id"] in only:
                mutants.append(m)
    return mutants


def apply(m):
    """Return the original bytes of the file after writing the mutant; raise ValueError if not applicable."""
    path = ROOT / m["file"]
    raw = path.read_bytes()
    lines = raw.decode("utf-8").splitlines(keepends=True)
    i = m["line"] - 1
    if not 0 <= i < len(lines):
        raise ValueError(f"line {m['line']} out of range")
    if lines[i].count(m["original"]) != 1:
        raise ValueError(f"'{m['original']}' occurs {lines[i].count(m['original'])}x on line {m['line']}: {lines[i].strip()!r}")
    lines[i] = lines[i].replace(m["original"], m["mutated"])
    path.write_bytes("".join(lines).encode("utf-8"))
    return raw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--mutants", nargs="+", default=DEFAULT_MUTANT_FILES)
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--timeout", type=int, default=60, help="seconds per suite run")
    ap.add_argument("--equivalent", default="mutation/equivalent.json")
    args = ap.parse_args()

    logs = ROOT / "mutation" / "logs"
    diffs = ROOT / "mutation" / "diffs"
    logs.mkdir(parents=True, exist_ok=True)
    diffs.mkdir(parents=True, exist_ok=True)
    tag = f"round{args.round}"

    if git("rev-parse", "--is-inside-work-tree").returncode != 0:
        sys.exit("not a git repository: run `git init; git add -A; git commit -m snapshot` first")
    if not bookstore_is_clean():
        sys.exit("bookstore/ has uncommitted changes. Commit or restore them; the baseline must be clean.")
    eq_path = ROOT / args.equivalent
    equivalent = json.loads(eq_path.read_text(encoding="utf-8")) if eq_path.exists() else {}
    mutants = load_mutants(args.mutants, set(args.only))
    if not mutants:
        sys.exit("no mutants to run")

    commit = git("rev-parse", "HEAD").stdout.strip()
    log(f"# mutation {tag} | {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}")
    log(f"# baseline commit {commit} | python {platform.python_version()} | {platform.platform()}")
    log(f"# mutants: {len(mutants)} from {', '.join(args.mutants)} | timeout {args.timeout}s")
    for suite, paths in SUITES.items():
        status, failed, summary = run_suite(paths, args.timeout)
        log(f"# baseline {suite}: {status} ({summary})")
        if status != "ok":
            sys.exit(f"baseline {suite} suite is not green ({failed or summary}); the experiment needs a passing baseline")
    (logs / f"{tag}_baseline.txt").write_text("\n".join(LOG_LINES) + "\n", encoding="utf-8")

    rows = []
    for m in mutants:
        if not bookstore_is_clean():
            sys.exit(f"bookstore/ not clean before {m['id']}; stopping")
        row = {k: m[k] for k in ("id", "file", "line", "operator", "original", "mutated")}
        try:
            original_bytes = apply(m)
        except ValueError as exc:
            log(f"{m['id']}: NOT APPLIED ({exc})")
            row.update(starter="not-applied", starter_killers="", expanded="not-applied",
                       expanded_killers="", classification="not-applied", note=str(exc))
            rows.append(row)
            continue
        try:
            (diffs / f"{m['id']}.diff").write_text(git("diff", "--", m["file"]).stdout, encoding="utf-8")
            drop_bytecode()
            imp = subprocess.run([sys.executable, "-c", "import bookstore.pricing, bookstore.orders"],
                                 cwd=ROOT, capture_output=True, text=True, timeout=args.timeout, env=ENV)
            if imp.returncode != 0:
                err = imp.stderr.strip().splitlines()[-1] if imp.stderr.strip() else "import failed"
                for s in SUITES:
                    row[s], row[f"{s}_killers"] = "invalid", ""
                row["note"] = err
            else:
                notes = []
                for s, paths in SUITES.items():
                    status, failed, summary = run_suite(paths, args.timeout)
                    if status == "timeout":
                        row[s] = "timeout"
                    elif failed:
                        row[s] = "killed"
                    elif status == "ok":
                        row[s] = "equivalent" if m["id"] in equivalent else "survived"
                    else:
                        row[s] = "invalid"
                    row[f"{s}_killers"] = "; ".join(failed)
                    notes.append(f"{s}: {summary}")
                row["note"] = " | ".join(notes)
        finally:
            (ROOT / m["file"]).write_bytes(original_bytes)
            drop_bytecode()
        if not bookstore_is_clean():
            sys.exit(f"restore failed after {m['id']}; check `git diff bookstore` and stop")
        row["classification"] = row["expanded"]
        rows.append(row)
        log(f"{m['id']:5} {m['file']}:{m['line']:<4} {m['original']!r} -> {m['mutated']!r}  "
            f"starter={row['starter']:10} expanded={row['expanded']:10}")

    fields = ["id", "file", "line", "operator", "original", "mutated", "starter", "starter_killers",
              "expanded", "expanded_killers", "classification", "note"]
    with open(logs / f"{tag}_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    def score(suite):
        c = {k: sum(1 for r in rows if r[suite] == k)
             for k in ("killed", "survived", "equivalent", "invalid", "timeout", "not-applied")}
        denom = c["killed"] + c["survived"]
        c["score"] = f"{c['killed']}/{denom} = {100 * c['killed'] / denom:.1f}%" if denom else "n/a"
        return c

    md = [f"# Mutation {tag}", "", f"Baseline commit `{commit}`, {len(rows)} mutants, timeout {args.timeout}s.",
          "Score = killed / (killed + non-equivalent survived) x 100; equivalent, invalid, timeout excluded.", "",
          "| Suite | Killed | Survived | Equivalent | Invalid | Timeout | Not applied | Score |",
          "|---|---|---|---|---|---|---|---|"]
    for s in SUITES:
        c = score(s)
        md.append(f"| {s} | {c['killed']} | {c['survived']} | {c['equivalent']} | {c['invalid']} | "
                  f"{c['timeout']} | {c['not-applied']} | {c['score']} |")
    md += ["", "| ID | Location | Operator | Original -> Mutated | Starter | Expanded | Killed by (expanded) |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        killers = r["expanded_killers"].split("; ") if r["expanded_killers"] else []
        shown = "<br>".join(f"`{k}`" for k in killers[:5]) + (f"<br>+{len(killers) - 5} more" if len(killers) > 5 else "")
        md.append(f"| {r['id']} | {r['file']}:{r['line']} | {r['operator']} | `{r['original']}` -> `{r['mutated']}` | "
                  f"{r['starter']} | {r['expanded']} | {shown} |")
    survivors = [r["id"] for r in rows if r["expanded"] == "survived"]
    md += ["", "Non-equivalent survivors (need a targeted test or an equivalence argument): "
           + (", ".join(survivors) if survivors else "none")]
    (logs / f"{tag}_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log("")
    log("\n".join(md[5:9]))
    (logs / f"{tag}_console.txt").write_text("\n".join(LOG_LINES) + "\n", encoding="utf-8")
    log(f"\nsaved: mutation/logs/{tag}_results.csv, {tag}_summary.md, {tag}_console.txt; diffs in mutation/diffs/")


if __name__ == "__main__":
    main()
