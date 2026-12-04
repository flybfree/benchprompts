<!-- lang: python -->
<!-- tags: multi-turn,data-structures,iterative -->
<!-- tier: 3 -->
Write a module with `class InsufficientFunds(Exception)` and `class Ledger` for integer-cent money.

- `Ledger()` starts empty. `balance(account) -> int` returns 0 for an unknown account.
- `deposit(account, cents)` and `withdraw(account, cents)`. `withdraw` raises `InsufficientFunds` if the balance would go below zero.
- `transfer(src, dst, cents)` moves money atomically: if `src` lacks funds, raise `InsufficientFunds` and change nothing.
- `cents` must be a positive `int` (not a float, not `bool`), otherwise `ValueError`. `transfer` with `src == dst` raises `ValueError`.
<!-- turn -->
Good. Now extend the same module, keeping all existing behavior:

- `history(account)` returns a list of `(seq, kind, cents, counterparty)` tuples in order. `seq` is a ledger-wide counter starting at 1 and is never reused. `kind` is one of `"deposit"`, `"withdraw"`, `"transfer_out"`, `"transfer_in"`; `counterparty` is the other account for transfers and `None` otherwise. A transfer creates two entries, `transfer_out` for `src` first, then `transfer_in` for `dst`, with consecutive seq numbers. Unknown account gives `[]`.
- `undo_last(account)` reverses the account's most recent history entry and removes it from history. Undoing a transfer reverses it for both accounts and removes both entries. If reversing would make any balance negative, raise `InsufficientFunds` and change nothing. If the account has no history, raise `ValueError`.

Reply with the complete updated file in a single fenced code block.
<!-- turn -->
Now add persistence, again keeping everything above working:

- `snapshot() -> str` returns a JSON string containing `"version": 1`, the seq counter, and everything needed to restore balances and history.
- `Ledger.from_snapshot(s)` (a classmethod) rebuilds an equivalent ledger. Balances and histories must match, and new entries must continue from the saved seq counter (even if some earlier entries were undone).
- Invalid JSON, a missing field, or a `version` other than 1 raises `ValueError`.

Reply with the complete updated file in a single fenced code block.
