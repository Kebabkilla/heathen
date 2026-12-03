# Finish the authored sunny/stormy sky, then brown-earth ground

> **Not yet accepted:** the user found excessive pixelation, horizon dots,
> stationary clouds and non-working sunny/stormy switching. Use the
> [sky-preview correction](sky-preview-corrections.md) rather than repeating v1
> imports. The notes below preserve the original projection/registration contract.

## Current art and priority

The user exported two original Material Maker 1.8 cloud images: a dark stormy
variant and a brighter blue/day variant. Both received PNGs are opaque RGB,
256x256, and contain five colors. They are **square cloud paintings**, not
2:1 panoramas. Both differ across the left/right edge on three rows; this is
not an artist error and does not require repainting for the dome route below.

The user wants **sunny in the current level**, stormy retained as an alternative,
then a less repetitive brown-earth ground set and exterior maps. Do not restart
the cloud graph lesson or expand temporary character work. The local rig clip
export and in-game animation/control test were accepted (“everything is absolutely
fine”); leave the model/chest/weights unchanged. Final models/textures/sounds must
be made by the user. These skies are the user's artwork, not generated images.

Received source fingerprints (for comparison, not a new required filename):

| Variant | SHA256 |
| --- | --- |
| Stormy | f6e2f6e869ac5180689e509641b1bee1af16cd074b9614dedb6201cc08ef6c16 |
| Sunny | 7bc9cee36c638982c7a6bd8db1ca4382801435d70848c963111e29d77cb4afb5 |

## Projection choice: a cloud dome, not a stretched panorama

`tools/import_sky_dome.py` projects the upper hemisphere into one circular disk
within the square source using a stereographic cap. The source center is overhead;
the disk edge approaches the horizon. The corners outside the disk are not used.
Every cube face samples the same world-direction function, including all shared
edges/corners. There is no longitude seam or six-square repetition, and the
source does not need to be made artificially left/right periodic.

Near the horizon, ordered pixel selection fades cloud detail into the **darkest
color already in that source**, which is its open-sky/shadow blue in the supplied
sunny gradient. The lower hemisphere uses that same quiet color. No extra colors,
resampling blur, AI repaint or palette change is introduced. This is a deliberate
stylized overhead cloud canopy, not a full painted 360-degree landscape, realistic
atmosphere or sun disc. Opposite compass directions sample different disk regions;
the exact composition/distortion still needs the user's visual judgement.

The dome has no finite geometry in the level: the resulting six TGA faces use the
existing infinite-distance skybox. **This background is static by itself.** The
already implemented optional procedural near/far cloud overlay supplies wind and
camera-translation parallax separately. That overlay is not an animation of the
user's painted cloud features and may add colors. It must be compared/tuned, not
silently claimed to preserve the authored palette or already be final weather.

The strict panorama importer remains available for a future genuine spherical
panorama. Do not stretch these sources, force them through that importer, or use
the old repeated-six-face sky-study importer for this finished-art audition.

## 1. Keep your source projects and PNG exports

Keep the two editable `.ptex` projects and source PNGs externally. Use these
filenames/locations from the previous export instructions:

```text
C:\game projects\heathen-art\skies\sky_stormy_clouds_v1.png
C:\game projects\heathen-art\skies\sky_sunny_clouds_v1.png
```

If your exports were saved elsewhere, copy them here using File Explorer. Do not
resize/repaint either source or overwrite your only copy of a graph. No more
Material Maker export work is required before the in-game audition.

## 2. Update after the next approved merge

The dome importer/staging/configs are a **new PR after #14**. Do not run these
steps against the older main checkout or switch Git branches to follow them.
After explicit approval and merge, close the game and use the normal Windows
build Command Prompt (not Blender's Python Console):

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

The engine cloud overlay already exists; this milestone adds deterministic Python
projection, staging and opt-in configs, not new game authority or shaders.

## 3. Register both domes once

Paste each command as one line. Stop at the first error and send the text.

```bat
python tools\import_sky_dome.py "C:\game projects\heathen-art\skies\sky_stormy_clouds_v1.png" --name heathen_stormy_v1 --size 256 --source-note "Own Material Maker 1.8 stormy cloud artwork"
python tools\import_sky_dome.py "C:\game projects\heathen-art\skies\sky_sunny_clouds_v1.png" --name heathen_sunny_v1 --size 256 --source-note "Own Material Maker 1.8 sunny cloud artwork"
```

Expected: **CLOUD DOME REGISTERED** for each basename. Each creates six correctly
oriented TGA faces, a `.sky-dome.json` receipt and a retained `.sky-source.png`
copy under local `mygame/env`. The retained copy enables exact source regeneration
when staging. Generated files stay ignored by Git; original PNG/.ptex stay external.
No wall textures, source image, map or global launch default is changed.

The importer refuses overwrite/collisions, symlink exports, invalid input dimensions
and missing provenance. If already registered successfully, do not run it twice.
Revisions need a new basename/config selection rather than deleting accepted art.

## 4. Stage the current level and select sunny

Reuse the existing successfully compiled sandbox; do not rebuild geometry for
this first comparison. The user's edited `tpp_sandbox.map` is local to Windows,
not available in the coding workspace, and has not been overwritten here.

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sky-domes-v1
start "" "C:\game projects\heathen\build-runtime-sky-domes-v1\launch-test.cmd"
```

Expected: staging prints **Registered cloud domes: 2**. Only registered and
regenerated face/receipt files are staged, not the retained PNG or arbitrary env
files. Existing runtime snapshots stay untouched. No character preview bundle
is required or included by default. No guest is needed.

Open the in-game console:

```text
exec heathen-sky-sunny.cfg
```

This selects `heathen_sunny_v1` with rotation zero and disables the optional cloud
overlay for a clean background comparison. No new renderer path is needed to
view the authored sky: legacy six-face and shader cubemap paths can both use it.
Your map already has sky-visible faces from the study, so leave the roof/geometry
alone. The commands are temporary art selections; no normal launcher silently
changes every map's sky.

To compare stormy, then return to sunny:

```text
exec heathen-sky-stormy.cfg
exec heathen-sky-sunny.cfg
```

Check overhead, around compass directions and near the horizon. Look for cube
joins, sideways-looking clouds, pinching, too much stretching or a distracting
horizon fade. A uniformly colored lower hemisphere is intentional, not a missing
face. Normal image filtering may interpolate displayed colors even though the
exported pixels retain the source color set. Do not claim a final art result from
hash/continuity tests alone. A sunny image does not automatically light terrain.

## 5. Evaluate animation/parallax separately

After the authored background looks right, use the existing explicit preview:

```text
exec heathen-sky-preview.cfg
vid_restart
exec heathen-sky-sunny.cfg
gl_heathen_clouds 0.25
gl_heathen_cloudspeed 0.5
```

The renderer restart applies shader/cubemap settings; reselecting sunny restores
the temporary environment after map reload. The last two commands re-enable a
subtle overlay after the sunny config disabled it. None of this is run by normal
launchers. The layers require shaders + `gl_cubemaps 1`; legacy/classic fallback
is static. `gl_heathen_cloudheight` defaults to world Z 2048 with a second layer at
twice that, so high-altitude exterior maps may need a deliberate height adjustment.

Stand still to judge wind. Then freeze wind with:

```text
gl_heathen_cloudspeed 0
```

Strafe to inspect camera-translation parallax of the finite overlay against the
static distant sky. Restore speed 0.5 if desired. `gl_heathen_clouds 0` removes
the overlay. Report if it obscures the authored shapes, shimmers or costs too much
GPU time. Final overlay settings/art integration remain a visual decision, not a
promise of final weather. Do not substitute rotating the whole sky for parallax.

## 6. Keep sunny as this map's environment after acceptance

Only after choosing the look, open the local map in TrenchBroom:

1. Back up the map. Select a world brush and inspect **worldspawn** properties;
   do not create a second worldspawn entity.
2. Set `sky` to **`heathen_sunny_v1`**, `skyrotate` to **`0`**, and `skyaxis` to
   **`0 0 1`**. Use no path, extension or face suffix.
3. Keep the solid sealed sky-brush shell and existing sky surface flags intact.
   Do not remove the ceiling to expose the void.
4. Save with **Ctrl+S** and compile normally, because a worldspawn change is a map
   source change. Wait for success before staging; the source hash must match.

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sunny-map-v1
```

Launch that new runtime normally. The worldspawn should now select sunny without
an extra console sky command. This persists the **background**, not the procedural
overlay preview settings. We will not archive new cloud defaults without visual
acceptance. Keep current map lighting initially; later exterior sun/ambient light
is a separate authored-lighting task, not a fullbright or always-white fix.

## 7. Next: the brown-earth ground set

The crate milestone is now accepted. Continue with the
[brown-earth authoring and tile-audit guide](brown-earth-ground.md): native
128x128 Material Maker base first, then verified cross-compatible variants.

Once the sunny sky appearance is accepted, proceed to the user's next priority:

- Original **128x128 base-color-only** brown earth, authored in Material Maker 1.8.
- A quiet base tile without a large recognizable stone/stain every tile; broad
  low-contrast soil color with restrained fine grain rather than wall-like noise.
- Related variants: pebble/root accents and worn/compacted earth, sharing color,
  feature scale and compatible boundaries. Random seeds alone do not guarantee
  that different variants join seamlessly.
- Test a tiled preview and ground viewed at a shallow gameplay angle, not merely
  a material sphere. Preserve editable graphs and source exports.
- TrenchBroom does not evaluate the procedural graph or automatically randomize
  those materials. Use deliberate variant placement, sensible texture scale and
  offsets/rotations where their joins permit; no unplanned PBR/decal engine work.
- Then start a **small exterior blockout** using the earth set and accepted sky:
  a courtyard/path with a few terrain height changes, not a giant open world.
  Keep solid sealed world bounds/sky faces; use ericw `-q2bsp` and check compile
  leaks/visibility. No need to change accepted movement/collision to author terrain.

Do not start another full character milestone or ask for a guest test first.

## Verification and limits

245 tests run: **244 pass, one optional Blender API skip**. Standard SDL build
and alternate UI-disabled / variable-FPS / new-game-API build pass. This fresh
sandbox has optional zlib/PNG/JPEG/curl/AV/OpenAL disabled in its local build;
TGA, MD3/MD5, UI and the renderer still compile. No project dependency changes.
Existing compiled sanitizer harnesses also run with `HEATHEN_SANITIZE=1`.
External glslang is not installed in this fresh sandbox; prior shader compiler
verification is not represented as rerun here. No renderer/shader C changed.

New tests cover 12 shared cube edges/8 corners, source-only exported colors,
non-repeated directional faces, quiet lower hemisphere/horizon, invalid inputs,
source regeneration despite edited receipt hashes, overwrite/symlink/collision
rejection, partial-publication cleanup, staging of only verified assets and opt-in
sunny/stormy configs. The two real supplied PNGs were also converted successfully;
no in-game/GPU visual acceptance of these new domes is claimed yet.
