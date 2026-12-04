"""Usage: check.py <outdir>. Prints JSON {"passed": n, "total": n} as the last line."""
import importlib.util, json, sys
from pathlib import Path

CASES = [
    ([], []), ([(1, 3), (2, 6), (8, 10)], [(1, 6), (8, 10)]), ([(1, 3), (3, 5)], [(1, 5)]),
    ([(1, 2), (3, 4)], [(1, 2), (3, 4)]), ([(5, 6), (1, 10)], [(1, 10)]),
    ([(4, 5), (1, 2), (2, 4)], [(1, 5)]), ([(1, 1)], [(1, 1)]), ([(-5, -1), (-2, 3)], [(-5, 3)]),
]
passed = 0
try:
    spec = importlib.util.spec_from_file_location("solution", Path(sys.argv[1]) / "solution.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    for inp, exp in CASES:
        try:
            orig = list(inp)
            passed += [tuple(x) for x in mod.merge_intervals(inp)] == exp and inp == orig
        except Exception:
            pass
except Exception:
    pass
print(json.dumps({"passed": passed, "total": len(CASES)}))
