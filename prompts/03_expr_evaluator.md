<!-- lang: python -->
<!-- tags: parsing -->
<!-- tier: 2 -->
Write `evaluate(expr: str) -> float | int` that evaluates arithmetic expressions WITHOUT using `eval`, `exec`, `ast.literal_eval`, or `compile`.

Support:
- Numbers (integers and decimals like `3.14`), whitespace anywhere between tokens.
- Binary `+ - * / // % **`, parentheses, unary `+` and `-`.
- Precedence (high to low): parentheses; `**` (right-associative); unary `+ -`; `* / // %`; `+ -`.
  Note `-2 ** 2 == -4` and `2 ** -1 == 0.5`.
- Division `/` returns float; `//` and `%` follow Python semantics.

Errors:
- Malformed input (e.g. `"2 +"`, `"(1"`, `"1 2"`, `""`, `"abc"`) raises `ValueError`.
- Division or modulo by zero raises `ZeroDivisionError`.
