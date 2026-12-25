<!-- lang: html -->
<!-- tags: 3d,graphics,shaders,simulation -->
<!-- scoring: manual -->
<!-- tier: 3 -->
<!-- preamble: none -->
Build a photorealistic 3D maritime simulation titled "AURELIA — A 36-Gun Ship Under Sail · 1794" using Three.js and custom GLSL shaders in a SINGLE self-contained HTML file (100% procedural, zero external assets).

- Ocean & Fluid Physics: Infinite animated ocean using multi-directional Gerstner waves in GLSL with Fresnel sky reflection, subsurface teal scattering, golden specular sun-glitter trail, and a dynamic foamy bow wave and trailing stern wake that reacts to ship speed.
- Ship Buoyancy & Motion: Couple the vessel to the wave field so the hull realistically pitches, rolls, and heaves with wave height and wind strength.
- 3D Frigate Model: Procedurally model a 3-masted 18th-century wooden frigate with a planked dark-wood/ochre-striped hull, gunports with cannons, stern gallery, bowsprit, masts, yards, rigging/shrouds, stern ensign flag, and cloth-shaded billowing canvas sails with warm backlit translucency.
- Sky & Lighting: Procedural atmospheric sky dome with volumetric cloud layer, dynamic sun position (sunrise to night), ACESFilmicToneMapping, and soft shadows.
- Interactive HUD (top-right glass panel):
  - Camera Views: Overview, Broadside, Bow, Stern, Waterline, Helm, Deck, Crow's Nest, Masthead + smooth OrbitControls.
  - Environment Sliders: Time of Day, Wind Speed (m/s), Cloud Cover (%).
  - Sail States: All Sail, Topsails, Furled (animating sail deployment).
  - Options: Auto-orbit, Pause, Quality selector, plus top-left title and live FPS counter.

Ensure clean, error-free code running smoothly at 60 FPS. Output ONLY the complete, 100% working single HTML file.
