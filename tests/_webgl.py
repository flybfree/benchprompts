"""Run a model's HTML page in headless Chrome with a deterministic animation clock and a test harness.
run_page(html_path, harness_name) -> result dict from the harness, or None if Chrome is unavailable.
Software WebGL (SwiftShader) is used, so no GPU is needed. Harness JS lives next to the check script."""
import html, json, os, re, shutil, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).parent
CHROME_PATHS = [os.environ.get("CHROME", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or ""]

# Runs before the page's scripts. rAF, performance.now and Date.now all follow one fake clock that the
# harness advances with window.__frames(n); setPointerCapture is neutralised (synthetic pointers are not
# "active", so the real one would throw inside the page's handler); page errors are collected.
PRELUDE = """<script>(function(){
for (const n of ['setPointerCapture','releasePointerCapture']) Element.prototype[n] = function () {};
Element.prototype.hasPointerCapture = function () { return false; };
window.__errs = [];
window.addEventListener('error', e => window.__errs.push(String(e.message)));
window.addEventListener('unhandledrejection', e => window.__errs.push('rejection: ' + e.reason));
const ce = console.error; console.error = function () { window.__errs.push([].join.call(arguments, ' ')); ce.apply(console, arguments); };
let q = [], id = 0; const base = performance.now(), d0 = Date.now(); let t = base;
performance.now = function () { return t; }; Date.now = function () { return d0 + (t - base); };
window.requestAnimationFrame = function (cb) { q.push([++id, cb]); return id; };
window.cancelAnimationFrame = function (i) { q = q.filter(x => x[0] !== i); };
window.__frames = function (n) { for (let k = 0; k < n; k++) { t += 1000 / 60; const cur = q; q = [];
  for (const [, cb] of cur) { try { cb(t); } catch (e) { window.__errs.push(String(e)); } } } };
})();</script>"""


def chrome():
    return next((p for p in CHROME_PATHS if p and Path(p).exists()), None)


def run_page(html_path, harness_js, timeout=300):
    exe = chrome()
    if not exe:
        return None
    src = Path(html_path).read_text(encoding="utf-8", errors="replace")
    common = (HERE / "webgl_common.js").read_text(encoding="utf-8")
    # own scope: the page's globals (gl, canvas, ...) must not collide with the harness's names
    script = "<script>(function () {\n" + common + "\n" + Path(harness_js).read_text(encoding="utf-8") + "\n})();</script>"
    i = src.lower().rfind("</body>")
    page = src[:i] + script + src[i:] if i >= 0 else src + script
    hm = re.search(r"<head[^>]*>", page, re.I)
    page = page[:hm.end()] + PRELUDE + page[hm.end():] if hm else PRELUDE + page
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "page.html"; f.write_text(page, encoding="utf-8")
        try:
            r = subprocess.run([exe, "--headless=new", "--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                "--ignore-gpu-blocklist", "--enable-webgl", f"--user-data-dir={td}/profile",
                                "--window-size=800,600", "--virtual-time-budget=120000", "--dump-dom", f.as_uri()],
                               capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        except Exception:
            return None
    m = re.search(r'<pre id="__bench_result">(\{.*?\})</pre>', r.stdout, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


def merge(static_checks, result, names):
    """Fold behavioural results into a checks dict. Skipped (nothing added) if Chrome/WebGL is unavailable;
    if the page itself broke, every behavioural check in `names` fails."""
    if result is None or result.get("env_no_gl"):
        return {"behavior_skipped": result.get("env_no_gl") if result else "no chrome"}
    if result.get("error") and not result.get("checks"):
        static_checks.update({n: False for n in names})
    else:
        static_checks.update({n: bool((result.get("checks") or {}).get(n)) for n in names})
    return {"metrics": result.get("metrics", {}), "harness_error": result.get("error")}
