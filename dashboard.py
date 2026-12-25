#!/usr/bin/env python3
"""Build (or serve) the results dashboard.

  python dashboard.py            # writes dashboard.html next to this script, then open it
  python dashboard.py --open     # write + open in the default browser
  python dashboard.py --serve    # http://localhost:8765, regenerated on every page load; manual scores
                                 # entered in the page are saved to scores.json (static file: browser only)
                                 # (refresh to see runs that are still in progress)

The page is self-contained (all results embedded). Generated HTML solutions are shown in a
sandboxed iframe (scripts allowed, no same-origin access).
"""
import csv, json, re, sys, webbrowser
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import suites

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
MAX_FILE = 400_000  # characters per embedded file
# Below this, prompt t/s mostly measures the fixed start-up delay of a request, not processing speed.
MIN_PP_TOKENS = 2000


def read(p):
    try:
        t = Path(p).read_text(encoding="utf-8", errors="replace")
        return t if len(t) <= MAX_FILE else t[:MAX_FILE] + "\n…[truncated]"
    except Exception:
        return None


def turn_key(name):
    m = re.match(r"t(\d+)(?:_repair(\d+))?$", name)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (999, 0)


def load_conv(d):
    turns = []
    for sub in sorted((x for x in d.iterdir() if x.is_dir()), key=lambda x: turn_key(x.name)):
        sol = next(iter(sorted(sub.glob("solution.*"))), None)
        chk = read(sub / "check.json")
        tl = read(sub / "tools.json")
        turns.append({"name": sub.name, "response": read(sub / "response.txt"), "reasoning": read(sub / "reasoning.txt"),
                      "code": read(sol) if sol else None, "ext": sol.suffix[1:] if sol else None,
                      "check": json.loads(chk) if chk else None,
                      "tools": json.loads(tl)["transcript"] if tl else None})
    comps = [read(p) for p in sorted(d.glob("compaction_*.txt"))]
    return {"turns": turns, "compactions": comps}


def drop_short_prompt_tps(d, rows):
    """Blank prompt_tps where the first request's prompt was under MIN_PP_TOKENS (results.csv keeps it)."""
    first = {}
    if (d / "turns.csv").exists():
        for t in csv.DictReader(open(d / "turns.csv", encoding="utf-8")):
            if t["kind"] != "compaction":
                first.setdefault((t["endpoint"], t["prompt"], t["repeat"]), t["prompt_tokens"])
    for r in rows:
        n = first.get((r["endpoint"], r["prompt"], r["repeat"]))
        if not n or float(n) < MIN_PP_TOKENS:
            r["prompt_tps"] = ""
    return rows


def add_model_time(d, rows):
    """model_s: time spent in model requests (turns.csv), so without the time taken to run checks."""
    spent = {}
    if (d / "turns.csv").exists():
        for t in csv.DictReader(open(d / "turns.csv", encoding="utf-8")):
            key = (t["endpoint"], t["prompt"], t["repeat"])
            spent[key] = spent.get(key, 0) + float(t["total_s"] or 0)
    for r in rows:
        s = spent.get((r["endpoint"], r["prompt"], r["repeat"]))
        r["model_s"] = "" if s is None else round(s, 3)


# The graphics card identifies the machine: Prism is always the 5090 and Area51 the 4090, whatever the
# endpoint is called in the config. An unlisted card is told apart by its server address.
MACHINES = {"RTX 5090": "Prism", "RTX 4090": "Area51"}


def add_machine(meta, rows):
    """machine: the server a row ran on. Results are only ever compared within one machine; the endpoint
    names in the config are labels, and several of them can point at the same server."""
    eps = meta.get("endpoints") or meta.get("config", {}).get("endpoints") or []
    hosts = {e.get("name"): urlsplit(e.get("base_url") or e.get("url") or "").hostname for e in eps if isinstance(e, dict)}
    for r in rows:
        hw = f"{r.get('gpu') or ''} {r['vram_gb'] + 'GB' if r.get('vram_gb') else ''}".strip()
        name = MACHINES.get(r.get("gpu"))
        r["machine"] = f"{name} ({hw})" if name else " @ ".join(x for x in (hw, hosts.get(r["endpoint"])) if x) or r["endpoint"]
    return rows


def load_meta(d):
    try:
        return json.loads((d / "run_meta.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_run(d):
    rows = list(csv.DictReader(open(d / "results.csv", encoding="utf-8"))) if (d / "results.csv").exists() else []
    drop_short_prompt_tps(d, rows)
    add_model_time(d, rows)
    meta = load_meta(d)
    add_machine(meta, rows)
    convs = {}
    for r in rows:
        cd = d / r["endpoint"] / f"{r['prompt']}_r{r['repeat']}"
        if cd.exists():
            convs[f"{r['endpoint']}|{r['prompt']}|{r['repeat']}"] = load_conv(cd)
    return {"id": d.name, "meta": meta, "rows": rows, "convs": convs}


def load_scores():
    try:
        return json.loads((ROOT / "scores.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_rubrics():
    out = {}
    try:
        out["_default"] = json.loads((ROOT / "tests" / "_default_rubric.json").read_text(encoding="utf-8"))
    except Exception:
        out["_default"] = []
    for f in (ROOT / "tests").glob("*/rubric.json"):
        try:
            out[f.parent.name] = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return out


def prompt_meta():
    out = {}
    for p in (ROOT / "prompts").glob("*.md"):
        meta = dict(re.findall(r"^<!--\s*([\w-]+)\s*:\s*(.*?)\s*-->", p.read_text(encoding="utf-8"), re.M))
        out[p.stem] = meta
    return out


def build_data():
    runs = [load_run(d) for d in sorted(RESULTS.iterdir()) if d.is_dir() and (d / "results.csv").exists()] if RESULTS.exists() else []
    prompts = {p.stem: read(p) for p in sorted((ROOT / "prompts").glob("*.md"))}
    pm = prompt_meta()
    rubrics = load_rubrics()
    for name, task in suites.load_tasks().items():
        system = task.d.get("system")
        tools = ", ".join(t["function"]["name"] for t in task.d.get("tools", []))
        prompts[name] = (f"[system] {system}\n\n" if system else "") + task.d["prompt"] + (f"\n\n[tools] {tools}" if tools else "")
        pm[name] = task.meta
        if task.d.get("criteria"):
            rubrics[name] = task.d["criteria"]
    return {"runs": runs, "prompts": prompts, "rubrics": rubrics, "scores": load_scores(), "promptMeta": pm}


def render():
    tpl = (ROOT / "dashboard_template.html").read_text(encoding="utf-8")
    data = json.dumps(build_data(), ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return tpl.replace("/*__DATA__*/", data)


def main():
    if "--serve" in sys.argv:
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_POST(self):
                try:
                    if self.path != "/score": raise ValueError("path")
                    req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    sc = load_scores(); sc[req["key"]] = req["data"]
                    tmp = ROOT / "scores.json.tmp"; tmp.write_text(json.dumps(sc, indent=1), encoding="utf-8"); tmp.replace(ROOT / "scores.json")
                    self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
                except Exception:
                    self.send_response(400); self.end_headers()

            def do_GET(self):
                body = render().encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        srv = HTTPServer(("127.0.0.1", 8765), H)
        print("Dashboard at http://localhost:8765  (refresh the page to reload results; Ctrl+C to stop)")
        if "--open" in sys.argv: webbrowser.open("http://localhost:8765")
        try: srv.serve_forever()
        except KeyboardInterrupt: pass
        return
    out = ROOT / "dashboard.html"
    out.write_text(render(), encoding="utf-8")
    print("wrote", out)
    if "--open" in sys.argv:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
