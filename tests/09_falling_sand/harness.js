// Injected into a model's solution.html and run in headless Chrome (virtual time).
// Drives the page like a user (select material, drag-paint, wait), reads canvas pixels,
// and writes a JSON result element.
(async () => {
  const out = {};
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const done = () => { const p = document.createElement('pre'); p.id = '__bench_result'; p.textContent = JSON.stringify(out); document.body.appendChild(p); };
  try {
    await sleep(300);
    window.__frames(10);
    const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.width * b.height - a.width * a.height)[0];
    if (!cv) throw new Error('no canvas');
    const fire = (el, type, x, y) => {
      const o = {bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0, buttons: /up$/.test(type) ? 0 : 1, pointerId: 1, pointerType: 'mouse', isPrimary: true, view: window};
      el.dispatchEvent(new (type.startsWith('pointer') ? PointerEvent : MouseEvent)(type, o));
    };
    const pick = name => {
      const re = new RegExp(name, 'i');
      const text = e => (e.textContent || '') + ' ' + (e.value || '') + ' ' + ((e.dataset && (e.dataset.material || e.dataset.type || e.dataset.m)) || '') + ' ' + (e.id || '');
      for (const sel of ['button,[role=button],input[type=radio],label,[data-material],[data-type]', 'li,div,span,a']) {
        const c = [...document.querySelectorAll(sel)].filter(e => re.test(text(e)) && !e.contains(cv) && e.children.length < 4)
          .sort((a, b) => (a.textContent || '').length - (b.textContent || '').length);
        if (c.length) { c[0].click(); return true; }
      }
      return false;
    };
    const frames = n => window.__frames(n);
    const clearAll = async () => { const b = [...document.querySelectorAll('button')].find(e => /clear/i.test(e.textContent)); if (b) b.click(); frames(3); await sleep(20); };
    const paint = async (fx, fy, ms) => {
      const r = cv.getBoundingClientRect(), x = r.left + r.width * fx, y = r.top + r.height * fy;
      fire(cv, 'pointerdown', x, y); fire(cv, 'mousedown', x, y);
      const n = Math.round(ms / (1000 / 60));
      for (let k = 0; k < n; k++) {
        const jx = x + (k % 5 - 2);
        fire(cv, 'pointermove', jx, y); fire(cv, 'mousemove', jx, y); frames(1);
      }
      for (const el of [cv, window]) { fire(el, 'pointerup', x, y); fire(el, 'mouseup', x, y); }
    };
    const COL = {water: [69, 123, 157], sand: [233, 196, 106], acid: [85, 255, 51], wall: [108, 117, 125]};
    const analyse = mat => {
      const w = cv.width, h = cv.height, d = cv.getContext('2d').getImageData(0, 0, w, h).data, c = COL[mat];
      const rows = new Array(h).fill(0);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        if (Math.abs(d[i] - c[0]) < 28 && Math.abs(d[i + 1] - c[1]) < 28 && Math.abs(d[i + 2] - c[2]) < 28) rows[y]++;
      }
      const ys = rows.map((n, y) => n ? y : -1).filter(y => y >= 0);
      if (!ys.length) return {volume: 0};
      // per-column height of the mass: a level pool has peak/mean close to 1, a mound is 1.5-2
      const cols = new Array(w).fill(0);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        if (Math.abs(d[i] - c[0]) < 28 && Math.abs(d[i + 1] - c[1]) < 28 && Math.abs(d[i + 2] - c[2]) < 28) cols[x]++;
      }
      const used = cols.filter(n => n > 0), peak = Math.max(...used), meanCol = used.reduce((a, b) => a + b, 0) / used.length;
      const top = ys[0], bottom = ys[ys.length - 1], maxRow = Math.max(...rows);
      const topRows = rows.slice(top, top + 3), widthTop = Math.max(...topRows);
      return {volume: rows.reduce((a, b) => a + b, 0), height: bottom - top + 1, widthTop, widthMax: maxRow, flatness: +(widthTop / maxRow).toFixed(3), peakRatio: +(peak / meanCol).toFixed(3), spanCols: used.length, canvas: [w, h]};
    };
    for (const [mat, label, paintMs, settleMs] of [['water', 'Water', 3000, 10000], ['sand', 'Sand', 3000, 5000]]) {
      await clearAll();
      out[mat + '_selected'] = pick(label);
      await paint(0.5, 0.15, paintMs);
      frames(Math.round(settleMs / (1000 / 60))); await sleep(20);
      out[mat] = analyse(mat);
    }
  } catch (e) { out.error = String(e && e.message || e); }
  done();
})();
