"""Checks for the suite tasks (suites/*.json), ported from aibench/scoring.
Each takes the reply text and the check spec and returns (score 0-1, note).
python_func executes model-generated code (separate `python -I` process with a timeout)."""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

# --- pulling code out of replies ------------------------------------------

_FENCE = re.compile(
    r"```[ \t]*([\w+-]*)[ \t]*\r?\n(.*?)```",
    re.DOTALL,
)


def code_blocks(text: str, lang: str | None = None) -> list[str]:
    """Return fenced code blocks, optionally filtered to a language tag.

    Language matching is lenient: a block tagged `python` matches lang="py"
    and vice versa. If no fenced block matches, returns an empty list.
    """
    out: list[str] = []
    aliases = _lang_aliases(lang) if lang else None
    for tag, body in _FENCE.findall(text):
        if aliases is None or tag.lower() in aliases:
            out.append(body.strip("\n"))
    return out


def best_code(text: str, lang: str | None = None) -> str:
    """Best-effort single code block: the first matching fenced block, else
    the whole text stripped (some models omit fences)."""
    blocks = code_blocks(text, lang)
    if blocks:
        return blocks[0]
    # Fall back to any fenced block regardless of language.
    if lang:
        any_block = code_blocks(text, None)
        if any_block:
            return any_block[0]
    return text.strip()


def _lang_aliases(lang: str) -> set[str]:
    lang = lang.lower()
    groups = [
        {"python", "py", "python3"},
        {"sql", "sqlite", "postgresql", "mysql"},
        {"json", "json5"},
    ]
    for g in groups:
        if lang in g:
            return g | {""}       # allow untagged blocks too
    return {lang, ""}


# --- code execution -------------------------------------------------------

# The candidate code goes FIRST so that a leading `from __future__ import ...`
# (which Python requires to be the first statement in the file) stays valid.
# The harness imports/logic follow it — imports are legal anywhere except
# __future__, and reading the LAST stdout line tolerates any prints the
# candidate emits.
_PY_DRIVER = '''\
{code}

import json as _j, sys as _s
_cases = _j.loads(_s.argv[1])
_out = []
for _c in _cases:
    try:
        _r = {func}(*_c["args"])
        _out.append({{"ok": True, "val": _r}})
    except Exception as _e:
        _out.append({{"ok": False, "err": repr(_e)}})
print(_j.dumps(_out))
'''


def check_python_func(text: str, spec: dict) -> tuple[float, str]:
    code = best_code(text, "python")
    func = spec["func"]
    cases = spec["cases"]
    timeout = spec.get("timeout", 10)
    if func not in code:
        return 0.0, f"function `{func}` not found in output"

    driver = _PY_DRIVER.format(code=code, func=func)
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "cand.py"
        script.write_text(driver, encoding="utf-8")
        cmd = [sys.executable, "-I", str(script), json.dumps(cases)]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return 0.0, f"execution timed out (> {timeout}s)"
        if proc.returncode != 0:
            err = (proc.stderr or "").strip().splitlines()
            return 0.0, f"code failed to run: {err[-1] if err else 'error'}"
        try:
            got = json.loads(proc.stdout.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            return 0.0, "could not parse execution output"

    passed = 0
    for case, res in zip(cases, got):
        if res.get("ok") and res.get("val") == case["expect"]:
            passed += 1
    return passed / len(cases), f"{passed}/{len(cases)} cases passed"


def _register_sql_dialect_helpers(con: sqlite3.Connection) -> None:
    """Make the SQLite test DB tolerant of common SQL dialects (MySQL/Postgres).

    SQLite lacks YEAR()/MONTH()/DAY(), so a model that writes valid MySQL like
    `WHERE YEAR(created_at) = 2024` would otherwise error and be wrongly failed.
    We register those as UDFs (dates are ISO 'YYYY-MM-DD' strings here). We can't
    add EXTRACT() as a function (it's syntax, not a call), but YEAR/MONTH/DAY
    cover the overwhelmingly common case."""
    def _part(value, start, end):
        try:
            return int(str(value)[start:end])
        except (ValueError, TypeError):
            return None
    con.create_function("YEAR", 1, lambda v: _part(v, 0, 4))
    con.create_function("MONTH", 1, lambda v: _part(v, 5, 7))
    con.create_function("DAY", 1, lambda v: _part(v, 8, 10))


def check_sql_sqlite(text: str, spec: dict) -> tuple[float, str]:
    sql = best_code(text, "sql")
    # Keep only the first statement (avoid seed/DDL the model might echo).
    sql = sql.split(";")[0].strip()
    # SQLite has no typed literals: DATE '2024-01-01' (valid PostgreSQL/standard SQL) -> '2024-01-01'
    sql = re.sub(r"\b(?:DATE|TIMESTAMP)\s*('\d{4}-\d\d-\d\d)(?: 00:00:00)?'", r"\1'", sql, flags=re.I)
    # nor EXTRACT(YEAR FROM x): rewrite to the YEAR(x) helper (likewise MONTH, DAY)
    sql = re.sub(r"\bEXTRACT\s*\(\s*(YEAR|MONTH|DAY)\s+FROM\s+", r"\1(", sql, flags=re.I)
    if not re.search(r"\bselect\b", sql, re.I):
        return 0.0, "no SELECT statement found"

    names = set(spec.get("customer_names", []))
    expected = spec["expect_order"]
    con = sqlite3.connect(":memory:")
    _register_sql_dialect_helpers(con)
    try:
        con.executescript(spec["setup"])
        rows = con.execute(sql).fetchall()
    except sqlite3.Error as e:
        return 0.1, f"query error: {e}"
    finally:
        con.close()

    # Pull the customer-name cell out of each row (column order agnostic).
    got = []
    for row in rows:
        for cell in row:
            if isinstance(cell, str) and cell in names:
                got.append(cell)
                break

    exec_score = 0.3
    count_score = 0.2 if len(rows) == len(expected) else 0.0
    order_hits = sum(1 for i, n in enumerate(expected) if i < len(got) and got[i] == n)
    order_score = 0.5 * (order_hits / len(expected))
    total = exec_score + count_score + order_score
    return total, f"top-{len(expected)} order {order_hits}/{len(expected)} correct"


# --- text / format checks -------------------------------------------------

def last_boxed(text: str) -> tuple[str, str] | None:
    """(content, what follows) of the last LaTeX \\boxed{...}, matching nested braces."""
    start = text.rfind("\\boxed{")
    if start < 0:
        return None
    begin, depth = start + len("\\boxed{"), 1
    for i in range(begin, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if not depth:
            return text[begin:i], text[i + 1:]
    return None


def check_answer_match(text: str, spec: dict) -> tuple[float, str]:
    """For reasoning tasks: is the correct final answer present? `answers` lists
    acceptable answer strings (bare values, no '$'). Matching is word-boundary
    (so "8" won't match inside "18") and comma-insensitive (2,250 == 2250). The
    final line(s) score full credit; the answer merely appearing somewhere in
    the working scores partial (reasoned to it but didn't state it clearly)."""
    answers = spec["answers"]
    # Normalize: drop thousands commas, strip markdown emphasis (**bold**, `code`, # ).
    text = re.sub(r"(?<=\d),(?=\d)", "", text or "")
    text = re.sub(r"[*`#]", "", text)

    def found(region: str) -> bool:
        low = region.lower()
        for a in answers:
            aa = re.sub(r"(?<=\d),(?=\d)", "", str(a)).strip().lstrip("$").lower()
            if aa and re.search(r"(?<!\w)" + re.escape(aa) + r"(?!\w)", low):
                return True
        return False

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    # 1) The last line is the answer by convention (handles "…\n160", "…\ncat",
    #    and "Final Answer:\n160" where the value is on its own line).
    if lines and found(lines[-1]):
        return 1.0, f"answer '{answers[0]}' on the final line"
    # A LaTeX \boxed{} answer, usually followed by a line that only closes the maths. When nothing
    # else follows, it is the stated answer, right or wrong.
    boxed = last_boxed(text)
    if boxed:
        content, rest = boxed
        ends_reply = not re.sub(r"\\\]|\\\)|[\s$*._`]", "", rest)
        if ends_reply:
            if found(content.replace("{,}", "")):
                return 1.0, f"answer '{answers[0]}' boxed as the final answer"
            return 0.0, f"boxed a different final answer than '{answers[0]}'"
    # 2) Explicit final-answer marker: score strictly on the marker line plus
    #    everything after it, so a stated wrong answer is wrong even if the right
    #    value appears earlier in the working.
    for i in range(len(lines) - 1, -1, -1):
        if re.search(r"final\s+answer|answer\s*[:=]", lines[i], re.I):
            region = " ".join(lines[i:])
            if found(region):
                return 1.0, f"answer '{answers[0]}' stated as the final answer"
            return 0.0, f"stated a different final answer than '{answers[0]}'"
    # 3) Present somewhere in the working but never stated as the answer.
    if found(text):
        return 0.6, f"answer '{answers[0]}' present but not stated as the final answer"
    return 0.0, f"expected answer '{answers[0]}' not found"


_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+\S")


def check_bullets(text: str, spec: dict) -> tuple[float, str]:
    n = spec["n"]
    max_words = spec.get("max_words")
    bullets = [ln for ln in text.splitlines() if _BULLET.match(ln)]
    if not bullets:
        return 0.0, "no bullet points found"
    count_score = 1.0 if len(bullets) == n else max(0.0, 1 - abs(len(bullets) - n) / n)
    if max_words:
        ok = sum(1 for b in bullets if len(b.split()) - 1 <= max_words)
        words_score = ok / len(bullets)
        return 0.5 * count_score + 0.5 * words_score, (
            f"{len(bullets)} bullets, {ok} within {max_words} words"
        )
    return count_score, f"{len(bullets)} bullets (wanted {n})"


def check_keyword_coverage(text: str, spec: dict) -> tuple[float, str]:
    text = text.lower()
    keywords = spec["keywords"]
    hits = 0
    for kw in keywords:
        options = kw if isinstance(kw, list) else [kw]
        if any(o.lower() in text for o in options):
            hits += 1
    return hits / len(keywords), f"{hits}/{len(keywords)} key concepts covered"


def check_no_keywords(text: str, spec: dict) -> tuple[float, str]:
    """Inverse of keyword_coverage: penalizes words/phrases the prompt forbade.
    Used for multi-constraint instruction-following tasks where dropping a
    "don't mention X" constraint under cognitive load is exactly the failure
    mode being tested."""
    text = text.lower()
    forbidden = spec["forbidden"]
    hit = [kw for kw in forbidden if kw.lower() in text]
    if hit:
        return 1 - len(hit) / len(forbidden), f"used forbidden word(s): {', '.join(hit)}"
    return 1.0, f"avoided all {len(forbidden)} forbidden word(s)"


def check_word_count(text: str, spec: dict) -> tuple[float, str]:
    # a token needs a letter or digit: a spaced dash, bullet or "**" is not a word
    words = sum(1 for t in text.split() if re.search(r"[^\W_]", t))
    lo, hi = spec.get("min", 0), spec.get("max", 10**9)
    if lo <= words <= hi:
        return 1.0, f"{words} words (target {lo}-{hi})"
    # Linear falloff: zero once the miss equals the target span.
    span = max(hi - lo, 1)
    miss = (lo - words) if words < lo else (words - hi)
    return max(0.0, 1 - miss / span), f"{words} words (target {lo}-{hi})"


# a lone opening line marked up as a heading, bold or italic
_TITLE = re.compile(r"#{1,6}[ \t]+[^\n]+|(\*\*|__|\*|_)(?=\S)[^\n]+(?<=\S)\1")


def check_stanza_count(text: str, spec: dict) -> tuple[float, str]:
    n = spec["n"]
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    if len(blocks) > 1 and _TITLE.fullmatch(blocks[0]):
        blocks = blocks[1:]          # the poem's title is not a stanza
    score = 1.0 if len(blocks) == n else max(0.0, 1 - abs(len(blocks) - n) / n)
    return score, f"{len(blocks)} stanzas (wanted {n})"


def check_sentence_count(text: str, spec: dict) -> tuple[float, str]:
    n = spec["n"]
    text = re.sub(r"(?<=\d)\.(?=\d)", "", text)      # a decimal point ("1.4-inch") ends nothing
    sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    score = 1.0 if len(sents) == n else max(0.0, 1 - abs(len(sents) - n) / max(n, 1))
    return score, f"{len(sents)} sentence(s) (wanted {n})"


def check_acrostic(text: str, spec: dict) -> tuple[float, str]:
    """First letters of the poem's lines should spell `word`. Lines whose first
    character isn't a letter (blank lines, a title with punctuation) are skipped
    leniently by taking the first alphabetic character of each non-empty line."""
    word = spec["word"].upper()
    initials = []
    for ln in text.splitlines():
        s = ln.strip()
        if s and s[0].isalpha():
            initials.append(s[0].upper())
    got = "".join(initials)
    hits = sum(1 for i, c in enumerate(word) if i < len(got) and got[i] == c)
    return hits / len(word), f"initials {got[:len(word)]!r} vs {word!r}: {hits}/{len(word)}"


CHECKS: dict[str, Callable[[str, dict], tuple[float, str]]] = {
    "python_func": check_python_func,
    "answer_match": check_answer_match,
    "sql_sqlite": check_sql_sqlite,
    "bullets": check_bullets,
    "keyword_coverage": check_keyword_coverage,
    "no_keywords": check_no_keywords,
    "word_count": check_word_count,
    "stanza_count": check_stanza_count,
    "sentence_count": check_sentence_count,
    "acrostic": check_acrostic,
}


def run_check(text: str, spec: dict) -> tuple[float, str]:
    fn = CHECKS.get(spec.get("type", ""))
    if fn is None:
        return 0.0, f"unknown check type '{spec.get('type')}'"
    try:
        return fn(text, spec)
    except Exception as e:  # a bad check shouldn't crash the whole run
        return 0.0, f"check error: {type(e).__name__}: {e}"
