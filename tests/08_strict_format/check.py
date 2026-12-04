import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: f = load(out).parse_kv
except BaseException: emit({"import": False}, 8); sys.exit()
run_cases({
 "basic": lambda: f('name="John Smith", age=42') == {"name": "John Smith", "age": "42"},
 "escaped_quote_comma": lambda: f(r'note="said \"hi\", left"') == {"note": 'said "hi", left'},
 "empty_value": lambda: f('empty=""') == {"empty": ""},
 "backslash": lambda: f(r'p="a\\b"') == {"p": "a\\b"},
 "whitespace": lambda: f('  a = 1 ,b= "x y" ,  c=z  ') == {"a": "1", "b": "x y", "c": "z"},
 "duplicates": lambda: f("a=1, a=2") == {"a": "2"},
 "empty_input": lambda: f("") == {} and f("   ") == {},
 "errors": lambda: all(raises(ValueError, f, s) for s in ['a="x', "a", "1a=2", "a b=1", '=1']),
})
