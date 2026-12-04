<!-- lang: python -->
<!-- tags: debugging -->
<!-- tier: 2 -->
The function below is supposed to return the `k` most frequent words in `text`
(case-insensitive, words are runs of letters/apostrophes), ordered by count descending,
ties broken alphabetically. It has several bugs. Return the corrected full `solution.py`,
keeping the name `top_k_words(text, k)`.

```python
import re
from collections import defaultdict

def top_k_words(text, k):
    counts = defaultdict(int)
    for word in re.findall(r"[a-z']+", text):
        counts[word] += 1
    items = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]))
    return [w for w, c in items[:k]]
```

Also: `k <= 0` returns `[]`; `k` larger than the number of distinct words returns all words;
return a list of strings only (no counts).
