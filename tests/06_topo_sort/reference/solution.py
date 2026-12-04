import heapq

def topo_sort(deps):
    nodes = set(deps)
    for v in deps.values(): nodes.update(v)
    indeg = {n: 0 for n in nodes}; rev = {n: [] for n in nodes}
    for n, ds in deps.items():
        for d in set(ds): indeg[n] += 1; rev[d].append(n)
    h = [n for n, d in indeg.items() if d == 0]; heapq.heapify(h); out = []
    while h:
        n = heapq.heappop(h); out.append(n)
        for m in rev[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    if len(out) != len(nodes):
        rest = {n for n in nodes if indeg[n] > 0}; start = min(rest); path, seen = [], {}
        cur = start
        while cur not in seen:
            seen[cur] = len(path); path.append(cur)
            cur = min(d for d in deps.get(cur, []) if d in rest)
        cyc = path[seen[cur]:] + [cur]
        raise ValueError("cycle: " + " -> ".join(cyc))
    return out
