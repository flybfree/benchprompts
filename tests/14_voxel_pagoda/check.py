"""Lightweight structural checks for the voxel pagoda HTML deliverable."""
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
    "3d_canvas": any(x in lower for x in ("webgl", "three.js", "three.min.js", "three.module.js")),  # libraries create the <canvas> at runtime
    "animation": "requestanimationframe" in lower or "setanimationloop" in lower,
    "voxel_geometry": any(x in lower for x in ("instancedmesh", "boxgeometry", "voxel", "cube")),
    "scene_content": all(x in lower for x in ("pagoda", "garden")) and any(x in lower for x in ("cherry", "blossom", "sakura")),
    "complete_source": not re.search(r"(//|/\*)\s*(todo|implement|rest of|your code|\.\.\.)", lower)
                      and "omitted" not in lower,
}
if not html:
    checks = {name: False for name in checks}
print(json.dumps({"passed": sum(checks.values()), "total": len(checks), "detail": checks}))
