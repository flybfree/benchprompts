"""Static checks on solution.html (no browser). Prints JSON {"passed": n, "total": n}.
Behavioral/visual quality still needs a manual look; this catches missing requirements."""
import json, re, sys
from pathlib import Path

try:
    h = (Path(sys.argv[1]) / "solution.html").read_text(encoding="utf-8")
except Exception:
    h = ""
hl = h.lower()
checks = {
    "html_doc": "<html" in hl and "<canvas" in hl and "<script" in hl,
    "canvas_400": bool(re.search(r"width\s*=\s*[\"']?400", hl) and re.search(r"height\s*=\s*[\"']?400", hl))
                  or bool(re.search(r'\.width\s*=\s*400', hl))
                  or bool(re.search(r'width\s*:\s*400px', hl) and re.search(r'height\s*:\s*400px', hl)),  # CSS-scaled grid
    "pixelated": "image-rendering" in hl and "pixelated" in hl,
    "raf": "requestanimationframe" in hl,
    "no_external": not re.search(r'<(script|link)[^>]+(src|href)\s*=\s*["\']https?:', hl),
    "colors": all(c in hl for c in ["#1e1e24", "#e9c46a", "#457b9d", "#6c757d", "#55ff33"]),
    "clear_button": "clear" in hl and "<button" in hl,
    "pause_button": "pause" in hl and "resume" in hl,
    "slider": 'type="range"' in hl or "type='range'" in hl or "type=range" in hl,
    "mouse": "mousedown" in hl or "pointerdown" in hl,
    "drag": "mousemove" in hl or "pointermove" in hl,
    "bottom_up": bool(re.search(r'for\s*\(\s*(let|var)\s+\w+\s*=\s*\w+\s*-\s*[12]\s*;\s*\w+\s*>=\s*0\s*;\s*\w+--', h)),
    "random_dir": "math.random" in hl,
    "no_placeholder": not re.search(r'(//|/\*)\s*(\.\.\.|todo|implement|rest of|your code)', hl)
                      and "omitted" not in hl,
    "acid_dissolve": hl.count("acid") >= 3,
}
if not h:
    checks = {k: False for k in checks}
metrics = {}
if h:   # behavioural checks (headless Chrome); skipped silently if Chrome is not installed
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        import behavior
        d, metrics = behavior.judge(behavior.run_behavior(Path(sys.argv[1]) / "solution.html"))
        checks.update(d)
    except Exception as e:
        metrics = {"behavior_error": str(e)}
print(json.dumps({"passed": sum(checks.values()), "total": len(checks), "detail": checks, "metrics": metrics}))
