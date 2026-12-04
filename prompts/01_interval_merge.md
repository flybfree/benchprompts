<!-- lang: python -->
<!-- tags: algorithms -->
<!-- tier: 1 -->
Write `merge_intervals(intervals)`.

Input: a list of `(start, end)` integer tuples, possibly unsorted, with `start <= end`.
Output: a sorted list of `(start, end)` tuples where all overlapping or touching intervals are merged
(e.g. (1,3) and (3,5) merge to (1,5); (1,2) and (3,4) do not merge because integers 2 and 3 are not equal).

Requirements:
- Do not mutate the input.
- Empty input returns `[]`.
- Intervals fully contained in others must be absorbed.
- Time complexity O(n log n).
