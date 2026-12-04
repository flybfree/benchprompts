<!-- lang: python -->
<!-- tags: concurrency -->
<!-- tier: 3 -->
Write `async def run_limited(coro_funcs, limit, return_exceptions=False)`.

- `coro_funcs` is a list of zero-argument callables, each returning an awaitable.
- Run them with at most `limit` running at once (`limit >= 1`, else `ValueError`). Start new ones as soon as a slot frees up (do not run in batches).
- Return results as a list in the SAME ORDER as `coro_funcs`.
- If `return_exceptions` is False: on the first exception, cancel all still-running tasks, do not start any pending ones, wait for the cancellations to finish, then re-raise that exception.
- If True: exceptions are returned in the result list in their positions, and everything runs.
- Only use `asyncio` from the stdlib. Empty list returns `[]`.
