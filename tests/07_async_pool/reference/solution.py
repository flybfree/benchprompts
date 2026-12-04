import asyncio

async def run_limited(coro_funcs, limit, return_exceptions=False):
    if limit < 1: raise ValueError("limit")
    n = len(coro_funcs); results = [None] * n; nxt = 0; tasks = []
    async def worker():
        nonlocal nxt
        while nxt < n:
            i = nxt; nxt += 1
            try: results[i] = await coro_funcs[i]()
            except asyncio.CancelledError: raise
            except Exception as e:
                if return_exceptions: results[i] = e
                else: raise
    tasks = [asyncio.ensure_future(worker()) for _ in range(min(limit, n))]
    try:
        await asyncio.gather(*tasks)
    except BaseException:
        for t in tasks: t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    return results
