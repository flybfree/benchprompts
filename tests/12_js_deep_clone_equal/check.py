import json, subprocess, sys
from pathlib import Path
try:
    p = subprocess.run(["node", str(Path(__file__).parent / "test.js"), sys.argv[1]], capture_output=True, text=True, timeout=60)
    print(p.stdout.strip().splitlines()[-1])
except Exception:
    print(json.dumps({"passed": 0, "total": 12}))
