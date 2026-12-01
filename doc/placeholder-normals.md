# Hard-edged normals for original placeholder models

## Evidence received on Windows

The user ran `gl_playerlightdebug 1` in light, then shadow, and reports another
capture after returning to light. The supplied console screenshot shows two
complete reports, in this order (no third numerical report is inferred):

| Field | Bright | Shadow |
| --- | --- | --- |
| Render origin | 0.0 -160.0 24.1 | 34.9 655.9 24.1 |
| Yaw | 90.0 | 86.9 |
| Flags | 0x0 | 0x0 |
| Sample RGB | .859 .859 .851 | .082 .082 .082 |
| Base RGB | .859 .859 .851 | .082 .082 .082 |
| Alpha / dotshading | 1 / 1 | 1 / 1 |
| Skin source / upload | players/male/grunt.pcx 64x64 / 64x64 | same |
| Fullbright / modulation / entity modulation | 0 / 1 / 1 | same |
| Doublelight / intensity / gamma | 1 / 2 / 1 | same |
| Shaders / GPU interpolation | 1 / 1 | same |

The player visibly responds to world light. Neither reported base sample reaches
1, so mesh base-color clipping does not account for the difference in these two
captures. Doublelight is reported state, not proof that a particular dynamic
light contributed. The bright appearance is downstream of the recorded base.

The source identifies a concrete asset defect: every vertex had normal index 5,
which the bundled engine's `bytedirs` defines as straight up. All six sides of
every box therefore had identical directional shading. With the shader path's
intensity multiplier and upward normal, an approximate bright-channel product is:

```text
(144 / 255) * 2 * 0.859 * (1 + sqrt(0.5)) = about 1.66
```

The same approximate shadow product is 0.158. This explains how an ordinary
lit model can become white in bright light without fullbright or base clamping.
It is an analytical source-based explanation, not a GPU readback: normal encoding,
fog/blend/display processing and other state can affect actual pixels.

## Minimal correction

`tools/generate_runtime.py:block_model` now splits each box's eight corner
positions into 24 face-owned vertices (four per face), with the correct one of
six axis-normal indices. These indices are checked against the actual bundled
engine table. Hard edges require distinct MD2 vertices because the format stores
one normal per vertex. Sharing a corner across all three faces would smooth the
edge or incorrectly reuse one face's normal.

- Position sets, silhouette, pose bounds, feet placement and motion unchanged.
- Same clockwise triangles, UV mapping, skin names, frame count and compatibility
  GL command geometry, with references adjusted for the new vertex layout.
- Player: 144 vertices instead of 48. Linked box placeholder: 24 instead of 8.
- Six axis directions stay valid across current box translations/crouch scaling.
  Future rotated/deformed geometry needs recomputed normals; these are not a
  general mesh normal generator.
- Skin index 144, opaque black flood-fill guard, palette, map lights, intensity,
  gamma and engine/rendering defaults are unchanged.
- No C, entity, FGD, protocol, server authority, movement/prediction or camera
  change. Staging regenerates the corrected original placeholder assets.

This corrects flat face orientation; it does **not** guarantee every face will
stop clipping under strong lights. Upward/light-facing faces may remain white.
Don't lower global light settings to conceal asset issues during this comparison.
Final skin albedo/art tuning, if still needed, is a separate testable decision.

## Windows visual test (face shading accepted)

Close old games. Update in the checkout:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
```

No engine rebuild or Meson reconfiguration is needed for this generator-only
correction if you already built the lighting report. No map edits required.
Stage with a fresh name:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-normals-host
```

Stop on error. If it reports map/BSP differs from receipt, recompile the saved
map first and retry staging only after SUCCESS. Use a new suffix if that runtime
name exists. Do not overwrite previous runtime snapshots.

Only after successful staging:

```bat
start "" "C:\game projects\heathen\build-runtime-normals-host\launch-test.cmd"
```

Use a solo host. Set `cl_bodyturnpreview 0` to simplify comparison. Keep the
existing light/renderer settings. Stand at the previous bright location, then in
shadow, and slowly turn. Expect the front, sides and top to have different shade
levels instead of a single uniform silhouette. Inspect standing, crouching and
walking for unchanged geometry/foot contact; ensure there are no holes/inverted
faces. Some bright faces can still saturate. Send one bright and one shadow image.
The old runtime provides the untouched comparison without rebuilding anything.

The one-shot report can still be used; because this correction changes normals
rather than sampled light, its base RGB need not become smaller. Do not interpret
unchanged base RGB as evidence the corrected normals were not loaded.

## Verification

89 automated tests pass. New decoded-MD2 tests verify outward face directions
against actual engine `bytedirs`, coplanarity, clockwise winding, 24 stored but
8 unique positions per box, pose/scaling preservation and GL-command references.
Existing all-frame tests continue to verify model bounds, crouch/locomotion and
linked-model containment using the split vertex layout. Analytical regression
reproduces old upward-normal saturation and confirms varied face factors, while
explicitly retaining the possibility of saturated faces.

The user subsequently supplied two bright-room images and one shadow-room image
and confirmed "it is shading correctly". The shadow image visibly differentiates
top and vertical faces. This accepts the local face-normal/shading correction on
Windows. The bright images still show a near-white figure, so complete removal of
bright-light saturation is not accepted or claimed. Remote shading, all animated
poses and final character art remain separate checks; still screenshots do not
establish those results. No renderer/skin/light adjustment accompanies this
acceptance record.
