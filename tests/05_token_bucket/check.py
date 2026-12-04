import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: T = load(out).TokenBucket
except BaseException: emit({"import": False}, 8); sys.exit()
class Clk:
    def __init__(s): s.t = 100.0
    def __call__(s): return s.t
def start_full():
    k = Clk(); b = T(2, 5, clock=k); return b.try_acquire(5) and not b.try_acquire(0.01)
def refill():
    k = Clk(); b = T(2, 5, clock=k); b.try_acquire(5); k.t += 1; return b.try_acquire(2) and not b.try_acquire(0.5)
def cap():
    k = Clk(); b = T(2, 5, clock=k); b.try_acquire(5); k.t += 1000; return b.try_acquire(5) and not b.try_acquire(0.1)
def wait():
    k = Clk(); b = T(2, 5, clock=k); b.try_acquire(5)
    return abs(b.wait_time(1) - 0.5) < 1e-9 and abs(b.wait_time(5) - 2.5) < 1e-9
def wait_zero():
    k = Clk(); b = T(2, 5, clock=k); return b.wait_time(3) == 0.0
def failed_noop():
    k = Clk(); b = T(1, 3, clock=k); b.try_acquire(2); ok = not b.try_acquire(2); k.t += 1; return ok and b.try_acquire(2)
def too_big():
    b = T(1, 3, clock=Clk()); return raises(ValueError, b.try_acquire, 4) and raises(ValueError, b.wait_time, 4)
def ctor():
    return raises(ValueError, T, 0, 5) and raises(ValueError, T, 1, 0) and raises(ValueError, T, -1, 1)
run_cases({"starts_full": start_full, "refill": refill, "capped": cap, "wait_time": wait, "wait_zero": wait_zero,
           "failed_acquire_noop": failed_noop, "n_gt_capacity": too_big, "ctor_validation": ctor})
