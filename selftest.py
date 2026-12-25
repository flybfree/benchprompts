#!/usr/bin/env python3
"""Validate the test suite itself: every check.py must give full marks on tests/<p>/reference/
and not crash (score 0) on an empty dir. Every suite task must give full marks to its reply in
suites/reference/ and zero to an empty reply. Run this after adding or editing tests."""
import json, subprocess, sys, tempfile
from pathlib import Path
import suites
import runner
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
refs = {}
for f in sorted((suites.SUITE_DIR / "reference").glob("*.json")):
    refs.update(json.loads(f.read_text(encoding="utf-8")))

def run_reference(task, ref):
    """A string reference is scored directly. A list is a scripted model, one entry per request
    ({"text"} and/or {"tool_calls"}), played through the real runner and tool loop."""
    if isinstance(ref, str):
        return suites.score(task, ref)
    script = iter(ref)
    def fake(ep, messages, cfg, tools=None):
        step = next(script)
        calls = [{"id": "", "name": c["name"], "arguments": json.dumps(c["arguments"])} for c in step.get("tool_calls", [])]
        return dict(text=step.get("text", ""), reasoning="", tool_calls=calls, usage={}, timings={}, finish="stop",
                    trunc=0, t0=0.0, first=0.1, last=0.2, end=0.3)
    real, runner.stream_chat = runner.stream_chat, fake
    try:
        with tempfile.TemporaryDirectory() as tmp:
            row, _ = runner.run_conversation({"name": "ref", "model": "ref"}, task, 1,
                                             {"temperature": 0, "max_tokens": 1}, Path(tmp), "selftest", {})
            if not row["ok"]:
                return {"score": -1, "notes": row["error"]}
            assert next(script, None) is None, f"{task.stem}: scripted replies left over"
            return json.loads((Path(tmp) / "ref" / f"{task.stem}_r1" / "t1" / "check.json").read_text(encoding="utf-8"))
    finally:
        runner.stream_chat = real

counts = {}
for name, task in suites.load_tasks().items():
    r = run_reference(task, refs.get(name, ""))
    ok = r["score"] == 1.0 and suites.score(task, "")["score"] == 0.0
    c = counts.setdefault(task.category, [0, 0]); c[0] += ok; c[1] += 1
    if not ok:
        bad += 1; print(f"FAIL suite {name}: reference {r['score']}", r["notes"])
for cat, (good, n) in counts.items():
    print(f"{'OK  ' if good == n else 'FAIL'} suite {cat}: {good}/{n} tasks (reference 1.0, empty 0.0)")
import suite_checks
SQL = suites.load_tasks()["code_sql"].d["checks"][0]
Q = ("SELECT c.name, SUM(o.total) t FROM orders o JOIN customers c ON c.id=o.customer_id "
     "WHERE o.created_at >= {} AND o.created_at < {} GROUP BY c.id ORDER BY t DESC LIMIT 5")
SIX = {"type": "word_count", "min": 6, "max": 6}
cases = [   # (label, reply, check, expected score): fair replies that were once marked down, and near misses
    ("spaced dash is not a word", "My mother's voicemail — I never deleted.", SIX, 1.0),
    ("markdown marks are not words", "** Packed boxes. Last hug. Quiet house. **", SIX, 1.0),
    ("numbers are words", "Gate 9. Last hug. Quiet house.", SIX, 1.0),
    ("seven words still fail", "Packed the boxes. Last hug. Quiet house.", SIX, 0.0),
    ("typed date literals", Q.format("DATE '2024-01-01'", "date '2025-01-01'"), SQL, 1.0),
    ("typed timestamp literals", Q.format("TIMESTAMP '2024-01-01 00:00:00'", "TIMESTAMP '2025-01-01 00:00:00'"), SQL, 1.0),
    ("wrong year still marked down", Q.format("DATE '2023-01-01'", "DATE '2024-01-01'"), SQL, None),
    ("EXTRACT(YEAR FROM x)", Q.replace("o.created_at >= {} AND o.created_at < {}",
                                       "extract (year from o.created_at) = 2024"), SQL, 1.0),
    ("EXTRACT wrong year", Q.replace("o.created_at >= {} AND o.created_at < {}",
                                     "EXTRACT(YEAR FROM o.created_at) = 2023"), SQL, None),
]
POEM = "a\nb\n\nc\nd\n\ne\nf\n\ng\nh"
FOUR = {"type": "stanza_count", "n": 4}
TASKS = suites.load_tasks()
SIX_S = {"type": "sentence_count", "n": 2}
cases += [
    ("bold title is not a stanza", "**First Snow**\n\n" + POEM, FOUR, 1.0),
    ("heading title is not a stanza", "## First Snow, Elevation 7,400\n\n" + POEM, FOUR, 1.0),
    ("a fifth stanza still counts", POEM + "\n\ni\nj", FOUR, 0.75),
    ("a title does not make up a missing stanza", "*Snow*\n\na\n\nb\n\nc", FOUR, 0.75),
    ("decimal point does not end a sentence", "It has a 1.4-inch screen. It costs $3.50.", SIX_S, 1.0),
    ("a number can still end a sentence", "It launched in 2024. It sold out.", SIX_S, 1.0),
    ("private counts as privacy", "It keeps data private, cuts cost, uses quantization and batching; benchmark it.",
     TASKS["sum_article"].d["checks"][1], 1.0),
    ("own hardware counts as local", "Running models on your own hardware means weighing size against speed.",
     TASKS["sum_tldr"].d["checks"][1], 1.0),
    ("cloud summary still marked down", "Models in the cloud need hardware and a benchmark.",
     TASKS["sum_tldr"].d["checks"][1], None),
]
for label, text, spec, want in cases:
    s, note = suite_checks.run_check(text, spec)
    ok = abs(s - want) < 1e-9 if want is not None else s < 1.0
    bad += not ok
    print(f"{'OK  ' if ok else 'FAIL'} case {label}: {s:.2f} ({note})")
ANS = {"type": "answer_match", "answers": ["7350"]}
for label, text, want in [
    ("boxed answer before a closing bracket", "so\n\\[\n\\boxed{7350}\n\\]", 1.0),
    ("boxed answer with a thousands separator", "$$\\boxed{7{,}350}$$", 1.0),
    ("wrong boxed answer still fails", "7350 appears here\n\\[\n\\boxed{70}\n\\]", 0.0),
    ("an early box does not override the final line", "\\boxed{70}\nso the total is\n7350", 1.0),
]:
    s, note = suite_checks.CHECKS["answer_match"](text, ANS)
    bad += s != want
    print(f"{'OK  ' if s == want else 'FAIL'} case {label}: {s:.2f} ({note})")
DOC = "<!DOCTYPE html>\n<html><body></body></html>"
for label, got, want in [
    ("bare HTML accepted for a verbatim prompt", runner.extract_code(DOC, True)[0], "html"),
    ("bare HTML rejected when a fence was asked for", runner.extract_code(DOC)[0], None),
    ("cut-off HTML rejected", runner.extract_code("<!DOCTYPE html>\n<html><body>", True)[0], None),
]:
    bad += got != want
    print(f"{'OK  ' if got == want else 'FAIL'} case {label}")
sys.exit(1 if bad else 0)
