import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import *
out = sys.argv[1]
try: m = load(out)
except BaseException: emit({"import": False}, 1); sys.exit()
t1, t2, t3 = build(m)
run_cases({**t1, **t2, **t3})
