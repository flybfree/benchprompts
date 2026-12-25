"""Short single-reply tasks, many per file: suites/<category>.json (ported from aibench).

    {"category": "reasoning", "description": "...", "tasks": [
      {"id": "...", "difficulty": "easy|medium|hard|expert", "system": "...", "prompt": "...",
       "temperature": 0.2, "checks": [{"type": "...", "weight": 1, ...}]}]}

"scoring": "manual" (file or task) adds the dashboard's Score view; "criteria" (file or task,
[{"id", "label", "hint"}]) is its rubric.

Each task runs like a prompt file named after its id, but is sent verbatim (no preamble) and is
scored from the reply text by suite_checks.py. Score = weighted mean of the checks (0-1);
passed/total counts the checks that scored full marks.

Tool tasks add "tools" (OpenAI tool schemas). Agent tasks also add "tool_impls" (names from
suite_tools.IMPLS) and "max_turns": the runner executes the calls and asks again until the model
answers without calling a tool, for at most max_turns requests."""
import json
import random
from pathlib import Path

import suite_checks
import suite_tools

SUITE_DIR = Path(__file__).parent / "suites"
TIER = {"easy": 1, "medium": 2, "hard": 3, "expert": 4}
LANG = {"python_func": "python", "sql_sqlite": "sql"}


class Task:
    def __init__(self, category, d):
        self.category, self.d = category, d
        self.stem = d["id"]            # same attribute a prompt file path has

    @property
    def meta(self):
        lang = next((LANG[c["type"]] for c in self.d["checks"] if c["type"] in LANG), "text")
        m = {"lang": lang, "category": self.category, "tags": self.category,
             "tier": str(TIER[self.d["difficulty"]]), "preamble": "none"}
        if self.d.get("system"):
            m["system"] = self.d["system"]
        if self.d.get("scoring"):
            m["scoring"] = self.d["scoring"]
        if "temperature" in self.d:
            m["temperature"] = self.d["temperature"]
        return m


def filler_log(spec):
    """A long, repeatable maintenance log for throughput tasks: spec["lines"] lines, with each
    spec["needles"] sentence buried at an even spacing. Same spec, same text."""
    rng = random.Random(spec.get("seed", 0))
    lines = [f"Entry {i:04d}: pump {rng.randint(1, 40)} on line {rng.randint(1, 9)} moved "
             f"{rng.randint(100, 999)} litres; status {rng.choice(['nominal', 'checked', 'steady', 'logged'])}."
             for i in range(1, spec["lines"] + 1)]
    needles = spec["needles"]
    for k, needle in enumerate(needles):
        lines.insert((k + 1) * spec["lines"] // (len(needles) + 1), needle)
    return "\n".join(lines)


def load_tasks():
    """{task id: Task}, in file then definition order."""
    out = {}
    for f in sorted(SUITE_DIR.glob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        shared = {k: s[k] for k in ("scoring", "criteria") if k in s}   # file-wide, a task may override
        for d in s["tasks"]:
            d = {**shared, **d}
            if d["id"] in out:
                raise ValueError(f"duplicate task id {d['id']} in {f.name}")
            if "filler" in d:
                d = {**d, "prompt": filler_log(d["filler"]) + "\n\n" + d["prompt"]}
            out[d["id"]] = Task(s["category"], d)
    return out


def score(task, text, calls=()):
    """`text` is the final answer, `calls` every tool call made on the way to it.
    -> {"passed", "total", "score", "detail": {check: bool}, "scores": {check: 0-1}, "notes"}"""
    detail, scores, notes, acc, weights = {}, {}, [], 0.0, 0.0
    for spec in task.d["checks"]:
        label = spec["type"]
        while label in detail:
            label += "+"
        if not text.strip() and not calls:   # an empty reply earns nothing, even for "avoid this"
            s, note = 0.0, "empty reply"
        elif spec["type"] in suite_tools.CHECKS:
            s, note = suite_tools.CHECKS[spec["type"]](list(calls), spec)
        else:
            s, note = suite_checks.run_check(text, spec)
        w = float(spec.get("weight", 1.0))
        acc, weights = acc + w * s, weights + w
        detail[label], scores[label] = s >= 0.999, round(s, 3)
        notes.append(f"{label}: {note}")
    return {"passed": sum(detail.values()), "total": len(detail),
            "score": round(acc / weights, 3) if weights else 0.0,
            "detail": detail, "scores": scores, "notes": notes}
