<!-- lang: node -->
<!-- tags: javascript,data-structures -->
<!-- tier: 2 -->
Write two functions and export them: `module.exports = { deepClone, deepEqual }`.

`deepClone(value)` returns a deep copy supporting: primitives, plain objects, arrays, `Date`, `Map`, `Set`, `RegExp` (preserve flags), and circular references (the clone must preserve the cycle structure, and shared references stay shared within the clone). Functions are returned as-is (same reference). Do not use `structuredClone` or `JSON.parse/stringify`. Property order and own symbol keys are preserved.

`deepEqual(a, b)` returns a boolean using the same type support:
- `NaN` equals `NaN`; `0` and `-0` are equal; `1` and `"1"` are not.
- Objects compare own enumerable keys regardless of key order; arrays compare in order; `Date` by time value; `RegExp` by source and flags; `Map` by key/value pairs (insertion order irrelevant, keys compared by identity or SameValueZero); `Set` by membership of primitives and by deep equality for objects.
- An array never equals a plain object with the same keys; objects with different prototypes are not equal.
- Must not infinite-loop on circular structures: two structurally identical cyclic graphs are equal.
