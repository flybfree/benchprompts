const path = require("path"), assert = require("assert");
let m; try { m = require(path.resolve(process.argv[2], "solution.js")); } catch (e) { m = {}; }
const { deepClone, deepEqual } = m;
const T = {
  clone_basic() { const o = { a: [1, { b: 2 }], d: new Date(5) }; const c = deepClone(o); return c !== o && c.a !== o.a && c.a[1] !== o.a[1] && c.d !== o.d && c.d.getTime() === 5 && c.a[1].b === 2; },
  clone_map_set_regexp() { const o = { m: new Map([["k", { x: 1 }]]), s: new Set([1, 2]), r: /ab+/gi }; const c = deepClone(o);
    return c.m !== o.m && c.m.get("k") !== o.m.get("k") && c.m.get("k").x === 1 && c.s.has(2) && c.s !== o.s && c.r !== o.r && c.r.flags === "gi" && c.r.source === "ab+"; },
  clone_circular() { const o = { n: 1 }; o.self = o; o.arr = [o]; const c = deepClone(o); return c !== o && c.self === c && c.arr[0] === c; },
  clone_shared_refs() { const s = { v: 1 }; const c = deepClone({ a: s, b: s }); return c.a === c.b && c.a !== s; },
  clone_symbols_fn() { const sym = Symbol("k"), f = () => 1; const c = deepClone({ [sym]: 5, f }); return c[sym] === 5 && c.f === f; },
  clone_prims() { return deepClone(5) === 5 && deepClone(null) === null && deepClone(undefined) === undefined && Number.isNaN(deepClone(NaN)); },
  eq_basic() { return deepEqual({ a: 1, b: [1, 2] }, { b: [1, 2], a: 1 }) && !deepEqual({ a: 1 }, { a: 2 }) && !deepEqual([1, 2], [2, 1]); },
  eq_special_numbers() { return deepEqual(NaN, NaN) && deepEqual(0, -0) && !deepEqual(1, "1") && !deepEqual(null, undefined); },
  eq_types() { return !deepEqual([], {}) && !deepEqual({ 0: 1 }, [1]) && deepEqual(new Date(3), new Date(3)) && !deepEqual(new Date(3), new Date(4))
    && deepEqual(/a/g, /a/g) && !deepEqual(/a/g, /a/i); },
  eq_map_set() { return deepEqual(new Map([[1, 2], [3, 4]]), new Map([[3, 4], [1, 2]])) && !deepEqual(new Map([[1, 2]]), new Map([[1, 3]]))
    && deepEqual(new Set([1, { a: 1 }]), new Set([{ a: 1 }, 1])) && !deepEqual(new Set([1]), new Set([1, 2])); },
  eq_prototypes() { class A { constructor() { this.x = 1; } } return !deepEqual(new A(), { x: 1 }) && deepEqual(new A(), new A()); },
  eq_circular() { const a = { n: 1 }; a.s = a; const b = { n: 1 }; b.s = b; const c = { n: 2 }; c.s = c; return deepEqual(a, b) && !deepEqual(a, c); },
};
const detail = {};
for (const [k, fn] of Object.entries(T)) { try { detail[k] = !!fn(); } catch (e) { detail[k] = false; } }
console.log(JSON.stringify({ passed: Object.values(detail).filter(Boolean).length, total: Object.keys(T).length, detail }));
