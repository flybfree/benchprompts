"""Both turns are graded with prompt 09's checks (static + headless-Chrome behaviour, incl. water_seeks_level)."""
import subprocess, sys
from pathlib import Path
r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "09_falling_sand" / "check.py"), sys.argv[1]],
                   capture_output=True, text=True, timeout=600)
print(r.stdout.strip().splitlines()[-1])
