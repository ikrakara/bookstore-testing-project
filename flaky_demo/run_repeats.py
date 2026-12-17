"""Repeat a demo test file N times, each run in a different (seeded) test order, and log outcomes.

Usage (from bookstore_project/, venv active):
    python flaky_demo/run_repeats.py flaky_demo/before/demo_order_dependent.py --runs 10
    python flaky_demo/run_repeats.py flaky_demo/after/demo_order_independent.py --runs 10
Options:
    --runs N        number of repetitions (default 10; the brief requires at least 10)
    --seed-base S   run i uses seed S+i (default 0), so every order is reproducible
    --order fixed   keep the file's own order every run (shows a "stable" failure or pass)

Each run executes the tests in a shuffled order given explicitly on the pytest
command line. Output: flaky_demo/results/<file stem>.csv (run, seed, order, passed,
failed, failing tests, outcome) and <file stem>.md (summary table + per-test counts).
Demo files are named demo_*.py, so the normal suite (testpaths = tests) never collects them.
"""
import argparse
import csv
import datetime
import os
import pathlib
import platform
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent


def collect(target):
    proc = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", target],
                          cwd=ROOT, capture_output=True, text=True)
    ids = [ln.strip() for ln in proc.stdout.splitlines() if "::" in ln]
    if not ids:
        sys.exit(f"no tests collected from {target}:\n{proc.stdout}{proc.stderr}")
    return ids


def run_once(order):
    with tempfile.TemporaryDirectory() as tmp:
        junit = os.path.join(tmp, "junit.xml")
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        f"--junitxml={junit}", *order], cwd=ROOT, capture_output=True, text=True)
        results = {}
        for case in ET.parse(junit).getroot().iter("testcase"):
            bad = case.find("failure") is not None or case.find("error") is not None
            results[case.get("name")] = "failed" if bad else "passed"
        return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--seed-base", type=int, default=0)
    ap.add_argument("--order", choices=["shuffle", "fixed"], default="shuffle")
    args = ap.parse_args()

    target = pathlib.Path(args.target).as_posix()
    ids = collect(target)
    names = [i.split("::")[-1] for i in ids]
    out_dir = ROOT / "flaky_demo" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = pathlib.Path(target).stem
    rows, per_test = [], {n: 0 for n in names}

    for i in range(1, args.runs + 1):
        seed = args.seed_base + i
        order = list(ids)
        if args.order == "shuffle":
            random.Random(seed).shuffle(order)
        res = run_once(order)
        failed = [n for n in names if res.get(n) != "passed"]
        for n in failed:
            per_test[n] += 1
        rows.append({"run": i, "seed": seed if args.order == "shuffle" else "",
                     "order": " > ".join(o.split("::")[-1] for o in order),
                     "passed": len(names) - len(failed), "failed": len(failed),
                     "failing_tests": "; ".join(failed), "outcome": "FAIL" if failed else "PASS"})
        print(f"run {i:2}: {rows[-1]['outcome']}  order: {rows[-1]['order']}"
              + (f"  failed: {rows[-1]['failing_tests']}" if failed else ""))

    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    n_fail = sum(r["outcome"] == "FAIL" for r in rows)
    md = [f"# Repeat runs: `{target}`", "",
          f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')} | python {platform.python_version()} | "
          f"{platform.platform()} | mode {args.order}, seeds {args.seed_base + 1}..{args.seed_base + args.runs}", "",
          f"**{args.runs - n_fail}/{args.runs} runs passed, {n_fail}/{args.runs} failed.**", "",
          "| Run | Seed | Order | Passed | Failed | Failing tests | Outcome |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['run']} | {r['seed']} | {r['order']} | {r['passed']} | {r['failed']} | {r['failing_tests']} | {r['outcome']} |"
           for r in rows]
    md += ["", "| Test | Runs failed |", "|---|---|"] + [f"| {n} | {c}/{args.runs} |" for n, c in per_test.items()]
    (out_dir / f"{stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{args.runs - n_fail}/{args.runs} PASS -> saved flaky_demo/results/{stem}.csv and {stem}.md")


if __name__ == "__main__":
    main()
