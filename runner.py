#!/usr/bin/env python3
"""Run benchmark prompts against up to two OpenAI-compatible endpoints concurrently.

Usage: python runner.py endpoints.json [--prompts 01,reason_] [--tags webgl,reasoning] [--repeats N]
                                       [--repair N] [--out results]
Stdlib only. Each endpoint processes its work sequentially (one request at a time, so timings
are clean); the two endpoints run in parallel with each other.

Work items are the prompt files (prompts/*.md) plus the short tasks in suites/*.json.

Multi-turn:
  * Scripted: a prompt file may contain several turns separated by a line `<!-- turn -->`.
    Each turn is scored (tests/<prompt>/check_t<N>.py, falling back to check.py).
  * Repair: --repair N (or "repair": N in the config / `<!-- repair: N -->` in a prompt) feeds
    failing check names back to the model for up to N extra rounds per turn.
  * Compaction: when the conversation would exceed compact_at * context_tokens, the model is
    asked to summarize it and the conversation restarts from that summary. Counted and timed.
"""
import argparse, csv, hashlib, json, os, re, subprocess, sys, threading, time, urllib.request
from datetime import datetime
from pathlib import Path

import suite_tools
import suites

ROOT = Path(__file__).parent
HDR = re.compile(r"^<!--\s*([\w-]+)\s*:\s*(.*?)\s*-->[ \t]*\r?\n")
TASKS = suites.load_tasks()      # short tasks from suites/*.json, run like prompt files
TURN_SPLIT = re.compile(r"^<!--\s*turn\s*-->[ \t]*$", re.M)
EXT = {"python": "py", "py": "py", "javascript": "js", "js": "js", "typescript": "ts", "ts": "ts",
       "c": "c", "cpp": "cpp", "c++": "cpp", "rust": "rs", "go": "go", "java": "java",
       "csharp": "cs", "html": "html", "bash": "sh", "sh": "sh"}
COMPACT_PROMPT = ("Our conversation is nearing the context limit. Write a summary so that work can "
                  "continue from your summary alone: the task requirements, decisions made, any "
                  "open problems, and the COMPLETE current contents of the latest solution file "
                  "verbatim in a code block.")

# results.csv: one row per conversation (a single-turn prompt is a 1-turn conversation).
# ttft_s / prompt_tps are from turn 1 (cold prefill) so they compare across prompts.
FIELDS = ["run_id", "endpoint", "model", "gpu", "vram_gb", "system_ram_gb", "hw_notes", "context_tokens", "reasoning_effort",
          "prompt", "category", "lang", "tags", "tier", "repeat", "ok", "error",
          "turns", "turns_to_pass", "turn_scores", "tests_passed", "tests_total", "score", "extracted",
          "ttft_s", "ttft_mean_s", "total_s", "prompt_tps", "decode_tps", "tps_source",
          "prompt_tokens", "completion_tokens", "peak_context_tokens",
          "compactions", "compaction_s", "server_truncations", "finish_reason"]
# turns.csv: one row per request (turns, repair rounds, compaction calls, and kind "tool" for
# each further request of an agent's tool loop; the turn's score is on its last request).
TURN_FIELDS = ["run_id", "endpoint", "prompt", "repeat", "turn", "kind", "ttft_s", "total_s",
               "decode_s", "prompt_tokens", "completion_tokens", "prompt_tps", "decode_tps",
               "tps_source", "context_tokens_used", "tests_passed", "tests_total", "finish_reason"]


# ---------------------------------------------------------------- prompt files
def parse_prompt(path):
    """Leading `<!-- key: value -->` lines are metadata (lang, tags, tier, preamble, repair)
    and are stripped. Returns (meta, [turn texts]). Also accepts a suite task."""
    if isinstance(path, suites.Task):
        return path.meta, [path.d["prompt"]]
    body, meta = path.read_text(encoding="utf-8"), {}
    while (m := HDR.match(body)):
        meta[m.group(1)] = m.group(2)
        body = body[m.end():]
    meta.setdefault("lang", "python")
    meta.setdefault("category", "coding")
    turns = [t.strip("\n") for t in TURN_SPLIT.split(body) if t.strip()]
    if meta.get("base"):        # `<!-- base: 09_falling_sand -->`: start from another prompt's turns, then add ours
        bmeta, bturns = parse_prompt(path.parent / (meta["base"] + ".md"))
        for k, v in bmeta.items():
            meta.setdefault(k, v)
        turns = bturns + turns
    return meta, turns


def first_turn_text(meta, text):
    if meta.get("preamble") == "none":
        return text
    lang = {"html": "html", "webgl": "html", "node": "node", "js": "node"}.get(meta["lang"], "python")
    return (ROOT / f"preamble.{lang}.md").read_text(encoding="utf-8") + "\n" + text


# ---------------------------------------------------------------- HTTP
def http_json(url, headers, body=None, timeout=30):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def server_info(ep):
    """Best-effort model/server details for the saved results."""
    h = {"Authorization": "Bearer " + ep.get("api_key", "none")}
    info, base = {}, ep["base_url"].rstrip("/")
    root = re.sub(r"/v1$", "", base)
    for key, url in (("models", base + "/models"), ("llama_props", root + "/props")):
        try:
            info[key] = http_json(url, h, timeout=5)
        except Exception:
            pass
    return info


def stream_chat(ep, messages, cfg, tools=None):
    """Streams one completion. TTFT = request sent -> first content/reasoning/tool-call token."""
    body = {"model": ep["model"], "messages": messages, "temperature": cfg["temperature"],
            "max_tokens": cfg["max_tokens"], "stream": True,
            "stream_options": {"include_usage": True}}
    if tools:
        body["tools"] = tools
    body.update(ep.get("extra_body", {}))
    headers = {"Content-Type": "application/json",
               "Authorization": "Bearer " + ep.get("api_key", "none")}
    req = urllib.request.Request(ep["base_url"].rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(), headers=headers)
    t0 = time.perf_counter()
    first = last = None
    text, reason, usage, timings, finish, trunc = [], [], {}, {}, None, 0
    calls = {}                                      # index -> tool call, assembled from deltas
    with urllib.request.urlopen(req, timeout=cfg.get("timeout", 1800)) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            ev = json.loads(data)
            usage = ev.get("usage") or usage
            timings = ev.get("timings") or timings          # llama.cpp
            for ch in ev.get("choices") or []:
                d = ch.get("delta") or {}
                piece = d.get("content") or ""
                rc = d.get("reasoning_content") or d.get("reasoning") or ""
                if rc:
                    reason.append(rc)
                tcs = d.get("tool_calls") or []
                for tc in tcs:
                    slot = calls.setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                    fn = tc.get("function") or {}
                    slot["id"] = tc.get("id") or slot["id"]
                    slot["name"] = fn.get("name") or slot["name"]
                    slot["arguments"] += fn.get("arguments") or ""
                if piece or rc or tcs:                      # thinking tokens count as first token
                    now = time.perf_counter()
                    first = first or now
                    last = now
                text.append(piece)
                finish = ch.get("finish_reason") or finish
            if ev.get("truncated") or timings.get("truncated"):
                trunc += 1
    return dict(tool_calls=[calls[i] for i in sorted(calls)], text="".join(text), reasoning="".join(reason), usage=usage, timings=timings, finish=finish, trunc=trunc,
                t0=t0, first=first, last=last, end=time.perf_counter())


def rnd(x, n):
    return None if x is None else round(x, n)


def metrics(m):
    u, tm = m["usage"], m["timings"]
    ptok = u.get("prompt_tokens") or tm.get("prompt_n")
    ctok = u.get("completion_tokens") or tm.get("predicted_n")
    ttft = (m["first"] - m["t0"]) if m["first"] else None
    decode_s = (m["last"] - m["first"]) if m["first"] and m["last"] else None
    if tm.get("prompt_per_second") and tm.get("predicted_per_second"):   # server-reported, exact
        ptps, dtps, src = tm["prompt_per_second"], tm["predicted_per_second"], "server"
    else:                                                                # client-derived
        ptps = ptok / ttft if ptok and ttft else None
        dtps = (ctok - 1) / decode_s if ctok and decode_s else None
        src = "client"
    return dict(ttft=ttft, total=m["end"] - m["t0"], decode_s=decode_s, ptok=ptok, ctok=ctok,
                ptps=ptps, dtps=dtps, src=src, finish=m["finish"], trunc=m["trunc"])


# ---------------------------------------------------------------- code + tests
def extract_code(text, bare_html=False):
    """First fenced block. Returns (lang, code) or (None, None). With bare_html, a reply that is
    nothing but a complete HTML document counts too (verbatim prompts may not ask for a fence)."""
    mt = re.search(r"```([\w+#-]*)[^\n]*\n(.*?)```", text, re.S)
    if mt:
        return mt.group(1).lower(), mt.group(2)
    if bare_html and re.fullmatch(r"\s*(<!doctype html|<html)\b.*</html>\s*", text, re.S | re.I):
        return "html", text.strip() + "\n"
    return None, None


def run_tests(prompt_name, outdir, turn):
    """tests/<prompt>/check_t<turn>.py (else check.py) <outdir> prints JSON
    {"passed": n, "total": n, "detail": {name: bool}}. Suite tasks are scored from
    <outdir>/response.txt instead. Writes check.json; returns (passed, total, failed_names)."""
    if prompt_name in TASKS:
        tf = outdir / "tools.json"
        calls = json.loads(tf.read_text(encoding="utf-8"))["calls"] if tf.exists() else []
        j = suites.score(TASKS[prompt_name], (outdir / "response.txt").read_text(encoding="utf-8"), calls)
        (outdir / "check.json").write_text(json.dumps(j), encoding="utf-8")
        return j["passed"], j["total"], [k for k, v in j["detail"].items() if not v]
    d = ROOT / "tests" / prompt_name
    check = d / f"check_t{turn}.py"
    if not check.exists():
        check = d / "check.py"
    if not check.exists():
        return None, None, []
    try:
        p = subprocess.run([sys.executable, str(check), str(outdir)], capture_output=True,
                           text=True, timeout=180)
        j = json.loads(p.stdout.strip().splitlines()[-1])
        (outdir / "check.json").write_text(json.dumps(j), encoding="utf-8")
        failed = [k for k, v in (j.get("detail") or {}).items() if not v]
        return j["passed"], j["total"], failed
    except Exception as e:
        (outdir / "check_error.txt").write_text(str(e))
        return 0, None, []


def read_score(outdir, passed, total):
    """0-1 score of a turn: the check's own weighted "score" if it gives one, else passed/total."""
    try:
        return json.loads((outdir / "check.json").read_text(encoding="utf-8"))["score"]
    except Exception:
        return round(passed / total, 3) if total else None


def repair_message(passed, total, failed):
    if failed:
        what = "These automated checks failed: " + ", ".join(failed) + "."
    else:
        what = f"{total - passed} of {total} automated checks failed."
    return (what + " Fix the problems and reply with the complete corrected file in a single "
            "fenced code block, with no other text.")


def agent_loop(ep, messages, cfg, task):
    """One user turn: request, and while an agent task's model keeps calling tools, run them and
    ask again (at most max_turns requests). Appends the exchange to `messages`.
    Returns (requests, calls made, transcript, final answer text)."""
    spec = task.d if task else {}
    tools, impls = spec.get("tools"), spec.get("tool_impls")
    limit = spec.get("max_turns", 1) if impls else 1
    requests, calls, transcript = [], [], []
    while True:
        m = stream_chat(ep, messages, cfg, tools)
        requests.append(m)
        asked = m["tool_calls"]
        if not asked:
            messages.append({"role": "assistant", "content": m["text"]})
            return requests, calls, transcript, m["text"]
        asked = [{**c, "id": c["id"] or f"call_{len(calls) + i}"} for i, c in enumerate(asked)]
        calls += asked
        results = [suite_tools.execute(impls, c["name"], c["arguments"]) if impls else None for c in asked]
        transcript += [{"request": len(requests), "name": c["name"], "arguments": c["arguments"],
                        "result": r} for c, r in zip(asked, results)]
        if not impls:                               # single-shot tool task: the call is the answer
            return requests, calls, transcript, m["text"]
        msg = {"role": "assistant", "tool_calls": [
            {"id": c["id"], "type": "function",
             "function": {"name": c["name"], "arguments": c["arguments"]}} for c in asked]}
        if m["text"]:
            msg["content"] = m["text"]
        messages.append(msg)
        messages += [{"role": "tool", "tool_call_id": c["id"], "content": r} for c, r in zip(asked, results)]
        if len(requests) >= limit:                  # still calling tools: no final answer
            return requests, calls, transcript, ""


def est_tokens(text):
    return int(len(text) / 3.2) + 8


# ---------------------------------------------------------------- conversation
def run_conversation(ep, pf, rep, cfg, run_dir, run_id, hw):
    meta, turns = parse_prompt(pf)
    name = pf.stem
    outdir = run_dir / ep["name"] / f"{name}_r{rep}"
    outdir.mkdir(parents=True, exist_ok=True)
    ctx = int(ep.get("context_tokens", cfg.get("context_tokens", 32768)))
    compact_at = float(ep.get("compact_at", cfg.get("compact_at", 0.8)))
    repair = int(meta.get("repair", cfg.get("repair", 0)))
    row = dict.fromkeys(FIELDS)
    row.update(run_id=run_id, endpoint=ep["name"], model=ep["model"], gpu=hw.get("gpu"), vram_gb=hw.get("vram_gb"),
               system_ram_gb=hw.get("system_ram_gb"), hw_notes=hw.get("notes"), context_tokens=ctx,
               reasoning_effort=str(ep.get("extra_body", {}).get("reasoning_effort", "default")),
               prompt=name, category=meta["category"], lang=meta["lang"], tags=meta.get("tags"), tier=meta.get("tier"),
               repeat=rep, ok=False, turns=0, compactions=0, compaction_s=0.0,
               server_truncations=0)
    trows, calls, scores = [], [], []
    system = [{"role": "system", "content": meta["system"]}] if meta.get("system") else []
    if "temperature" in meta:                       # suite tasks set their own
        cfg = {**cfg, "temperature": meta["temperature"]}
    if isinstance(pf, suites.Task):
        repair = 0                                  # repair rounds are for code files
    messages, last_ctx, final = list(system), 0, (None, None)
    task_spec = pf.d if isinstance(pf, suites.Task) else {}
    t_start = time.perf_counter()

    def record(kind, turn, mm, ctx_used, passed=None, total=None):
        trows.append(dict(run_id=run_id, endpoint=ep["name"], prompt=name, repeat=rep, turn=turn,
                          kind=kind, ttft_s=rnd(mm["ttft"], 3), total_s=rnd(mm["total"], 3),
                          decode_s=rnd(mm["decode_s"], 3), prompt_tokens=mm["ptok"],
                          completion_tokens=mm["ctok"], prompt_tps=rnd(mm["ptps"], 1),
                          decode_tps=rnd(mm["dtps"], 1), tps_source=mm["src"],
                          context_tokens_used=ctx_used, tests_passed=passed, tests_total=total,
                          finish_reason=mm["finish"]))
        calls.append(mm)

    try:
        for ti, raw in enumerate(turns, 1):
            user = first_turn_text(meta, raw) if ti == 1 else raw
            if task_spec.get("filler"):     # unique first line: a prompt cache must not skip the timed work
                user = f"Log export {run_id}-{rep}\n{user}"
            rounds = 0
            while True:
                # compaction: would this request overflow the context budget?
                if len(messages) > len(system) and last_ctx + est_tokens(user) > compact_at * ctx:
                    cm = stream_chat(ep, messages + [{"role": "user", "content": COMPACT_PROMPT}], cfg)
                    mm = metrics(cm)
                    record("compaction", ti, mm, (mm["ptok"] or 0) + (mm["ctok"] or 0))
                    row["compactions"] += 1
                    row["compaction_s"] += mm["total"]
                    (outdir / f"compaction_{row['compactions']}.txt").write_text(cm["text"], encoding="utf-8")
                    messages = list(system)
                    user = f"Summary of our conversation so far:\n{cm['text'].strip()}\n\n---\n{user}"
                messages.append({"role": "user", "content": user})
                task = pf if isinstance(pf, suites.Task) else None
                requests, tool_calls, transcript, answer = agent_loop(ep, messages, cfg, task)
                mms = [metrics(x) for x in requests]
                kind = "task" if rounds == 0 else "repair"
                for i, x in enumerate(mms[:-1]):    # requests that ended in tool calls
                    record(kind if i == 0 else "tool", ti, x, (x["ptok"] or 0) + (x["ctok"] or 0))
                mm = mms[-1]
                last_ctx = (mm["ptok"] or 0) + (mm["ctok"] or 0)
                row["server_truncations"] += sum(x["trunc"] for x in mms)
                tdir = outdir / (f"t{ti}" if rounds == 0 else f"t{ti}_repair{rounds}")
                tdir.mkdir(exist_ok=True)
                (tdir / "response.txt").write_text(answer, encoding="utf-8")
                reasoning = "\n\n--- next request ---\n\n".join(x["reasoning"] for x in requests if x["reasoning"])
                if reasoning:
                    (tdir / "reasoning.txt").write_text(reasoning, encoding="utf-8")
                if task and task.d.get("tools"):
                    (tdir / "tools.json").write_text(json.dumps(
                        {"calls": tool_calls, "transcript": transcript}, indent=1), encoding="utf-8")
                lang, code = extract_code(answer, meta.get("preamble") == "none")
                passed, total, failed = 0, None, []
                if code:
                    (tdir / ("solution." + EXT.get(lang, lang or "txt"))).write_text(code, encoding="utf-8")
                if code or name in TASKS:           # suite tasks are scored from the reply text
                    passed, total, failed = run_tests(name, tdir, ti)
                    row["score"] = read_score(tdir, passed, total)
                else:
                    row["score"] = None
                record(kind if len(mms) == 1 else "tool", ti, mm, last_ctx, passed, total)
                full = total is not None and passed == total
                final = (passed, total)
                row["extracted"] = bool(code)
                if rounds == 0:
                    row["turns"] += 1
                    scores.append(f"{passed}/{total}")
                else:
                    scores[-1] += f">{passed}/{total}"
                if full and ti == len(turns) and row["turns_to_pass"] is None:
                    row["turns_to_pass"] = sum(1 for t in trows if t["kind"] in ("task", "repair"))
                # stop when passed, out of repair rounds, or there is nothing to score against
                if full or rounds >= repair or (total is None and code):
                    break
                rounds += 1
                user = (repair_message(passed, total, failed) if code else
                        "Your reply had no fenced code block. Reply with the complete file in a "
                        "single fenced code block, with no other text.")
        row["ok"] = True
    except Exception as e:
        row["error"] = repr(e)[:300]

    row["total_s"] = rnd(time.perf_counter() - t_start, 3)
    row["compaction_s"] = rnd(row["compaction_s"], 3)
    task = [(c, t) for c, t in zip(calls, trows) if t["kind"] != "compaction"]
    if task:
        c0 = task[0][0]
        row.update(ttft_s=rnd(c0["ttft"], 3), prompt_tps=rnd(c0["ptps"], 1), tps_source=c0["src"],
                   finish_reason=task[-1][0]["finish"])
        tt = [c["ttft"] for c, _ in task if c["ttft"] is not None]
        row["ttft_mean_s"] = rnd(sum(tt) / len(tt), 3) if tt else None
        tok = sum(c["ctok"] or 0 for c in calls)
        dsec = sum(c["ctok"] / c["dtps"] for c in calls if c["dtps"] and c["ctok"])
        row["decode_tps"] = rnd(tok / dsec, 1) if dsec else None   # token-weighted over all calls
        row["prompt_tokens"] = sum(c["ptok"] or 0 for c in calls)
        row["completion_tokens"] = tok
        row["peak_context_tokens"] = max((t["context_tokens_used"] or 0) for t in trows)
    row["turn_scores"] = ";".join(scores)
    row["tests_passed"], row["tests_total"] = final
    (outdir / "result.json").write_text(json.dumps(row, indent=1))
    return row, trows


def prompt_hash(p):
    meta, turns = parse_prompt(p)
    text = chr(10).join(([meta["system"]] if meta.get("system") else []) + turns)
    return hashlib.sha1(text.encode()).hexdigest()[:10]


def worker(ep, prompts, cfg, run_dir, run_id, writers, files, lock):
    hw = ep.get("hardware", {})
    for rep in range(1, cfg["repeats"] + 1):
        for pf in prompts:
            row, trows = run_conversation(ep, pf, rep, cfg, run_dir, run_id, hw)
            with lock:
                writers[0].writerow(row)
                for t in trows:
                    writers[1].writerow(t)
                for f in files:                 # keep finished rows if the run is stopped
                    f.flush()
                print(f"[{ep['name']}] {row['prompt']} r{rep}: ok={row['ok']} turns={row['turns']} "
                      f"total={row['total_s']}s ttft={row['ttft_s']}s dec={row['decode_tps']} t/s pp={row['prompt_tps']} t/s "
                      f"tests={row['tests_passed']}/{row['tests_total']} compactions={row['compactions']} "
                      f"{row['error'] or ''}", flush=True)


def write_report(run_dir):
    """Save report.py's summary and per-task times as <run_dir>/report.txt. A failure is only
    reported: the run's results are already on disk."""
    p = subprocess.run([sys.executable, str(ROOT / "report.py"), str(run_dir), "--by", "category"],
                       capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if p.returncode:
        print("report failed:", p.stderr.strip()[-300:])
        return
    (run_dir / "report.txt").write_text(p.stdout, encoding="utf-8")
    print("report ->", run_dir / "report.txt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--prompts", help="comma list of name prefixes, e.g. 01,03 or reason_,code_sql")
    ap.add_argument("--tags", help="comma list; matches lang, category or tags, e.g. webgl,coding,reasoning")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--repair", type=int, help="max repair rounds per turn (feed failures back)")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    if a.repeats:
        cfg["repeats"] = a.repeats
    if a.repair is not None:
        cfg["repair"] = a.repair
    cfg.setdefault("repeats", 1)
    eps = cfg["endpoints"]
    if not 1 <= len(eps) <= 2:
        sys.exit("config needs 1 or 2 endpoints")
    prompts = sorted((ROOT / "prompts").glob("*.md")) + list(TASKS.values())
    if a.prompts:
        want = a.prompts.split(",")
        prompts = [p for p in prompts if any(p.stem.startswith(w) for w in want)]
    if a.tags:
        want = set(a.tags.split(","))

        def hit(p):
            m, _ = parse_prompt(p)
            return want & ({m["lang"], m["category"]} | {x.strip() for x in m.get("tags", "").split(",")})
        prompts = [p for p in prompts if hit(p)]
    if not prompts:
        sys.exit("no prompts selected")
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path(a.out) / run_id
    run_dir.mkdir(parents=True)
    infos = {e["name"]: server_info(e) for e in eps}
    (run_dir / "run_meta.json").write_text(json.dumps(
        {"run_id": run_id, "settings": {k: v for k, v in cfg.items() if k != "endpoints"},
         "prompts": [p.stem for p in prompts],
         "prompt_hashes": {p.stem: prompt_hash(p) for p in prompts},
         "endpoints": [{**e, "api_key": "***", "server_info": infos[e["name"]]} for e in eps]},
        indent=1))
    lock = threading.Lock()
    with open(run_dir / "results.csv", "w", newline="", encoding="utf-8") as f1, \
         open(run_dir / "turns.csv", "w", newline="", encoding="utf-8") as f2:
        w1, w2 = csv.DictWriter(f1, FIELDS), csv.DictWriter(f2, TURN_FIELDS)
        w1.writeheader(); w2.writeheader()
        f1.flush(); f2.flush()
        ts = [threading.Thread(target=worker, args=(e, prompts, cfg, run_dir, run_id, (w1, w2), (f1, f2), lock))
              for e in eps]
        [t.start() for t in ts]; [t.join() for t in ts]
    write_report(run_dir)
    print("done ->", run_dir)


if __name__ == "__main__":
    main()
