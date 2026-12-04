#!/usr/bin/env python3
"""Fix hardware fields in a finished run: python patch_hardware.py results/<run_id> endpoints.json
Rewrites results.csv, run_meta.json and each result.json from the hardware in the config."""
import csv, json, sys
from pathlib import Path
run, cfg = Path(sys.argv[1]), json.load(open(sys.argv[2]))
hw = {e["name"]: e["hardware"] for e in cfg["endpoints"]}
rows = list(csv.DictReader(open(run / "results.csv", encoding="utf-8")))
fields = list(rows[0].keys())
if "vram_gb" not in fields:
    fields.insert(fields.index("gpu") + 1, "vram_gb")
def fix(r):
    h = hw.get(r["endpoint"])
    if h: r.update(gpu=h.get("gpu"), vram_gb=h.get("vram_gb"), system_ram_gb=h.get("system_ram_gb"), hw_notes=h.get("notes"))
for r in rows: fix(r)
with open(run / "results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
for rj in run.glob("*/*/result.json"):
    d = json.loads(rj.read_text()); fix(d); rj.write_text(json.dumps(d, indent=1))
m = json.loads((run / "run_meta.json").read_text())
for e in m["endpoints"]:
    if e["name"] in hw: e["hardware"] = hw[e["name"]]
(run / "run_meta.json").write_text(json.dumps(m, indent=1))
print("patched", run)
