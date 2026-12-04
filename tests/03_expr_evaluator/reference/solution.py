import re
_TOK = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|(\*\*|//|[-+*/%()]))")

def evaluate(expr):
    toks, i = [], 0
    expr = expr.rstrip()
    while i < len(expr):
        m = _TOK.match(expr, i)
        if not m: raise ValueError("bad token")
        toks.append(("n", float(m.group(1)) if ("." in m.group(1)) else int(m.group(1))) if m.group(1) else ("o", m.group(2)))
        i = m.end()
    if not toks: raise ValueError("empty")
    pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else (None, None)
    def eat(): t = toks[pos[0]]; pos[0] += 1; return t
    def add():
        v = mul()
        while peek() in (("o", "+"), ("o", "-")):
            o = eat()[1]; r = mul(); v = v + r if o == "+" else v - r
        return v
    def mul():
        v = unary()
        while peek()[0] == "o" and peek()[1] in ("*", "/", "//", "%"):
            o = eat()[1]; r = unary()
            if o == "*": v *= r
            else:
                if r == 0: raise ZeroDivisionError
                v = v / r if o == "/" else v // r if o == "//" else v % r
        return v
    def unary():
        if peek() in (("o", "-"), ("o", "+")):
            o = eat()[1]; v = unary(); return -v if o == "-" else v
        return power()
    def power():
        b = atom()
        if peek() == ("o", "**"):
            eat(); return b ** unary()
        return b
    def atom():
        k, v = peek()
        if k == "n": eat(); return v
        if (k, v) == ("o", "("):
            eat(); r = add()
            if peek() != ("o", ")"): raise ValueError("paren")
            eat(); return r
        raise ValueError("unexpected")
    r = add()
    if pos[0] != len(toks): raise ValueError("trailing")
    return r
