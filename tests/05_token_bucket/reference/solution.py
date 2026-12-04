import time

class TokenBucket:
    def __init__(self, rate, capacity, clock=time.monotonic):
        if rate <= 0 or capacity <= 0: raise ValueError
        self.rate, self.cap, self.clock = rate, capacity, clock
        self.tokens, self.last = float(capacity), clock()
    def _refill(self):
        now = self.clock(); self.tokens = min(self.cap, self.tokens + (now - self.last) * self.rate); self.last = now
    def try_acquire(self, n=1):
        if n > self.cap: raise ValueError
        self._refill()
        if self.tokens >= n: self.tokens -= n; return True
        return False
    def wait_time(self, n=1):
        if n > self.cap: raise ValueError
        self._refill()
        return 0.0 if self.tokens >= n else (n - self.tokens) / self.rate
