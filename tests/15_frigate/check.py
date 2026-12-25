"""Presence checks for the frigate HTML deliverable. They do not run the page; score it by hand."""
import json
import re
import sys
from pathlib import Path

try:
    html = (Path(sys.argv[1]) / "solution.html").read_text(encoding="utf-8")
except Exception:
    html = ""
lower = html.lower()
checks = {
    "html_document": "<html" in lower and "<script" in lower and "<body" in lower,
    "threejs": bool(re.search(r"three(\.module)?(\.min)?\.js|from\s+['\"]three['\"]|three@", lower)),
    "custom_shaders": "shadermaterial" in lower and "gl_fragcolor" in lower or "onbeforecompile" in lower,
    "gerstner_waves": "gerstner" in lower,
    "tone_mapping": "acesfilmictonemapping" in lower,
    "shadows": "shadowmap" in lower,
    "orbit_controls": "orbitcontrols" in lower,
    "camera_views": all(x in lower for x in ("broadside", "stern", "waterline", "helm", "masthead")),
    "sliders": len(re.findall(r"""type\s*=\s*["']range["']""", lower)) >= 3,
    "sail_states": all(x in lower for x in ("topsails", "furled")),
    "title_and_fps": "aurelia" in lower and "fps" in lower,
    "no_external_assets": not re.search(r"""\.(png|jpe?g|webp|hdr|exr|glb|gltf|obj|fbx|mp3|ogg|wav)\b["'`]""", lower),
    "animation": "requestanimationframe" in lower or "setanimationloop" in lower,
    "complete_source": not re.search(r"(//|/\*)\s*(todo|implement|rest of|your code|\.\.\.)", lower)
                       and "omitted" not in lower,
}
if not html:
    checks = {name: False for name in checks}
print(json.dumps({"passed": sum(checks.values()), "total": len(checks), "detail": checks}))
