# Seamless sky foundation and animated parallax preview

> Current dome-preview issues and explicit animation instructions are tracked in
> [sky-preview corrections](sky-preview-corrections.md). No-seam observations do
> not imply final art/motion acceptance.

> **Current user exports are square cloud artwork, not panoramas.** Use
> [sunny/stormy cloud-dome integration](sunny-stormy-sky.md) for those two files.
> The strict panorama route below remains for genuine 2:1 spherical artwork.

This replaces the limitations of the repeated-square study, not your sky artwork.
The [Material Maker 1.8 art walkthrough](sky-art.md) remains the starting point.
No sky image, palette or map is silently replaced by this development slice.

## What is now implemented

1. A standard-library-only **2:1 panorama → six-face Quake II skybox** converter.
   Face directions match the engine, including the top and bottom. Cube edges
   and corners share the same sampled directions/colors, rather than repeating
   the same square six times. Nearest sampling preserves the source color set.
2. Provenance/hash receipts and isolated runtime staging for registered skies.
   Source images remain untouched; overwriting previous exports is refused.
3. An **opt-in shader cloud preview** over the environment: two separately seeded
   cloud fields at different heights, with different wind speeds and quantized
   tonal bands. Their finite world-space placement produces camera-translation
   parallax; the distant skybox stays at infinity. This is not whole-sky rotation.

The cloud shapes are currently a procedural preview, **not your final authored
cloud texture**. Appearance, color treatment, speed and GPU performance still need
visual evaluation. This is not volumetric weather, animated cubemap frame loading,
cloud shadows, a day/night cycle or a promise of a particular Material Maker node.
Legacy six-face rendering/classic skies remain supported without this overlay.

## A. Prepare the background artwork

Keep an editable copy of the Material Maker graph outside runtime/build folders.
Use your existing restrained cloud-study colors as the starting point, rather
than changing the entire game's palette. First decide whether the distant layer
should contain mostly open sky/haze, distant cloud masses or alien silhouettes.
The moving near layers should not duplicate exactly the same painted clouds.

A panorama is a full **360° horizontal / 180° vertical view**, not a wide screenshot.
Its middle row is the horizon; the top/bottom are the poles.

1. Continue the cloud-group/color/Quantize lesson in [sky-art.md](sky-art.md).
   Save a separate `.ptex` master. Keep big readable groups and quiet open areas;
   avoid uniform high-contrast noise over every pixel.
2. If your Material Maker output supports separate width/height, export one
   **256×128**, **512×256**, **1024×512** or **2048×1024** opaque RGB/RGBA PNG.
   For a deliberately chunky first panorama, 256×128 is sufficient. Confirm the
   actual image dimensions in Windows Properties → Details.
3. The first and last pixel columns must be identical, row for row. Make the
   horizontal wrap continuous in shape/color, not merely equal at one point.
   A tiled-preview/offset check is useful. A noise node alone does not prove
   that warping and colorization kept the wrap.
4. Make the very top row one uniform color, and the very bottom row one uniform
   color (the two colors may differ). Fade detail toward these poles to avoid
   a pinched star-shaped pattern when looking straight up/down. Do not add a
   border around the entire image.
5. If the installed Material Maker output exposes only square dimensions,
   **do not stretch the square** and call it a panorama. Keep that file as a
   cloud-shape ingredient and send a screenshot of the output/export inspector.
   We can choose the next assembly/export step from the actual controls.
6. Save the exported source outside generated runtime folders, for example:

   ```text
   C:\game projects\heathen-art\skies\sky_panorama.png
   ```

The converter rejects mismatched wrap columns/nonuniform pole rows. It cannot
repair a poorly authored horizon or make unrelated left/right shapes continuous.
No source panorama has been supplied/visually accepted for this new path yet.

## B. Register it after the next approved code merge

In your usual Windows build prompt, from the code repository:

```bat
cd /d "C:\game projects\heathen"
python tools\import_sky_panorama.py "C:\game projects\heathen-art\skies\sky_panorama.png" --name heathen_sky_v1 --size 128 --source-note "Own Material Maker panorama"
```

Use `--size 256` if you deliberately want 256×256 cube faces. This projects the
panorama; it does not add missing detail. Never point the importer at a source
whose license/author you cannot identify. Supply its real provenance in that case.

Expected: `PANORAMA SKY REGISTERED: heathen_sky_v1`, six **different projected**
`mygame/env/heathen_sky_v1{rt,lf,bk,ft,up,dn}.tga` files and a `.sky-panorama.json`
receipt. No map, source image or engine palette is edited. Choose a new basename
for each intentional revision; do not delete/overwrite working art to retry.
These generated files stay ignored by Git. Preserve the source PNG/master/backups.

## C. Preview without rebuilding an already sky-enabled map

If your map already has sky-marked ceiling faces from the old study, use those.
Do not reopen the sealed roof or rebuild geometry merely to compare artwork.
If it does not yet have any visible sky, follow the sky-face and sealed-brush
steps in [sky-study-test.md](sky-study-test.md) once; that map edit requires the
normal save/compile workflow. No new FGD entity or cloud-volume brush is needed.

Build and stage a **fresh main-window runtime** using the normal commands:

```bat
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sky-v1
```

Only registered/validated sky files are staged. Launch that runtime's
`launch-test.cmd`, then open the console and enter:

```text
sky heathen_sky_v1 0
exec heathen-sky-preview.cfg
vid_restart
```

The engine may restore the map's worldspawn sky after the renderer restarts.
If so, enter `sky heathen_sky_v1 0` again. This console change is temporary; when
you choose a final environment, set the map's worldspawn `sky` basename normally.
A zero rotation rate makes it clear that motion comes from layers, not skybox spin.

### Controls and what to look for

| Command | Purpose |
| --- | --- |
| `gl_heathen_clouds 0` | Disable overlay; compare the untouched background. |
| `gl_heathen_clouds 0.6` | Initial optional cloud opacity (clamped 0–1). |
| `gl_heathen_cloudspeed 0` | Freeze wind while walking to inspect parallax. |
| `gl_heathen_cloudspeed 1` | Initial wind speed (clamped 0–4). |
| `gl_heathen_cloudheight 2048` | Near layer's **world Z**, far layer twice that (clamped 256–16384). |

The preview requires shaders and `gl_cubemaps 1`; the config sets those renderer
options. `vid_restart` applies that path once. It is not enabled by normal host
or join defaults. You can return to the legacy path with `gl_cubemaps 0` and
`vid_restart`; this is a deliberate setting change, not an automatic restoration
of whatever renderer options you previously used.

- Look across cube joins and straight up: no six copies of the same pattern.
- Stand still: near/far fields drift at different rates.
- Freeze wind and strafe: the finite cloud layers shift relative to the infinite
  background. Movement must remain the accepted predicted movement.
- Clouds fade toward the horizon and are absent below it. If the map/camera is
  above a layer's configured world height, that layer is absent; raise the height
  deliberately for high-altitude terrain. This is a bounded planar preview, not
  entering a physical cloud volume.
- If motion causes shimmer or is too busy, stop wind/reduce opacity and report
  it. The final art/timing should be chosen visually, not declared successful
  from compiler output. Turn it off if GPU cost is unacceptable.

## Verification boundaries

Tests cover source-wrap/pole rejection, shared cube-edge/corner samples, retained
source colors, no overwrite, symlink safety, receipts/staging hashes, renderer
opt-in defaults, actual shader generation and bounded buffers. The shader test
can optionally use `GLSLANG_VALIDATOR` for native GLSL 140 and ES 300/310 sky/fog/
mesh pairs. GLSL 130 + the engine's ARB UBO extension path is generated/bounded,
not claimed compiled by glslang (which does not parse that extension syntax).
This does not replace a live Windows/GPU appearance/performance check. No final
sky texture, authored animation frames or character mesh has been fabricated as
if supplied by the user.


### Current automated result

222 tests run: **221 pass, one optional Blender integration skip**. Standard and
UI-disabled/variable-FPS/new-game-API builds pass. The actual shader generator
passes ASan/UBSan while generating 21 vertex/fragment pairs across three profiles;
14 native GLSL 140 / ES 300–310 pairs compile and link with glslang. Blender-report
tests use mocked scene data, not the user's real scene. No GPU/frame-rate or
finished-art acceptance is inferred from these results.
