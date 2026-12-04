import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: f = load(out).topo_sort
except BaseException: emit({"import": False}, 8); sys.exit()
def chain(): return f({"b": ["a"], "c": ["b"]}) == ["a", "b", "c"]
def implicit(): return f({"x": ["y", "z"]}) == ["y", "z", "x"]
def determinism(): return f({"d": ["b", "c"], "b": ["a"], "c": ["a"]}) == ["a", "b", "c", "d"] and f({"z": [], "a": [], "m": []}) == ["a", "m", "z"]
def greedy(): return f({"c": ["a"], "b": []}) == ["a", "b", "c"]
def cyc():
    try: f({"a": ["b"], "b": ["a"]})
    except ValueError as e: return "->" in str(e) and "a" in str(e) and "b" in str(e)
    return False
def selfdep():
    try: f({"a": ["a"]})
    except ValueError as e: return "->" in str(e) or "a" in str(e)
    return False
def nomut():
    d = {"b": ["a"], "c": ["b"]}; import copy; c0 = copy.deepcopy(d); f(d); return d == c0 and f({}) == []
def big():
    n = 100000; d = {str(i).zfill(6): [str(i - 1).zfill(6)] for i in range(1, n)}
    r = f(d); return len(r) == n and r[0] == "000000" and r[-1] == str(n - 1).zfill(6)
run_cases({"chain": chain, "implicit_nodes": implicit, "deterministic": determinism, "greedy_alpha": greedy,
           "cycle_error": cyc, "self_dependency": selfdep, "no_mutation_empty": nomut, "large_chain_no_recursion": big})
