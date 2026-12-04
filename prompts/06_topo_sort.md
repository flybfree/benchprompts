<!-- lang: python -->
<!-- tags: algorithms -->
<!-- tier: 2 -->
Write `topo_sort(deps: dict[str, list[str]]) -> list[str]`.

`deps[x]` lists the nodes that `x` depends on (they must appear BEFORE `x` in the output).
Nodes that appear only as dependencies (not as keys) must still be included in the output.

- The output must be deterministic: among all nodes that are ready at any step, pick the alphabetically smallest.
- If there is a cycle (including a self-dependency), raise `ValueError` whose message contains one cycle's nodes joined by `" -> "`, e.g. `"cycle: a -> b -> a"`.
- Do not mutate the input. Empty dict returns `[]`.
- Must handle 100,000 nodes in a chain without hitting the recursion limit.
