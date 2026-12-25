#!/usr/bin/env python3
"""Summarize runs: python report.py results/<run_id> [more runs] [--by category|lang|tags|tier|prompt]
Models are only compared with other models on the same machine (the server they ran on), so the report
has one block per machine. Each block has per-model means (test pass rate, TTFT, prompt t/s, decode t/s,
total s, compactions), then the time spent on every task, one column per model:
  total_s  wall time of the task, including running its checks
  model_s  time spent in model requests only (from turns.csv)
Both are summed over repeats, then averaged over the runs that include the task."""
import csv, re, sys
from collections import defaultdict
from pathlib import Path

from dashboard import add_machine, add_model_time, drop_short_prompt_tps, load_meta

args = sys.argv[1:]
by = "lang"
if "--by" in args:
    i = args.index("--by")
    by = args[i + 1]
    del args[i:i + 2]
if not args:
    sys.exit(__doc__)
rows = []
for d in map(Path, args):
    rs = list(csv.DictReader(open(d / "results.csv", encoding="utf-8")))
    drop_short_prompt_tps(d, rs)
    add_model_time(d, rs)
    add_machine(load_meta(d), rs)
    for r in rs:
        r["run"] = d.name
    rows += rs

# a model's name, plus its reasoning effort or engine if it was run with several on the same machine
engine = lambda r: (re.findall(r"engine:\s*([^,;]+)", r.get("hw_notes") or "", re.I) or ["unknown"])[0].strip()
traits = (lambda r: r.get("reasoning_effort") or "default", engine)
variants = defaultdict(set)
for r in rows:
    for i, t in enumerate(traits):
        variants[(r["machine"], r["model"], i)].add(t(r))
for r in rows:
    r["series"] = " · ".join([r["model"]] + [t(r) for i, t in enumerate(traits) if len(variants[(r["machine"], r["model"], i)]) > 1])

f = lambda x: float(x) if x not in ("", None) else None
mean = lambda v: sum(v) / len(v) if v else None
fmt = lambda v, n=1: "-" if v is None else f"{v:.{n}f}"


def summary(own):
    groups = defaultdict(list)
    for r in own:
        keys = [t.strip() for t in r["tags"].split(",")] if by == "tags" and r["tags"] else [r.get(by) or "-"]
        for k in keys:
            groups[(k, r["series"])].append(r)
    w = max([len("model")] + [len(s) for _, s in groups]) + 2
    kw = max([len(by)] + [len(k) for k, _ in groups]) + 2
    print(f"{by:<{kw}}{'model':<{w}}{'n':>3} {'fail':>4} {'turns':>5} {'ttp':>4} {'pass%':>6} {'ttft_s':>7} {'pp_t/s':>8} {'dec_t/s':>8} {'total_s':>8} {'compact':>7}")
    for (k, series), rs in sorted(groups.items()):
        ok = [r for r in rs if r["ok"] == "True"]
        # weighted score where the run recorded one, else the fraction of checks passed
        sc = [f(r["score"]) if r.get("score") else f(r["tests_passed"]) / f(r["tests_total"]) for r in ok if r.get("score") or f(r["tests_total"])]
        col = lambda c: [f(r[c]) for r in ok if f(r.get(c)) is not None]
        print(f"{k:<{kw}}{series:<{w}}{len(rs):>3} {len(rs) - len(ok):>4} {fmt(mean(col('turns'))):>5} {fmt(mean(col('turns_to_pass'))):>4} "
              f"{fmt(mean(sc) * 100 if sc else None):>6} {fmt(mean(col('ttft_s')), 2):>7} {fmt(mean(col('prompt_tps'))):>8} "
              f"{fmt(mean(col('decode_tps'))):>8} {fmt(mean(col('total_s'))):>8} {fmt(mean(col('compactions')), 0):>7}")


def times(own):
    """Total time per task: every row counts, failed ones too (the time was still spent)."""
    series = sorted({r["series"] for r in own})
    cells = defaultdict(lambda: defaultdict(list))  # (task, series) -> run -> rows
    for r in own:
        cells[(r["prompt"], r["series"])][r["run"]].append(r)

    def per_run(key, col):
        if key not in cells:
            return None
        return mean([sum(f(r[col]) or 0 for r in rs) for rs in cells[key].values()])

    attempts = lambda key: mean([len(rs) for rs in cells[key].values()]) if key in cells else 0
    tasks = sorted({r["prompt"] for r in own})
    uneven = [t for t in tasks if len({attempts((t, s)) for s in series}) > 1]
    w = max([len("all tasks *")] + [len(t) + 2 for t in tasks]) + 2
    print("\nTotal time per task (seconds)")
    for i, s in enumerate(series, 1):
        print(f"  [{i}] {s}")
    print(f"{'task':<{w}}" + "".join(f"{f'[{i}] total_s':>14}{'model_s':>9}" for i in range(1, len(series) + 1)))
    for t in tasks:
        print(f"{t + (' *' if t in uneven else ''):<{w}}"
              + "".join(f"{fmt(per_run((t, s), 'total_s')):>14}{fmt(per_run((t, s), 'model_s')):>9}" for s in series))
    total = lambda s, col: sum(per_run((t, s), col) or 0 for t in tasks)
    print(f"{'all tasks' + (' *' if uneven else ''):<{w}}"
          + "".join(f"{fmt(total(s, 'total_s')):>14}{fmt(total(s, 'model_s')):>9}" for s in series))
    if uneven:
        print("* the columns differ in tasks run or attempts per run, so do not compare these lines directly")


for n, machine in enumerate(sorted({r["machine"] for r in rows})):
    own = [r for r in rows if r["machine"] == machine]
    print(("\n" if n else "") + f"=== {machine}  ({', '.join(sorted({r['endpoint'] for r in own}))}) ===")
    summary(own)
    times(own)
