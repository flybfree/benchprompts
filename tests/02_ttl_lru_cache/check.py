import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: m = load(out); T = m.TTLCache
except BaseException: emit({"import": False}, 9); sys.exit()
class Clk:
    def __init__(s): s.t = 0.0
    def __call__(s): return s.t
def mk_(cap=2, ttl=10):
    c = Clk(); return T(cap, ttl, clock=c), c
def t_basic():
    c, _ = mk_(); c.put("a", 1); return c.get("a") == 1 and c.get("z", 7) == 7
def t_expiry():
    c, k = mk_(); c.put("a", 1); k.t = 9.99; ok = c.get("a") == 1; k.t = 10; return ok and c.get("a") is None and "a" not in c
def t_reput():
    c, k = mk_(); c.put("a", 1); k.t = 8; c.put("a", 2); k.t = 15; return c.get("a") == 2
def t_lru():
    c, _ = mk_(2); c.put("a", 1); c.put("b", 2); c.put("c", 3); return "a" not in c and "b" in c and "c" in c
def t_get_refresh():
    c, _ = mk_(2); c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3); return "a" in c and "b" not in c
def t_purge_first():
    c, k = mk_(2); c.put("a", 1); k.t = 5; c.put("b", 2); k.t = 10; c.put("c", 3)
    return "b" in c and "c" in c and len(c) == 2
def t_len():
    c, k = mk_(3); c.put("a", 1); k.t = 6; c.put("b", 2); k.t = 11; return len(c) == 1
def t_update_no_evict():
    c, _ = mk_(2); c.put("a", 1); c.put("b", 2); c.put("a", 9); return len(c) == 2 and c.get("a") == 9 and c.get("b") == 2
def t_cap():
    return raises(ValueError, T, 0, 5) and raises(ValueError, T, -1, 5)
run_cases({"basic": t_basic, "expiry_boundary": t_expiry, "put_resets_ttl": t_reput, "lru_evict": t_lru,
           "get_refreshes": t_get_refresh, "purge_expired_before_evict": t_purge_first, "len_excludes_expired": t_len,
           "update_no_evict": t_update_no_evict, "capacity_validation": t_cap})
