import ast, sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: ev = load(out).evaluate
except BaseException: emit({"import": False}, 5); sys.exit()
V = [("1+2*3", 7), ("(1+2)*3", 9), ("2**3**2", 512), ("-2**2", -4), ("2**-1", 0.5), ("7//2", 3), ("-7//2", -4),
     ("7%3", 1), ("-7%3", 2), ("10/4", 2.5), (" 3.5 + 1 ", 4.5), ("--3", 3), ("+-+3", -3), ("2*-3", -6),
     ("((2))", 2), ("2*3+4*5-6/3", 24), ("1.5*4", 6), ("100-1-1-1", 97), ("2**0.5*2**0.5", 2.0000000000000004)]
def values():
    return all(abs(ev(e) - x) < 1e-9 for e, x in V)
def assoc():
    return ev("8/4/2") == 1 and ev("2-3-4") == -5 and ev("2**2**3") == 256
def malformed():
    return all(raises(ValueError, ev, e) for e in ["2 +", "(1", "1 2", "", "abc", "1)", "*3", "1..2 + 1"])
def zero():
    return all(raises(ZeroDivisionError, ev, e) for e in ["1/0", "1%0", "1//0", "5/(3-3)"])
def noeval():
    # walk the syntax tree, so mentions in comments and docstrings don't count
    for n in ast.walk(ast.parse(source(out))):
        if isinstance(n, ast.Name) and n.id in ("eval", "exec", "compile", "literal_eval"): return False
        if isinstance(n, ast.Attribute) and n.attr in ("eval", "exec", "literal_eval"): return False
        if isinstance(n, ast.alias) and n.name == "literal_eval": return False
    return True
run_cases({"values": values, "associativity": assoc, "malformed_raises_valueerror": malformed,
           "zero_division": zero, "no_eval": noeval})
