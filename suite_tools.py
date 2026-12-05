"""Tool use for suite tasks, ported from aibench: the canned tool implementations the agent loop
runs between requests, and the checks that look at which tools a model called.

Tool data is fixed so each agent task has one deterministic right answer."""
import json
import re

_WEATHER_DATA = {"tokyo": 22, "london": 15, "cairo": 33}
_CUSTOMERS = {"alice": "C7", "bob": "C3"}
_ORDER_COUNTS = {"C7": 3, "C3": 8}
_STOCK = {"AAPL": 187.50, "MSFT": 410.00}


def _weather(args):
    city = str(args.get("city", "")).strip().lower()
    return f"{_WEATHER_DATA[city]}°C" if city in _WEATHER_DATA else "unknown city"


def _find_customer(args):
    return _CUSTOMERS.get(str(args.get("name", "")).strip().lower()) or "not found"


def _order_count(args):
    n = _ORDER_COUNTS.get(str(args.get("customer_id", "")).strip())
    return str(n) if n is not None else "unknown customer"


def _stock(args):
    t = str(args.get("ticker", "")).strip().upper()
    return f"${_STOCK[t]:.2f}" if t in _STOCK else "unknown ticker"


def _calculate(args):
    expr = str(args.get("expression", ""))
    # arithmetic only; no ** so a model can't stall the run with a huge power
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expr) or "**" in expr:
        return "Error: only arithmetic expressions are allowed"
    try:
        return str(eval(expr, {"__builtins__": {}}, {}))
    except Exception as e:
        return f"Error: {e}"


IMPLS = {"get_weather": _weather, "find_customer": _find_customer, "get_order_count": _order_count,
         "get_stock_price": _stock, "calculate": _calculate}


def execute(allowed, name, arguments):
    """Run one tool call; `allowed` is the task's list of tool names. Always returns a string."""
    if name not in allowed or name not in IMPLS:
        return f"Error: no such tool '{name}'."
    try:
        args = json.loads(arguments) if arguments else {}
    except json.JSONDecodeError:
        return f"Error: arguments were not valid JSON: {arguments!r}"
    try:
        return str(IMPLS[name](args))
    except Exception as e:                      # a bad argument shouldn't end the run
        return f"Error running tool: {type(e).__name__}: {e}"


# --- checks: (calls [{id,name,arguments}], spec) -> (score 0-1, note) ------
def check_tool_call(calls, spec):
    if spec.get("expect_no_call"):
        if not calls:
            return 1.0, "correctly made no tool call"
        return 0.0, f"should not have called a tool, but called `{calls[0].get('name')}`"
    name, wanted = spec["name"], spec.get("args_include", {})
    match = next((c for c in calls if c.get("name") == name), None)
    if not match:
        called = ", ".join(c.get("name", "?") for c in calls) or "none"
        return 0.0, f"expected `{name}`, called: {called}"
    if not wanted:
        return 1.0, f"called `{name}`"
    try:
        args = json.loads(match.get("arguments") or "{}")
    except json.JSONDecodeError:
        return 0.5, f"called `{name}` but arguments not valid JSON"
    ok = sum(1 for k, v in wanted.items() if str(args.get(k, "")).lower() == str(v).lower())
    return 0.5 + 0.5 * (ok / len(wanted)), f"called `{name}`, args {ok}/{len(wanted)} correct"


def check_tool_sequence(calls, spec):
    """Order-insensitive: the fraction of required tools that appear among all calls made."""
    expected = spec["names"]
    called = {c.get("name") for c in calls}
    hits = sum(1 for n in expected if n in called)
    return hits / len(expected), f"called {sorted(c for c in called if c)}: {hits}/{len(expected)} required tools"


CHECKS = {"tool_call": check_tool_call, "tool_sequence": check_tool_sequence}
