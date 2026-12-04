import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: run = load(out).run_limited
except BaseException: emit({"import": False}, 7); sys.exit()
def A(coro): return asyncio.run(asyncio.wait_for(coro, 15))
def job(v, d=0.02, log=None, fail=False):
    async def j():
        if log is not None: log.append(("start", v, asyncio.get_running_loop().time()))
        try:
            await asyncio.sleep(d)
        except asyncio.CancelledError:
            if log is not None: log.append(("cancel", v, 0))
            raise
        if fail: raise RuntimeError(v)
        return v
    return j
def order(): return A(run([job(i, 0.05 - i * 0.008) for i in range(5)], 3)) == [0, 1, 2, 3, 4]
def empty(): return A(run([], 2)) == []
def limit_cap():
    st = {"cur": 0, "max": 0}
    def mkj(i):
        async def j():
            st["cur"] += 1; st["max"] = max(st["max"], st["cur"]); await asyncio.sleep(0.02); st["cur"] -= 1; return i
        return j
    r = A(run([mkj(i) for i in range(10)], 3)); return st["max"] == 3 and r == list(range(10))
def no_batches():
    log = []; A(run([job("long", 0.3, log), job("s1", 0.03, log), job("s2", 0.03, log), job("s3", 0.03, log)], 2))
    t = {v: ts for k, v, ts in log if k == "start"}; return t["s3"] - t["long"] < 0.2
def raises_first():
    log = []
    async def go():
        try: await run([job("slow", 0.5, log), job("bad", 0.02, log, True), job("never", 0.01, log)], 2)
        except RuntimeError as e: return str(e) == "bad"
        return False
    ok = A(go()); starts = [v for k, v, _ in log if k == "start"]
    return ok and "never" not in starts and ("cancel", "slow", 0) in log
def return_exc():
    r = A(run([job(0), job(1, fail=True), job(2)], 2, return_exceptions=True))
    return r[0] == 0 and isinstance(r[1], RuntimeError) and r[2] == 2
def limit_val(): return raises(ValueError, lambda: asyncio.run(run([job(1)], 0)))
run_cases({"order": order, "empty": empty, "concurrency_cap": limit_cap, "no_batching": no_batches,
           "first_error_cancels": raises_first, "return_exceptions": return_exc, "limit_validation": limit_val})
