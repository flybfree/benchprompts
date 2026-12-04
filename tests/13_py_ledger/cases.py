import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *

def build(m):
    L, IF = m.Ledger, m.InsufficientFunds
    def basic():
        l = L(); l.deposit("a", 100); l.deposit("a", 50); return l.balance("a") == 150 and l.balance("zz") == 0
    def withdraw():
        l = L(); l.deposit("a", 100); l.withdraw("a", 30); return l.balance("a") == 70
    def overdraw():
        l = L(); l.deposit("a", 10); ok = raises(IF, l.withdraw, "a", 11); return ok and l.balance("a") == 10
    def exc_type(): return issubclass(IF, Exception)
    def transfer():
        l = L(); l.deposit("a", 100); l.transfer("a", "b", 40); return l.balance("a") == 60 and l.balance("b") == 40
    def transfer_fail():
        l = L(); l.deposit("a", 10); ok = raises(IF, l.transfer, "a", "b", 11); return ok and l.balance("a") == 10 and l.balance("b") == 0
    def validation():
        l = L(); l.deposit("a", 5)
        return all(raises(ValueError, f, *a) for f, a in [(l.deposit, ("a", 0)), (l.deposit, ("a", -1)), (l.deposit, ("a", 1.5)),
               (l.deposit, ("a", True)), (l.withdraw, ("a", 0)), (l.transfer, ("a", "a", 1)), (l.transfer, ("a", "b", 0))])
    t1 = {"deposit_balance": basic, "withdraw": withdraw, "overdraw_raises": overdraw, "exception_class": exc_type,
          "transfer": transfer, "transfer_atomic": transfer_fail, "validation": validation}

    def hist():
        l = L(); l.deposit("a", 100); l.withdraw("a", 10); l.transfer("a", "b", 20)
        return l.history("a") == [(1, "deposit", 100, None), (2, "withdraw", 10, None), (3, "transfer_out", 20, "b")] \
            and l.history("b") == [(4, "transfer_in", 20, "a")] and l.history("nobody") == []
    def undo_dep():
        l = L(); l.deposit("a", 100); l.undo_last("a"); return l.balance("a") == 0 and l.history("a") == []
    def undo_wd():
        l = L(); l.deposit("a", 100); l.withdraw("a", 30); l.undo_last("a"); return l.balance("a") == 100 and len(l.history("a")) == 1
    def undo_tr():
        l = L(); l.deposit("a", 100); l.transfer("a", "b", 40); l.undo_last("a")
        return l.balance("a") == 100 and l.balance("b") == 0 and l.history("b") == [] and len(l.history("a")) == 1
    def undo_tr_recipient():
        l = L(); l.deposit("a", 100); l.transfer("a", "b", 40); l.undo_last("b")
        return l.balance("a") == 100 and l.balance("b") == 0 and l.history("b") == []
    def undo_blocked():
        l = L(); l.deposit("a", 100); l.transfer("a", "b", 40); l.withdraw("b", 30)
        # undoing b's last (the withdraw) is fine; instead block: undo the transfer from a while b lacks funds
        ok1 = raises(IF, l.undo_last, "a")
        return ok1 and l.balance("a") == 60 and l.balance("b") == 10 and len(l.history("a")) == 2
    def undo_empty():
        return raises(ValueError, L().undo_last, "a")
    def seq_not_reused():
        l = L(); l.deposit("a", 1); l.undo_last("a"); l.deposit("a", 5); return l.history("a") == [(2, "deposit", 5, None)]
    t2 = {"history": hist, "undo_deposit": undo_dep, "undo_withdraw": undo_wd, "undo_transfer_both_sides": undo_tr,
          "undo_transfer_from_recipient": undo_tr_recipient, "undo_blocked_by_funds": undo_blocked,
          "undo_empty_valueerror": undo_empty, "seq_never_reused": seq_not_reused}

    def snap_roundtrip():
        l = L(); l.deposit("a", 100); l.transfer("a", "b", 40); l.withdraw("b", 5); l.deposit("c", 7)
        r = L.from_snapshot(l.snapshot())
        return all(r.balance(x) == l.balance(x) and r.history(x) == l.history(x) for x in "abc")
    def snap_json():
        l = L(); l.deposit("a", 1); d = json.loads(l.snapshot()); return d.get("version") == 1
    def snap_seq():
        l = L(); l.deposit("a", 1); l.deposit("a", 2); l.undo_last("a"); r = L.from_snapshot(l.snapshot()); r.deposit("a", 9)
        return r.history("a")[-1][0] == 3
    def snap_independent():
        l = L(); l.deposit("a", 1); r = L.from_snapshot(l.snapshot()); r.deposit("a", 5); return l.balance("a") == 1
    def snap_invalid():
        l = L(); l.deposit("a", 1); d = json.loads(l.snapshot()); d2 = dict(d, version=2)
        bad = ["not json", "{}", json.dumps(d2), "[]"]
        return all(raises(ValueError, L.from_snapshot, s) for s in bad)
    def snap_undo_after():
        l = L(); l.deposit("a", 10); l.transfer("a", "b", 4); r = L.from_snapshot(l.snapshot()); r.undo_last("b")
        return r.balance("a") == 10 and r.balance("b") == 0
    t3 = {"snapshot_roundtrip": snap_roundtrip, "snapshot_version": snap_json, "seq_continues": snap_seq,
          "snapshot_independent": snap_independent, "snapshot_invalid": snap_invalid, "undo_works_after_restore": snap_undo_after}
    return t1, t2, t3
