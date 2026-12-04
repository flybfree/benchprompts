import json

class InsufficientFunds(Exception):
    pass

def _chk(c):
    if type(c) is not int or c <= 0: raise ValueError("cents must be a positive int")

class Ledger:
    def __init__(self):
        self._bal, self._entries, self._seq, self._tid = {}, [], 0, 0
    def balance(self, a): return self._bal.get(a, 0)
    def _add(self, a, kind, c, other, tid):
        self._seq += 1; self._entries.append({"seq": self._seq, "acct": a, "kind": kind, "cents": c, "other": other, "tid": tid})
    def deposit(self, a, c):
        _chk(c); self._bal[a] = self.balance(a) + c; self._add(a, "deposit", c, None, None)
    def withdraw(self, a, c):
        _chk(c)
        if self.balance(a) < c: raise InsufficientFunds(a)
        self._bal[a] -= c; self._add(a, "withdraw", c, None, None)
    def transfer(self, s, d, c):
        _chk(c)
        if s == d: raise ValueError("same account")
        if self.balance(s) < c: raise InsufficientFunds(s)
        self._bal[s] -= c; self._bal[d] = self.balance(d) + c; self._tid += 1
        self._add(s, "transfer_out", c, d, self._tid); self._add(d, "transfer_in", c, s, self._tid)
    def history(self, a): return [(e["seq"], e["kind"], e["cents"], e["other"]) for e in self._entries if e["acct"] == a]
    def undo_last(self, a):
        mine = [e for e in self._entries if e["acct"] == a]
        if not mine: raise ValueError("no history")
        e = mine[-1]; k, c = e["kind"], e["cents"]
        if k == "deposit":
            if self.balance(a) < c: raise InsufficientFunds(a)
            self._bal[a] -= c; self._entries.remove(e)
        elif k == "withdraw":
            self._bal[a] += c; self._entries.remove(e)
        else:
            o = e["other"]; sender, recv = (a, o) if k == "transfer_out" else (o, a)
            if self.balance(recv) < c: raise InsufficientFunds(recv)
            self._bal[recv] -= c; self._bal[sender] = self.balance(sender) + c
            self._entries = [x for x in self._entries if x["tid"] != e["tid"]]
    def snapshot(self):
        return json.dumps({"version": 1, "seq": self._seq, "tid": self._tid, "entries": self._entries})
    @classmethod
    def from_snapshot(cls, s):
        try:
            d = json.loads(s)
            if not isinstance(d, dict) or d["version"] != 1: raise ValueError("version")
            l = cls(); l._seq, l._tid = int(d["seq"]), int(d["tid"]); l._entries = [dict(e) for e in d["entries"]]
            for e in l._entries:
                sign = 1 if e["kind"] in ("deposit", "transfer_in") else -1
                l._bal[e["acct"]] = l.balance(e["acct"]) + sign * e["cents"]
            return l
        except (KeyError, TypeError) as ex:
            raise ValueError(str(ex))
