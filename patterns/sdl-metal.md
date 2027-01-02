# Two Metal backend diagnoses from SDL

Use these for SDL-style inputs; they are not generic fixes for every renderer.

## constant-vertex

**Symptom:** a batch of sprites uses quad positions in one stream and one tint shared by every sprite/vertex in another. The tint stream has SDL pitch 0. Before editing the shader, inspect the translated vertex descriptor by slot, not the memory layout of a uniform struct.

**Source:** [SDL: vertex pitch 0, 2026-12-26 UTC](https://github.com/libsdl-org/SDL/commit/a388d982237d24883dcb4b0dc525ada270005130). The backend maps that SDL contract to constant stepping, step rate 0, and a positive stride. For this SDL implementation take the largest attribute **end byte in this slot**, with a minimum of 4, then round up to a multiple of 4. Do not forward zero as Metal stride or force every stream to be constant. Example: offset 8 + FLOAT3 fetch width 12 gives 20, not the layout of an MSL float3 field. Another slot's attributes do not affect this result.

**Counterexample/control:** render two differently positioned instances with one known tint, then switch just the tint stream to two distinct per-instance colors with nonzero pitch. Check the second instance changes color without moving. If constant and patterned controls both fail, inspect slots, binding offset and input format before blaming stride. Native compilation/pixel readback is required to sign off.

## cube-blit

**Symptom:** an environment probe looks correct on the sides but a sign or arrow is reflected on the top/bottom after an SDL-style cube-to-texture blit. Inspect the source-region blit, not just sampler addressing or imported image origin.

**Source:** [SDL: Y faces, Metal shader and corresponding backends, 2026-12-24 UTC](https://github.com/libsdl-org/SDL/commit/9a5a7c2a4cdac03d7ff95a8e26af2d997b66073e). For its own normalized face coordinates the Metal blit maps +Y to (u, 1, v), and −Y to (u, −1, −v); the fix applies to cube and cube-array blits. Do not globally flip v on all faces or silently import these signs into a renderer with a different face/image convention.

**Counterexample/control:** use labelled arrows in asymmetric corners on all six faces of two different cube-array elements. Compare the blit and a direct sample at matched coordinates; use off-center taps on both Y faces and confirm four side faces and array identity are unchanged. Solid colors or center taps alone cannot detect a sign reversal. No Apple GPU result is claimed here.
