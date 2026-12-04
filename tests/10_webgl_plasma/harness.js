(async () => {
  try {
    if (!(await setup())) { finish(); return; }
    const C = out.checks, M = out.metrics;
    const slider = document.querySelector('input[type=range]'), sel = document.querySelector('select');
    const motion = async n => diff(await snap(1), await snap(n));       // change over n frames
    const A = await snap(5);
    M.stdev = +stdev(A).toFixed(2);
    C.renders_nonblank = M.stdev > 8;
    if (slider) setInput(slider, Math.min(Math.max(1, +slider.min), +slider.max));
    M.motion_default = +(await motion(60)).toFixed(2);
    C.animates = M.motion_default > 1.5;
    if (slider) {
      setInput(slider, slider.min); await snap(3);
      M.motion_speed_min = +(await motion(60)).toFixed(3);
      setInput(slider, 1); await snap(3);
      M.motion_speed_1 = +(await motion(4)).toFixed(2);          // short gap: long gaps saturate
      setInput(slider, slider.max); await snap(3);
      M.motion_speed_max = +(await motion(4)).toFixed(2);
      C.speed_zero_freezes = M.motion_speed_min < 0.15 * M.motion_speed_1 && M.motion_speed_min < 1;
      C.speed_scales = M.motion_speed_max > 1.3 * M.motion_speed_1;
      setInput(slider, 1); await snap(3);
    }
    // mouse: change from a big mouse jump versus the change from one frame of time alone
    const r = cv.getBoundingClientRect(), P = (fx, fy) => [r.left + r.width * fx, r.top + r.height * fy];
    moveTo(...P(0.5, 0.5)); const base1 = await snap(1), base2 = await snap(1);
    M.mouse_baseline = +diff(base1, base2).toFixed(3);
    moveTo(...P(0.2, 0.2)); const e1 = await snap(1); moveTo(...P(0.8, 0.8)); const e2 = await snap(1);
    M.mouse_change = +diff(e1, e2).toFixed(3);
    C.mouse_warps = M.mouse_change > Math.max(3 * M.mouse_baseline, 1.0);
    // palettes
    if (sel && sel.options.length >= 3) {
      const means = [];
      for (const o of [...sel.options]) { setInput(sel, o.value); means.push(meanRGB(await snap(3))); }
      const kept = [];
      for (const m of means) if (kept.every(k => Math.hypot(m[0] - k[0], m[1] - k[1], m[2] - k[2]) > 15)) kept.push(m);
      M.palettes_distinct = kept.length;
      C.palettes_distinct = kept.length >= 3;
    } else C.palettes_distinct = false;
    C.no_errors = (window.__errs || []).length === 0 && gl.getError() === 0;
    M.errors = (window.__errs || []).slice(0, 3);
  } catch (e) { out.error = String(e && e.message || e); }
  finish();
})();
