function deepClone(v, seen = new Map()) {
  if (v === null || typeof v !== "object") return v;
  if (seen.has(v)) return seen.get(v);
  let c;
  if (v instanceof Date) return new Date(v.getTime());
  if (v instanceof RegExp) return new RegExp(v.source, v.flags);
  if (v instanceof Map) { c = new Map(); seen.set(v, c); for (const [k, x] of v) c.set(deepClone(k, seen), deepClone(x, seen)); return c; }
  if (v instanceof Set) { c = new Set(); seen.set(v, c); for (const x of v) c.add(deepClone(x, seen)); return c; }
  c = Array.isArray(v) ? [] : Object.create(Object.getPrototypeOf(v)); seen.set(v, c);
  for (const k of Reflect.ownKeys(v)) { const d = Object.getOwnPropertyDescriptor(v, k); if (d.enumerable) c[k] = deepClone(v[k], seen); }
  return c;
}
function deepEqual(a, b, seen = []) {
  if (a === b || (a !== a && b !== b)) return true;
  if (typeof a !== "object" || typeof b !== "object" || !a || !b) return false;
  if (Object.getPrototypeOf(a) !== Object.getPrototypeOf(b)) return false;
  for (const [x, y] of seen) if (x === a && y === b) return true;
  seen = seen.concat([[a, b]]);
  if (a instanceof Date) return a.getTime() === b.getTime();
  if (a instanceof RegExp) return a.source === b.source && a.flags === b.flags;
  if (a instanceof Map) {
    if (a.size !== b.size) return false;
    outer: for (const [k, x] of a) { if (b.has(k)) { if (!deepEqual(x, b.get(k), seen)) return false; continue; }
      for (const [k2, y] of b) if (deepEqual(k, k2, seen) && deepEqual(x, y, seen)) continue outer; return false; }
    return true;
  }
  if (a instanceof Set) {
    if (a.size !== b.size) return false;
    const rest = [...b];
    outer2: for (const x of a) { if (b.has(x)) continue; for (let i = 0; i < rest.length; i++) if (deepEqual(x, rest[i], seen)) { rest.splice(i, 1); continue outer2; } return false; }
    return true;
  }
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const ka = Reflect.ownKeys(a).filter(k => Object.getOwnPropertyDescriptor(a, k).enumerable), kb = Reflect.ownKeys(b).filter(k => Object.getOwnPropertyDescriptor(b, k).enumerable);
  if (ka.length !== kb.length) return false;
  return ka.every(k => Object.prototype.hasOwnProperty.call(b, k) && deepEqual(a[k], b[k], seen));
}
module.exports = { deepClone, deepEqual };
