import re
from collections import defaultdict

def top_k_words(text, k):
    if k <= 0: return []
    counts = defaultdict(int)
    for word in re.findall(r"[a-z']+", text.lower()):
        counts[word] += 1
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, c in items[:k]]
