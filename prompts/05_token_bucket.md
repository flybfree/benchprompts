<!-- lang: python -->
<!-- tags: data-structures -->
<!-- tier: 2 -->
Implement `class TokenBucket`:

    TokenBucket(rate: float, capacity: float, clock=time.monotonic)
    try_acquire(n: float = 1) -> bool
    wait_time(n: float = 1) -> float

- The bucket starts full. Tokens refill continuously at `rate` per second, capped at `capacity`.
- `try_acquire(n)` returns True and removes `n` tokens if enough are available, else returns False and changes nothing.
- `wait_time(n)` returns seconds until `n` tokens will be available (0.0 if available now). If `n > capacity`, raise `ValueError` (also from `try_acquire`).
- Use the injected `clock` only; support fractional tokens; no threads or sleeping.
- `rate <= 0` or `capacity <= 0` raises `ValueError`.
