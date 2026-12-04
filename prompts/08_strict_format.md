<!-- lang: python -->
<!-- tags: parsing -->
<!-- tier: 1 -->
Write `parse_kv(line: str) -> dict[str, str]` for lines like:

    name="John Smith", age=42, note="said \"hi\", left", empty=""

- Pairs are separated by commas; whitespace around commas and `=` is ignored.
- Values are either double-quoted (supporting `\"` and `\\` escapes, and commas inside) or bare (read until the next comma, stripped).
- Keys are `[A-Za-z_][A-Za-z0-9_]*`. Later duplicate keys override earlier ones.
- Malformed input (unterminated quote, missing `=`, bad key) raises `ValueError`.
- All returned values are strings (so `age` -> `"42"`).
- Empty or whitespace-only input returns `{}`.
