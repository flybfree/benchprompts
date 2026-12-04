<!-- lang: webgl -->
<!-- tags: webgl,shaders,graphics -->
<!-- scoring: manual -->
<!-- tier: 2 -->
Build an animated fragment-shader "plasma" effect using raw WebGL 1 (`canvas.getContext("webgl")`).

Requirements:
- A full-window `<canvas>` that resizes with the window and accounts for `devicePixelRatio`; call `gl.viewport` after every resize.
- Draw a full-screen quad (two triangles or one large triangle) with a vertex shader and a fragment shader you compile and link yourself. If compilation or linking fails, log `gl.getShaderInfoLog` / `gl.getProgramInfoLog` to the console and show the message in an on-page overlay.
- The fragment shader must declare `precision mediump float;` and use these uniforms: `u_time` (seconds, float), `u_resolution` (vec2, pixels), `u_mouse` (vec2, pixels), `u_palette` (int in 0..2) and `u_speed` (float).
- The plasma must combine at least four `sin`/`cos` terms of position and time, and the mouse position must visibly warp the pattern (for example by distance to the mouse).
- Provide three palettes (e.g. fire, ocean, neon) selected by `u_palette`.
- UI overlay (top-left, semi-transparent): a `<select>` to choose the palette and an `<input type="range">` for animation speed (0 to 3). Both must update the uniforms live.
- Animate with `requestAnimationFrame`. Track the mouse with `mousemove`, converting to the canvas pixel coordinates with the Y axis flipped to match GL.
