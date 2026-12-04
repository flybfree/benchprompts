"""Behavioral checks for the falling-sand page via headless Chrome (no extra packages).
run_behavior(path_to_html) -> dict with metrics, or None if Chrome is unavailable / harness gave no result."""
import html, json, os, re, shutil, subprocess, tempfile
from pathlib import Path

CHROME_PATHS = [os.environ.get("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or ""]

def chrome():
    return next((p for p in CHROME_PATHS if p and Path(p).exists()), None)

# Runs before the page's own scripts: synthetic pointer events have no real active pointer, so
# setPointerCapture() would throw inside the page's handler and abort painting.
PRELUDE = ("<script>(function(){"
           "for (const n of ['setPointerCapture','releasePointerCapture']) Element.prototype[n] = function () {};"
           "Element.prototype.hasPointerCapture = function () { return false; };"
           # deterministic animation clock: the harness advances frames explicitly via window.__frames(n)
           "let q = [], id = 0, t = performance.now();"
           "window.requestAnimationFrame = function (cb) { q.push([++id, cb]); return id; };"
           "window.cancelAnimationFrame = function (i) { q = q.filter(x => x[0] !== i); };"
           "window.__frames = function (n) { for (let k = 0; k < n; k++) { t += 1000 / 60; const cur = q; q = [];"
           " for (const [, cb] of cur) { try { cb(t); } catch (e) { window.__err = String(e); } } } };"
           "})();</script>")

def run_behavior(path):
    exe = chrome()
    if not exe:
        return None
    src = Path(path).read_text(encoding="utf-8", errors="replace")
    script = "<script>" + (Path(__file__).parent / "harness.js").read_text(encoding="utf-8") + "</script>"
    i = src.lower().rfind("</body>")
    page = src[:i] + script + src[i:] if i >= 0 else src + script
    hm = re.search(r"<head[^>]*>", page, re.I)
    page = page[:hm.end()] + PRELUDE + page[hm.end():] if hm else PRELUDE + page
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "page.html"; f.write_text(page, encoding="utf-8")
        try:
            r = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={td}/profile",
                                "--virtual-time-budget=60000", "--dump-dom", f.as_uri()],
                               capture_output=True, text=True, timeout=240, encoding="utf-8", errors="replace")
        except Exception:
            return None
    m = re.search(r'<pre id="__bench_result">({.*?})</pre>', r.stdout, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None

# peakRatio = tallest column / average column height of the settled mass (1.0 = perfectly level).
# Calibrated on tests/09_falling_sand/reference: level water ~1.07, sand mound ~1.98.
WATER_MAX_PEAK_RATIO = 1.3
SAND_MIN_PEAK_RATIO = 1.6

def judge(b):
    """-> (detail dict of bool, metrics dict)"""
    if b is None:
        return {}, {}
    def usable(m):
        d = b.get(m) or {}
        return not b.get("error") and b.get(m + "_selected") and d.get("volume", 0) >= 40 and "peakRatio" in d
    water = bool(usable("water") and b["water"]["peakRatio"] <= WATER_MAX_PEAK_RATIO)
    sand = bool(usable("sand") and b["sand"]["peakRatio"] >= SAND_MIN_PEAK_RATIO)
    return {"water_seeks_level": water, "sand_piles": sand}, b
