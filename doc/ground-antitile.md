# Opt-in anti-repetition ground preview

## Scope and current state

**Latest checkpoint:** the user reports the effect is working well and accepts
scale **0.75**. The isolated shared client config now loads this preset by
default for both `imported/earth_base_v1` and `imported/dirt_2`, using a list of
exact names. Generic engine defaults remain off. See [dirt_2 and startup](dirt-2-test.md)
for the new native-64px import, existing-runtime startup edit and comparison.
The original implementation/testing rationale follows, updated for that preset.

Before this prototype, the user confirmed earth was present after correcting
its TrenchBroom assignment, but rejected its uniform/cartoonish repetition. The darker
`earth_base_v1` remains the selected source and rollback material. The screenshot
at that checkpoint shows the indoor room, not a clear earth-floor close-up; do
not infer motion/performance acceptance from those earlier screenshots.

This milestone adds a **GLSL-only, default-off ground sampling preview**. No
source image edits, palette changes, material registry migrations, BSP format or
collision/gameplay changes. It does not change the accepted character, crate
art, sky or cloud sampling. Rotated prop collision remains a separate future
milestone; it is not fixed by this renderer work.

## Approach

A single small tile repeats, and shrinking it makes repeats more frequent. The
prototype instead uses the authored image as the color source at three scales:

1. **Fine world scale:** a 128-unit reference tile multiplied by a configurable
   scale (accepted 0.75, hence 96 units). This makes the existing soil features
   smaller. It does not invent additional image detail or increase resolution.
2. **Blended stochastic sampling:** four samples from the same texture, each
   with a stable random offset and 0/90/180/270-degree rotation. Samples are
   associated with shared world-space lattice vertices and smoothly blended
   across cells. No reflections, mirrored repetition, time animation or camera-
   anchored randomization. Four samples cost more than the old one-sample path.
3. **Broad variation:** smooth world-space value variation over a 768-unit
   lattice, default +/-12%. It modulates the sampled soil color *before* the
   existing lightmap/vertex-light, intensity and fog operations. It is not a new
   light, fullbright correction or fake detail/shadow texture.

Mip gradients are calculated before randomization and rotated with each sample,
then passed through `textureGrad`. This avoids treating a hash/offset boundary
as a huge UV derivative, which could select incorrect mip levels. Existing
texture filtering/mipmaps remain enabled and unchanged. Gradients do not remove
all blend blur or motion shimmer; those still require a gameplay-angle check.

This is an original simple lattice-blend prototype, not an implementation of a
third-party stochastic-texturing library or a claim of histogram-preserving
synthesis. It can soften local contrast where several samples overlap. It
substantially disrupts exact tile copies but cannot guarantee invisible repetition
for every source, hide a giant unique stone, or repair baked photo lighting.
Source images should still be self-tileable: texture wrapping inside each
individual sample can expose a hard seam from an untreated photograph.

## Selection: nothing changes until explicitly enabled

The draw-time gate requires all of the following:

- The GLSL backend is actually active; fixed-function rendering uses the old path.
- `gl_heathen_ground` is nonzero and `gl_heathen_groundtexture` is a nonempty,
  whitespace-separated list of exact BSP material names (not wildcards or file paths).
- A static **world** surface, facing upward with normal Z at least 0.7. Walls,
  ceilings, moving brush models and all mesh props are excluded.
- No animated texture chain, glowmap, alpha/blend, scroll, warp or sky state.
- Not the lightmap-only debug view.

The feature uses **world XY projection**, not per-face UVs. On eligible faces,
editor texture scale/offset/rotation are ignored while enabled. Thus adjacent
coplanar brushes share the same pattern without UV-phase seams. Slopes use the
same top-down projection (not triplanar mapping); steep slopes are excluded and
use the original material. Switching the feature off restores the authored UVs.
Transitions to excluded walls/slopes or other material names are not automatically
blended. This prototype is not a general terrain-material blend system.

| Cvar | Default | Meaning |
| --- | --- | --- |
| `gl_heathen_ground` | `0` | 0 original, nonzero preview |
| `gl_heathen_groundtexture` | empty | Space-separated exact material names |
| `gl_heathen_groundscale` | `0.75` | World feature scale, clamped 0.25..4; smaller = finer |
| `gl_heathen_groundmacro` | `0.12` | Broad value amplitude, clamped 0..0.25 |

Nonfinite numeric scale/macro values use their defaults. Changes apply on the
next frame, without reloading the map. These cvars are not archived. The isolated
shared client config now executes the accepted preset at startup; generic engine launches still leave it off.
Existing runtime copies need the one-line startup edit in the dirt_2 guide.

## Windows: update only the executable and preview config

After this PR is approved/merged, fully close the game. In your usual **x64
Native Tools Command Prompt**:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop on any failure. Only after a successful build:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "mygame\heathen-ground-preview.cfg" "build-runtime-sky-fix-v2\mygame\heathen-ground-preview.cfg"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Stop if either copy fails. No DLL, BSP, sky config, host config, model or texture
replacement is needed **if the current ground already renders correctly**.
Leave the working `g_protocol_extensions 1` host setting intact. These explicit
updates leave the runtime manifest stale; they are not a fresh staging receipt.
The existing daylight compile/copy workflow still applies if you change the map.

In-game, go to the earth test area and open the console with the same key you
used earlier. Enter:

```text
exec heathen-ground-preview.cfg
```

This selects both `imported/earth_base_v1` and `imported/dirt_2` by exact name.
It does not change the sky, launch a
map or require cheats. The GLSL renderer is normally enabled by default through
`gl_shaders 1`. This effect is unavailable on the fixed-function fallback.

### Compare in this order

1. **Off:** `gl_heathen_ground 0`. Observe the original source at its editor UVs.
2. **On:** `gl_heathen_ground 1`. Observe blended sampling and finer world scale.
3. For a fair same-density comparison, if the editor face uses scale 1, run
   `gl_heathen_groundscale 1` while on, then toggle off/on again. The preview is
   world-projected, so the phase may differ; compare repetition, not alignment.
4. Restore the accepted `gl_heathen_groundscale 0.75` after the comparison.
   Try 0.5 only if you want a finer experiment. Do not disable mipmaps to force more detail.
5. If the ground looks blotchy, try `gl_heathen_groundmacro 0` to isolate sampling
   from broad variation, then 0.08 for a subtler value treatment.
6. Walk across joins between coplanar floor brushes; the pattern should stay
   anchored rather than slide with the camera. Look across the floor at the
   normal gameplay angle, in sunlight and shadow, not just straight down.
7. Verify nearby brick, wood, crates and sky remain unchanged. Compare performance
   in the same view; the ground now needs four diffuse reads rather than one.

Success means a useful reduction in obvious repeats without unacceptable blur,
shimmer, broad blobs, seams or frame-rate loss. This remains a local visual/GPU
acceptance checkpoint. A screenshot does not verify motion or frame pacing.

**Immediate rollback:**

```text
gl_heathen_ground 0
```

No recompile or map reimport. For a persistent opt-out, comment/remove the ground exec in the runtime shared
client config. Leave the sky/host launchers unchanged. Original images and UV
mapping remain usable.

## Ground photos: a useful parallel art experiment

Your own photos can supply less synthetic clumps and grain. Keep the original
camera files, and work on copies in your existing image editor:

1. Photograph straight down, with the camera approximately parallel to a flat
   ground patch. Use bright overcast or even open shade, not direct sun with
   hard shadows. Avoid shiny wet spots, motion blur and shallow-focus blur.
2. Capture several areas and distances. Prefer ordinary soil without one unique
   bright pebble, footprint, leaf or root dominating the crop. Those features
   become visible repeats even with stochastic sampling.
3. Crop a square, correct perspective if needed, and reduce uneven illumination.
   Do not paint artificial directional highlights into the base color.
4. Offset the image half its width/height in the editor and heal the exposed
   center joins, preserving edge continuity. Test repetition. The runtime
   blending is **not** a replacement for making a photographic source tileable.
5. Downsample a copy with **area/box averaging**, not nearest-neighbor shrinking.
   Export an **opaque 8-bit RGB/RGBA 128x128 PNG** for a same-resolution comparison
   with the procedural source. Native image dimensions and preview zoom are
   different things. Keep the high-resolution original untouched.
6. Resist heavy sharpening, black crushed shadows, orange saturation or dense
   dithering. Judge the actual 128px image repeated and at a shallow camera angle.
   Quantization is optional here, not an instruction to force the photograph
   through the procedural graph's Quantize node.
7. Keep the photo source separate, for example:

   ```text
   C:\game projects\heathen-art\textures\earth\earth_photo_v1.png
   ```

   Run `audit_ground.py` on the exported 128px file using a new output HTML name.
   The report contains source image data and should be shared like the PNG itself.
8. Import as a **new name**, leaving the darker procedural v1 intact:

   ```bat
   python tools\import_texture.py "C:\game projects\heathen-art\textures\earth\earth_photo_v1.png" --name earth_photo_v1 --size 128 --source-note "Original user ground photograph; edited tileable base color; original photo retained locally"
   ```

   Only use that note for your own photograph. No stock-image watermark removal
   or third-party license assumption. No photo upload or new tool installation
   is necessary for this workflow.
9. Apply `imported/earth_photo_v1` to a separate test face, save/compile daylight
   and copy the successful BSP plus that import's WAL/TGA using the existing
   ground guide. Then select it for the effect with:

   ```text
   gl_heathen_groundtexture "imported/earth_photo_v1"
   gl_heathen_ground 1
   ```

   That command selects only the photo; other faces keep the ordinary path.
   To include it alongside the accepted materials, put all intended exact names
   in one quoted, space-separated value. No wildcard matching is supported.

Do not overwrite `earth_base_v1` or the accepted ground direction while comparing
photos. No authored photo is bundled in this milestone.

## Verification and remaining limits

Tests execute the production C selection gate across world/model/backend,
normal orientation, material name, lightmap-debug and excluded surface states.
They generate bounded actual shaders for desktop GLSL 130/140 and ES 300,
including ground with lightmaps, global/height fog and bloom, and optionally
compile/link the 140/ES profiles with `GLSLANG_VALIDATOR`. The 130 + ARB UBO
profile is generated but not externally compiled because glslang lacks that
extension syntax. Existing sky/mesh shaders are generated as controls.

Numerical reference tests are tied to the GLSL source equations and check
shared-cell continuity at positive/negative boundaries, bounded normalized
weights, disrupted unit-tile repetition, orientation-preserving quarter turns,
gradient lengths and macro bounds. They are not GPU image-quality tests.
The user subsequently reported the base ground effect working well at .75.
The user subsequently also accepted dirt_2 with the effect on (screenshots
180–181). Motion/performance and photo quality still require their own checks; do not infer those results solely from static screenshots. No whole map, movement prediction or collision changes.

Verification executed for this milestone: standard SDL/TGA engine + game build
passed; **281 tests run, 280 passed, one optional Blender skip**. The full suite
ran with `HEATHEN_SANITIZE=1` and glslang 15.1.0 available; the dedicated ground
shader harness and existing sky harness compile/link the supported profiles.
GLSL 130 + ARB UBO is generated/bounded only. Optional zlib/PNG/JPEG/curl/AV/OpenAL
libraries are disabled in this sandbox build; no dependency settings or package
requirements were changed in the project. Source-photo conversion remains the
existing local PNG-to-WAL/TGA workflow.


The accepted-.75/default-startup/dirt_2 follow-up passed the engine build and
**282 tests: 281 passed, one optional Blender skip**, again with sanitizer mode
and glslang available. Native 64px dirt_2 receipt/WAL/TGA validation passed and
its TGA RGB pixels equal the supplied PNG exactly. These files are regenerable,
ignored local outputs, not committed art or a Windows acceptance claim.


Latest visual checkpoint: the user likes `dirt_2` with this effect enabled,
at the previously accepted .75 scale. Keep that look/settings rather than
continuing speculative source or shader tuning. See [dirt_2 acceptance](dirt-2-test.md#windows-visual-acceptance).
