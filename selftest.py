#!/usr/bin/env python3
"""Validate the test suite itself: every check.py must give full marks on tests/<p>/reference/
and not crash (score 0) on an empty dir. Run this after adding or editing tests."""
import json, subprocess, sys, tempfile
from pathlib import Path
T = Path(__file__).parent / "tests"
bad = 0
for d in sorted(p for p in T.iterdir() if (p / "check.py").exists()):
    def run(path, check):
        r = subprocess.run([sys.executable, str(check), str(path)], capture_output=True, text=True, timeout=180)
        try: return json.loads(r.stdout.strip().splitlines()[-1])
        except Exception: return {"passed": -1, "total": 0, "err": r.stderr[-300:]}
    for check in sorted(d.glob("check*.py")):
        with tempfile.TemporaryDirectory() as e:
            empty = run(e, check)
        ref = d / "reference"
        label = f"{d.name}/{check.name}"
        if ref.exists():
            r = run(ref, check); ok = r["passed"] == r["total"] > 0
            print(f"{'OK  ' if ok else 'FAIL'} {label}: reference {r['passed']}/{r['total']}  empty {empty['passed']}/{empty['total']}",
                  "" if ok else r.get("detail") or r.get("err"))
            bad += not ok
        else:
            print(f"--   {label}: no reference (static/manual); empty-dir {empty['passed']}/{empty['total']}")
sys.exit(1 if bad else 0)
