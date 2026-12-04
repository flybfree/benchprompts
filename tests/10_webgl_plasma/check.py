import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
def b(h, hl):
    d = COMMON_HTML(hl)
    d.update({
      "webgl_ctx": 'getcontext("webgl"' in hl or "getcontext('webgl'" in hl,
      "compile_link": all(x in hl for x in ["createshader", "shadersource", "compileshader", "createprogram", "linkprogram", "useprogram"]),
      "error_logging": "getshaderinfolog" in hl and "getprograminfolog" in hl,
      "uniforms": all(u in h for u in ["u_time", "u_resolution", "u_mouse", "u_palette", "u_speed"]),
      "uniform_locations": hl.count("getuniformlocation") >= 5,
      "precision": "precision mediump float" in hl,
      "draw": "drawarrays" in hl or "drawelements" in hl,
      "gl_position_fragcolor": "gl_position" in hl and "gl_fragcolor" in hl,
      "trig_terms": len(re.findall(r"\b(sin|cos)\s*\(", hl)) >= 4,
      "viewport_resize": "viewport" in hl and "resize" in hl and "devicepixelratio" in hl,
      "ui": "<select" in hl and re.search(r'type\s*=\s*["\']?range', hl) is not None,
      "mouse": "mousemove" in hl,
      "palettes": hl.count("u_palette") >= 2 and len(re.findall(r"u_palette\s*(==|<|>|!=)", hl)) + hl.count("mix(") >= 2,
    })
    return d

import json, _webgl
NAMES = ['renders_nonblank', 'animates', 'speed_zero_freezes', 'speed_scales', 'mouse_warps', 'palettes_distinct', 'no_errors']
out = sys.argv[1]
h = source(out, "solution.html"); hl = h.lower()
checks = b(h, hl)
extra = {}
if h:   # behavioural checks in headless Chrome (software WebGL); skipped if Chrome is unavailable
    extra = _webgl.merge(checks, _webgl.run_page(Path(out) / "solution.html", Path(__file__).parent / "harness.js"), NAMES)
else:
    checks = {k: False for k in checks}; checks.update({n: False for n in NAMES})
print(json.dumps({"passed": sum(bool(v) for v in checks.values()), "total": len(checks), "detail": checks,
                  "metrics": extra.get("metrics", {}), "harness_error": extra.get("harness_error")}))
