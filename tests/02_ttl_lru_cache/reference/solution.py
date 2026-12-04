import time
from collections import OrderedDict

class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if capacity < 1: raise ValueError("capacity")
        self.cap, self.ttl, self.clock = capacity, ttl, clock
        self.d = OrderedDict()  # key -> (value, inserted_at), LRU order
    def _expired(self, ins): return self.clock() - ins >= self.ttl
    def _purge(self):
        for k in [k for k, (_, t) in self.d.items() if self._expired(t)]: del self.d[k]
    def get(self, key, default=None):
        it = self.d.get(key)
        if it is None: return default
        if self._expired(it[1]): del self.d[key]; return default
        self.d.move_to_end(key); return it[0]
    def put(self, key, value):
        self.d.pop(key, None)
        if len(self.d) >= self.cap:
            self._purge()
            if len(self.d) >= self.cap: self.d.popitem(last=False)
        self.d[key] = (value, self.clock())
    def __len__(self): self._purge(); return len(self.d)
    def __contains__(self, key):
        it = self.d.get(key)
        if it is None: return False
        if self._expired(it[1]): del self.d[key]; return False
        return True
