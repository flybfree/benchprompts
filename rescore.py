#!/usr/bin/env python3
"""Re-run the automated checks on saved solutions (no model calls):
    python rescore.py [results/<run_id> ...]     # default: every run
Rewrites check.json per turn and tests_passed/tests_total in results.csv + result.json.
Manual scores (scores.json) are untouched."""
import csv, json, re, sys
from pathlib import Path
import runner

runs = [Path(a) for a in sys.argv[1:]] or sorted(d for d in runner.ROOT.joinpath("results").iterdir() if d.is_dir())
for run in runs:
    f = run / "results.csv"
    if not f.exists(): continue
    rows = list(csv.DictReader(open(f, encoding="utf-8"))); fields = list(rows[0].keys()) if rows else []
    if rows and "score" not in fields: fields.insert(fields.index("tests_total") + 1, "score")
    changed = 0
    for r in rows:
        cd = run / r["endpoint"] / f"{r['prompt']}_r{r['repeat']}"
        tdirs = sorted((d for d in cd.glob("t*") if d.is_dir() and (list(d.glob("solution.*")) or r["prompt"] in runner.TASKS and (d / "response.txt").exists())), key=lambda d: [int(x or 0) for x in re.match(r"t(\d+)(?:_repair(\d+))?", d.name).groups()])
        if not tdirs: continue
        last = None
        for d in tdirs:
            turn = int(re.match(r"t(\d+)", d.name).group(1))
            p, t, _ = runner.run_tests(r["prompt"], d, turn)
            last = (p, t); r["score"] = runner.read_score(d, p, t)
        old = (r["tests_passed"], r["tests_total"])
        r["tests_passed"], r["tests_total"] = ("" if last[0] is None else last[0]), ("" if last[1] is None else last[1])
        if len(tdirs) == 1 and r["turns"] == "1":
            r["turn_scores"] = f"{last[0]}/{last[1]}"
        if old != (str(r["tests_passed"]), str(r["tests_total"])):
            changed += 1; print(f"{run.name} {r['endpoint']} {r['prompt']}: {old[0]}/{old[1]} -> {r['tests_passed']}/{r['tests_total']}")
        (cd / "result.json").write_text(json.dumps(r, indent=1))
    with open(f, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fields); w.writeheader(); w.writerows(rows)
    runner.write_report(run)          # scores may have changed
print("rescored", len(runs), "run(s)")
