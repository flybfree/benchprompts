import re

def parse_kv(line):
    s, i, n, out = line, 0, len(line), {}
    def ws():
        nonlocal i
        while i < n and s[i].isspace(): i += 1
    ws()
    if i >= n: return out
    while True:
        ws(); m = re.compile(r"[A-Za-z_][A-Za-z0-9_]*").match(s, i)
        if not m: raise ValueError("key")
        key = m.group(0); i = m.end(); ws()
        if i >= n or s[i] != "=": raise ValueError("=")
        i += 1; ws()
        if i < n and s[i] == '"':
            i += 1; buf = []
            while True:
                if i >= n: raise ValueError("unterminated")
                c = s[i]
                if c == "\\" and i + 1 < n: buf.append(s[i + 1]); i += 2
                elif c == '"': i += 1; break
                else: buf.append(c); i += 1
            val = "".join(buf)
        else:
            j = s.find(",", i); j = n if j < 0 else j; val = s[i:j].strip(); i = j
        out[key] = val; ws()
        if i >= n: return out
        if s[i] != ",": raise ValueError("sep")
        i += 1
