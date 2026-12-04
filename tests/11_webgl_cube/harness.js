(async () => {
  try {
    if (!(await setup())) { finish(); return; }
    const C = out.checks, M = out.metrics, W = 16;               // W ms of timer time per frame (for setTimeout-based logic)
    const A = await snap(5);
    // visible cube: pixels differing from the background (corner) colour
    const bg = [A.px[0], A.px[1], A.px[2]]; let on = 0;
    for (let i = 0; i < A.px.length; i += 4) if (Math.abs(A.px[i] - bg[0]) + Math.abs(A.px[i + 1] - bg[1]) + Math.abs(A.px[i + 2] - bg[2]) > 24) on++;
    M.cube_fraction = +(on / (A.px.length / 4)).toFixed(3);
    C.renders_cube = M.cube_fraction > 0.03 && M.cube_fraction < 0.7;
    const motion = async n => diff(await snap(1, W), await snap(n, W));
    M.auto30 = +(await motion(30)).toFixed(2);
    C.auto_rotates = M.auto30 > 0.4;
    // distinct face colours: quantised colours holding >=2% of cube pixels, best over several frames
    let bestFaces = 0;
    for (let k = 0; k < 4; k++) {
      const S = await snap(25, W), cnt = {}; let tot = 0;
      for (let i = 0; i < S.px.length; i += 4) {
        if (Math.abs(S.px[i] - bg[0]) + Math.abs(S.px[i + 1] - bg[1]) + Math.abs(S.px[i + 2] - bg[2]) <= 24) continue;
        const key = (S.px[i] >> 5) + ',' + (S.px[i + 1] >> 5) + ',' + (S.px[i + 2] >> 5); cnt[key] = (cnt[key] || 0) + 1; tot++;
      }
      bestFaces = Math.max(bestFaces, Object.values(cnt).filter(n => n >= 0.02 * tot).length);
    }
    M.distinct_face_colours = bestFaces;
    C.distinct_faces = bestFaces >= 3;
    // drag
    const r = cv.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height / 2;
    const before = await snap(1, W);
    fire(cv, 'pointerdown', x0, y0); fire(cv, 'mousedown', x0, y0);
    for (let k = 1; k <= 30; k++) { moveTo(x0 + k * 8, y0 + k * 2); await adv(1, W); }
    const during = await snap(1, W);
    M.drag_change = +diff(before, during).toFixed(2);
    C.drag_rotates = M.drag_change > Math.max(2.5, 1.5 * M.auto30);   // clearly more than the same time of auto-rotation
    for (const el of [cv, window]) { fire(el, 'pointerup', x0 + 240, y0 + 60); fire(el, 'mouseup', x0 + 240, y0 + 60); }
    // after release: auto-rotation should wait ~2 s, then resume
    await adv(10, W);
    M.paused30 = +(await motion(30)).toFixed(2);
    C.auto_pauses_after_release = M.paused30 < 0.35 * M.auto30;
    await adv(150, W);
    M.resumed30 = +(await motion(30)).toFixed(2);
    C.auto_resumes = M.resumed30 > 0.6 * M.auto30;
    // fps label
    const cands = [...document.querySelectorAll('body *')].filter(e => /fps/i.test(e.textContent) && e.children.length <= 2 && !e.contains(cv) && !/^(SCRIPT|STYLE)$/.test(e.tagName));
    const txt = cands.map(e => e.textContent).join(' | ');
    M.fps_text = txt.slice(0, 60);
    const mm = txt.match(/(\d+(\.\d+)?)/);
    C.fps_label = !!mm && +mm[1] > 0 && isFinite(+mm[1]);
    C.no_errors = (window.__errs || []).length === 0 && gl.getError() === 0;
    M.errors = (window.__errs || []).slice(0, 3);
  } catch (e) { out.error = String(e && e.message || e); }
  finish();
})();
