import sys, asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import *
out = sys.argv[1]
try: f = load(out).top_k_words
except BaseException: emit({"import": False}, 7); sys.exit()
run_cases({
 "case_insensitive": lambda: f("The the THE cat cat dog", 2) == ["the", "cat"],
 "desc_order": lambda: f("a b b c c c", 3) == ["c", "b", "a"],
 "tie_alpha": lambda: f("b a c", 2) == ["a", "b"],
 "apostrophes": lambda: f("don't Don't stop", 1) == ["don't"],
 "punctuation": lambda: f("Hello, world! hello.", 1) == ["hello"],
 "k_nonpositive": lambda: f("a b", 0) == [] and f("a b", -3) == [],
 "k_large_strings_only": lambda: f("b a a", 10) == ["a", "b"] and f("", 3) == [],
})
