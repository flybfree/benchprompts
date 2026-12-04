<!-- lang: python -->
<!-- tags: data-structures -->
<!-- tier: 2 -->
Implement `class TTLCache` with this interface:

    TTLCache(capacity: int, ttl: float, clock=time.monotonic)
    get(key, default=None)   # returns value or default
    put(key, value)          # insert/update
    __len__()                # number of non-expired entries
    __contains__(key)        # True only if present and not expired

Behavior:
- `clock` is a zero-argument callable returning seconds; tests will inject a fake clock. Always use it, never `time.time()` directly.
- An entry expires when `clock() - inserted_at >= ttl`. `put` on an existing key resets its insertion time.
- When over `capacity`, evict the least recently used entry. Both `get` (hit) and `put` count as use. Expired entries should be purged before evicting a live one.
- `capacity` must be >= 1 else raise `ValueError`.
- `get`, `put` must be O(1) amortized.
