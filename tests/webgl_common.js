// Shared helpers for the WebGL behaviour harnesses (concatenated before each harness).
const sleep = ms => new Promise(r => setTimeout(r, ms));
const out = {checks: {}, metrics: {}};
const finish = () => {
  const p = document.createElement('pre'); p.id = '__bench_result'; p.textContent = JSON.stringify(out); document.body.appendChild(p);
};
let cv, gl;
const adv = async (n, wait) => { for (let k = 0; k < n; k++) { window.__frames(1); if (wait) await sleep(wait); } };
// Read the framebuffer in the same task as the last frame (otherwise the drawing buffer may be cleared).
const grab = () => {
  const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const S = 40, a = new Float32Array(S * S * 3);
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
    const x = Math.floor((i + 0.5) / S * w), y = Math.floor((j + 0.5) / S * h), o = (y * w + x) * 4, k = (j * S + i) * 3;
    a[k] = px[o]; a[k + 1] = px[o + 1]; a[k + 2] = px[o + 2];
  }
  return {a, px, w, h};
};
const snap = async (n, wait = 0) => { if (n > 1) await adv(n - 1, wait); window.__frames(1); return grab(); };
const diff = (A, B) => { let s = 0; for (let i = 0; i < A.a.length; i++) s += Math.abs(A.a[i] - B.a[i]); return s / A.a.length; };
const meanRGB = A => { const m = [0, 0, 0]; for (let i = 0; i < A.a.length; i += 3) { m[0] += A.a[i]; m[1] += A.a[i + 1]; m[2] += A.a[i + 2]; } return m.map(v => v / (A.a.length / 3)); };
const stdev = A => { const m = meanRGB(A); let s = 0; for (let i = 0; i < A.a.length; i += 3) for (let c = 0; c < 3; c++) s += (A.a[i + c] - m[c]) ** 2; return Math.sqrt(s / A.a.length); };
const fire = (el, type, x, y) => {
  const o = {bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0, buttons: /up$/.test(type) ? 0 : 1, pointerId: 1, pointerType: 'mouse', isPrimary: true, view: window};
  el.dispatchEvent(new (type.startsWith('pointer') ? PointerEvent : MouseEvent)(type, o));
};
const moveTo = (x, y) => { fire(cv, 'pointermove', x, y); fire(cv, 'mousemove', x, y); };
const setInput = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); };
const setup = async () => {
  await sleep(300); window.__frames(5);
  cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0];
  const t = document.createElement('canvas').getContext('webgl');
  if (!t) { out.env_no_gl = true; return false; }
  if (!cv) { out.error = 'no canvas'; return false; }
  gl = cv.getContext('webgl') || cv.getContext('experimental-webgl');
  if (!gl) { out.error = 'page canvas has no webgl context'; return false; }
  return true;
};
