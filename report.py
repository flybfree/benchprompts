#!/usr/bin/env python3
"""Summarize a run: python report.py results/<run_id> [--by category|lang|tags|tier|prompt]
Prints per-endpoint means (test pass rate, TTFT, prompt t/s, decode t/s, total s, compactions)."""
import csv, sys
from collections import defaultdict
from pathlib import Path

from dashboard import drop_short_prompt_tps

args = sys.argv[1:]
by = args[args.index("--by") + 1] if "--by" in args else "lang"
rows = list(csv.DictReader(open(Path(args[0]) / "results.csv", encoding="utf-8")))
drop_short_prompt_tps(Path(args[0]), rows)
f = lambda x: float(x) if x not in ("", None) else None
groups = defaultdict(list)
for r in rows:
    keys = [t.strip() for t in r["tags"].split(",")] if by == "tags" and r["tags"] else [r.get(by) or "-"]
    for k in keys: groups[(r["endpoint"], k)].append(r)
mean = lambda v: sum(v) / len(v) if v else None
fmt = lambda v, n=1: "-" if v is None else f"{v:.{n}f}"
print(f"{'endpoint':<12}{by:<16}{'n':>3} {'fail':>4} {'turns':>5} {'ttp':>4} {'pass%':>6} {'ttft_s':>7} {'pp_t/s':>8} {'dec_t/s':>8} {'total_s':>8} {'compact':>7}")
for (ep, k), rs in sorted(groups.items()):
    ok = [r for r in rs if r["ok"] == "True"]
    # weighted score where the run recorded one, else the fraction of checks passed
    sc = [f(r["score"]) if r.get("score") else f(r["tests_passed"]) / f(r["tests_total"]) for r in ok if r.get("score") or f(r["tests_total"])]
    col = lambda c: [f(r[c]) for r in ok if f(r[c]) is not None]
    print(f"{ep:<12}{k:<16}{len(rs):>3} {len(rs) - len(ok):>4} {fmt(mean(col("turns")), 1):>5} {fmt(mean(col("turns_to_pass")), 1):>4} {fmt(mean(sc) and mean(sc) * 100 if sc else None):>6} "
          f"{fmt(mean(col('ttft_s')), 2):>7} {fmt(mean(col('prompt_tps'))):>8} {fmt(mean(col('decode_tps'))):>8} "
          f"{fmt(mean(col('total_s'))):>8} {fmt(mean(col('compactions')), 0):>7}")
