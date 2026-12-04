import importlib.util, json, re, sys, time
from pathlib import Path

def load(outdir, name="solution.py"):
    spec = importlib.util.spec_from_file_location("solution", Path(outdir) / name)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def source(outdir, name="solution.py"):
    try: return (Path(outdir) / name).read_text(encoding="utf-8")
    except Exception: return ""

def run_cases(cases):
    """cases: {name: zero-arg callable returning truthy on pass}; exceptions count as fail."""
    detail = {}
    for k, fn in cases.items():
        try: detail[k] = bool(fn())
        except BaseException: detail[k] = False
    emit(detail)

def raises(exc, fn, *a, **kw):
    try: fn(*a, **kw)
    except exc: return True
    except BaseException: return False
    return False

def emit(detail, total=None):
    print(json.dumps({"passed": sum(bool(v) for v in detail.values()),
                      "total": total or len(detail), "detail": detail}))

def html_static(outdir, builder):
    """builder(h, hl) -> {check: bool}. Static analysis only (no browser)."""
    h = source(outdir, "solution.html"); hl = h.lower()
    if not h:
        emit({"file": False}, total=builder("", "").__len__()); return
    emit(builder(h, hl))

COMMON_HTML = lambda hl: {
    "html_doc": "<html" in hl and "<canvas" in hl and "<script" in hl,
    "no_external": not re.search(r'<(script|link)[^>]+(src|href)\s*=\s*["\']?(https?:)?//', hl),
    "no_placeholder": not re.search(r'(//|/\*)\s*(\.\.\.|todo|implement|rest of|your code)', hl) and "omitted" not in hl,
    "raf": "requestanimationframe" in hl,
}
