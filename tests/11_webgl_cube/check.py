import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
def _buffer_count(hl):
    """Buffers created: direct createBuffer calls, or calls to a helper function that wraps one."""
    n = hl.count("createbuffer")
    for m in re.finditer(r"function\s+(\w+)\s*\([^)]*\)\s*\{[^}]*?createbuffer", hl):
        n = max(n, len(re.findall(r"\b" + m.group(1) + r"\s*\(", hl)) - 1)   # minus the definition itself
    return n
def b(h, hl):
    d = COMMON_HTML(hl)
    d.update({
      "webgl_ctx": 'getcontext("webgl"' in hl or "getcontext('webgl'" in hl,
      "no_math_lib": not re.search(r"gl-matrix|three(\.min)?\.js|mat4\.create|glmatrix", hl),
      "compile_link_errors": all(x in hl for x in ["compileshader", "linkprogram", "getshaderinfolog"]),
      "depth": "depth_test" in hl and "depth_buffer_bit" in hl and "color_buffer_bit" in hl,
      "index_buffer": "element_array_buffer" in hl and "drawelements" in hl,
      "buffers": _buffer_count(hl) >= 2 and "bufferdata" in hl,
      "attribs": "vertexattribpointer" in hl and (hl.count("vertexattribpointer") >= 3 or len(re.findall(r"attribute\s+vec", hl)) >= 3),
      "perspective": "math.tan" in hl,
      "matrix_uniform": "uniformmatrix4fv" in hl,
      "lighting": "normalize(" in hl and "dot(" in hl,
      "rotation": hl.count("math.sin") >= 2 and hl.count("math.cos") >= 2,
      "drag": all(x in hl for x in ["mousedown", "mousemove", "mouseup"]) or all(x in hl for x in ["pointerdown", "pointermove", "pointerup"]),
      "fps": "fps" in hl,
      "24_vertices": len(re.findall(r"-?\d*\.?\d+\s*,", h)) > 70,
      "viewport": "viewport" in hl and "resize" in hl,
    })
    return d

import json, _webgl
NAMES = ['renders_cube', 'auto_rotates', 'distinct_faces', 'drag_rotates', 'auto_pauses_after_release', 'auto_resumes', 'fps_label', 'no_errors']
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
