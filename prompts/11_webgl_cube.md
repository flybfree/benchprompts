<!-- lang: webgl -->
<!-- tags: webgl,3d,math -->
<!-- scoring: manual -->
<!-- tier: 3 -->
Build a lit, rotating 3D cube with raw WebGL 1 and NO math libraries (no gl-matrix, no three.js): write your own 4x4 matrix helpers.

Requirements:
- `<canvas>` filling the window, resized correctly with `gl.viewport`, aspect ratio taken from the canvas size.
- Cube geometry with 24 vertices (4 per face) so each face has its own flat normal and its own colour. Upload positions, normals and colours with `gl.createBuffer` / `gl.bufferData`, and draw with an index buffer (`ELEMENT_ARRAY_BUFFER`) using `gl.drawElements`.
- Your own functions for a perspective matrix (using `Math.tan`), rotation about X and Y, translation, and matrix multiply. Matrices are column-major `Float32Array`s uploaded with `gl.uniformMatrix4fv`. Also upload a normal matrix (or rotate normals using the model rotation) so lighting stays correct while rotating.
- Vertex and fragment shaders with compile/link error logging. Fragment shader does directional diffuse lighting with `normalize` and `dot`, plus a small ambient term.
- `gl.enable(gl.DEPTH_TEST)` and clear both colour and depth buffers every frame.
- Auto-rotate slowly; dragging with the mouse (`mousedown`/`mousemove`/`mouseup`) rotates the cube manually and the auto-rotation resumes 2 seconds after release.
- Loop with `requestAnimationFrame`. A small on-page label shows the current FPS.
