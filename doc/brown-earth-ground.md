# Brown-earth ground: first quiet tile, then compatible variants

## Current checkpoint

PR #26 is merged. The user accepted crate runtime scale, collision and textures
(screenshot 165). Preserve those assets, the existing character and the accepted
sunny sky. The mirrored-looking sky report is noted, not part of this milestone.

The user supplied the darker `earth_base_v1.png` and explicitly chose it as v1,
scrapping the earlier lighter attempt. Keep the darker export as the canonical
v1; do not rename it v2 or recreate the discarded palette. The supplied PNG is
128x128 and opaque. The editable graph remains user-local and has not been
inspected. This selects the source version, not in-game ground acceptance.
The audit tool checks repeat/joins without generating or recoloring artwork.
No renderer, terrain, movement, palette or map-generation changes are needed.

## Next renderer step: less obvious repetition

**Update:** the user likes the rendered result at scale .75. The isolated client
preset now enables it at startup for exact earth/dirt material names. The new
`dirt_2.png` comparison preserves its native 64px size and leaves earth v1 intact;
see [dirt_2 import and startup](dirt-2-test.md).

The material-loading issue was corrected by reapplying the floor material in
TrenchBroom. The user confirms the texture is present but wants finer grain and
less uniform/cartoonish repetition; appearance is not accepted as final.
For the new default-off GLSL preview and a parallel own-photo workflow, see
[anti-repetition ground](ground-antitile.md). Keep the darker v1 as the source and
fallback. That preview does not require reauthoring or replacing this PNG.

## 1. Make just the base tile in Material Maker 1.8

Target: **128x128 opaque base color**, restrained warm brown, little directional
lighting, no black cracks, huge recognizable stones, grass or moss. Start with a
quiet dirt fill; pebble/root accents and worn earth come after this base reads
correctly. A single finite tile always repeats. The goal is less obvious repeat,
not a promise that a texture can be literally non-repeating.

Keep this work separate from the sky and crate projects:

```text
C:\game projects\heathen-art\textures\earth\earth_base_v1.ptex
C:\game projects\heathen-art\textures\earth\earth_base_v1.png
```

Create the `textures\earth` folders in File Explorer if absent. The `.ptex` is
your editable Material Maker graph; the PNG is an exported image. Neither belongs
inside a generated runtime directory.

### A. Darker v1 recipe (already authored; reference only)

Do not rebuild an existing good export just to follow these steps. This records
the instructed graph setup; the actual `.ptex` has not been inspected.

1. Use **File > Save as** to retain the darker graph as `earth_base_v1.ptex`
   beside `earth_base_v1.png`. If it is still named v2 from the earlier
   instructions, save the darker graph under the v1 name. The previous lighter
   attempt is discarded from the active material set. Do not touch the sky
   project. Material output/export resolution stays **128x128**.
2. The ordinary 2D **Noise / FBM** nodes use these settings. To add one, move
   over empty graph space, press **Space**, search FBM (not 3D/SDF), then click
   its title to preview the grayscale noise. Press Enter after numeric edits.

   | Parameter | Soil clumps | Fine grain |
   | --- | --- | --- |
   | Noise | Perlin | Perlin |
   | Scale X | 8 | 32 |
   | Scale Y | 8 | 32 |
   | Folds | 0 | 0 |
   | Iterations | 3 | 3 |
   | Persistence | 0.45 | 0.55 |

3. Add ordinary **Blend** from the Space menu. Use **Normal** mode and numeric
   amount/opacity **0.35**. Connect the fine-grain FBM output to **Source1 /
   Foreground**, and soil-clump FBM output to **Source2 / Background**. Leave
   the optional Opacity mask input disconnected.
4. The darker **Colorize** palette is:

   ```text
   #241A12 #382719 #503923 #654A2E
   ```

   To create it, copy only that line, click empty graph space, then **Ctrl+V**.
   Material Maker's paste-colors shortcut creates Colorize. These are colors,
   not terminal commands. Alternatively use Space > Colorize and its gradient
   editor. Connect **Blend output → Colorize input**. Click Colorize's title:
   the preview should show dark brown soil, not grayscale or yellow sand.
5. Add ordinary 2D **Quantize**, connect **Colorize output → Quantize input**,
   and set **Steps 64**. This is per-channel banding, not a guarantee of exactly
   64 image colors and not a change to pixel dimensions.
6. Connect **Quantize output → Material Albedo**. Do not connect Normal, Height,
   Roughness or Metallic. The game uses base color, not the PBR sphere's lighting.
   Select Quantize to judge the final flat image.
7. In the 2D preview use **Filter: None**. **Ctrl+S** saves the graph.
   Use **Edit > Undo** for mistakes; disconnect a wrong wire by dragging the
   connected input into empty space and releasing.

Expected graph:

```text
Fine FBM (32x32) ──→ Blend Source1 (foreground) ──┐
                                               ├→ Colorize → Quantize (64) → Albedo
Clump FBM (8x8) ──→ Blend Source2 (background) ───┘
                    Normal, amount 0.35
```

### B. Export and judge, before adding more nodes

8. Select Quantize's output so it is the image shown in the 2D preview.
   Right-click that preview and choose its still-image export action, not
   animation or the entire PBR export set. Export **PNG, 128x128**, opaque RGB
   or RGBA with fully opaque alpha, as `earth_base_v1.png` beside the graph.
9. In Explorer, right-click the PNG > **Properties > Details**. Verify width
    and height are both **128 pixels**. Preview zoom does not set export size.
10. Run the audit below and look for repeated lines, dark islands or unusually
    recognizable clumps. If the texture is cloud-like/blotchy, first narrow the
    gradient's dark/light range; don't immediately pile on more noise nodes.
    If tiny grain dominates, reduce Iterations to 2 and compare. Change one
    setting at a time, save and export a new version so rollback is easy.

This intentionally omits roots/pebbles until the base is visible in-game.
The darker source is selected as v1, but runtime color, scale, repeat visibility
and motion shimmer still need the small floor-patch test below.

## 2. Inspect the offline repeat report

Run in your normal Windows build Command Prompt, **not inside Material Maker**,
from the repository after this milestone is merged and pulled:

```bat
cd /d "C:\game projects\heathen"
python tools\audit_ground.py "C:\game projects\heathen-art\textures\earth\earth_base_v1.png" --output "C:\game projects\heathen-art\textures\earth\earth_base_v1_audit.html"
start "" "C:\game projects\heathen-art\textures\earth\earth_base_v1_audit.html"
```

The HTML opens in your browser and works offline. No install, internet requests,
image upload, source edits, automatic seam repair or game import. The report
contains the source-color image data, so treat/share it like the source PNG.
Existing output filenames are refused; use `earth_base_v2_audit.html` for the
next export, or intentionally remove only an obsolete report yourself.

- The 4x4 repeat field shows the tile at native pixel size. Set browser zoom to
  100% for inspection; screen scaling can still affect displayed pixels.
- Pair previews show A left of B and A above B, enlarged 2x, without gaps.
- RGB mean/max edge jumps are in 0..255 channel-value units. Compare with the
  interior mean neighbor jumps; an edge much stronger than normal interior
  changes is suspicious, not an automatic failure. Adjacent pixel samples do
  not need identical border colors for a continuous repeating signal.
- A constant image gets zero edge error but is not finished art. Numbers cannot
  detect a recognizable repeated stone, overall style or motion shimmer.
- Transparent/indexed/non-128-square exports are rejected before output creation.
  The source is never changed or resized by this audit.

### Supplied darker v1: audit result

The supplied `earth_base_v1.png` is opaque 128x128. SHA-256:

```text
427097b9fb770132bdbddd0f8bfe7a255619a5f1e8b96fb4da6b5276eec0163b
```

Mean absolute RGB differences (0..255 channel units):

| Measurement | Horizontal | Vertical |
| --- | ---: | ---: |
| Interior adjacent pixels | 4.96 | 4.96 |
| Wrap edge | 3.93 | 5.68 |

Maximum wrap-edge channel jump is 24 on both axes. Edge means are comparable
to the internal grain; there is no unusually large average edge discontinuity
in these diagnostics. This is not proof of invisible tiling or absence of
recognizable repeated patches. No pixel changes were applied. Use the supplied
darker source for the first in-game patch; discard the earlier lighter attempt.

## 3. Import only after the base looks useful

Use the existing importer; no new texture registry or palette is introduced:

```bat
python tools\import_texture.py "C:\game projects\heathen-art\textures\earth\earth_base_v1.png" --name earth_base_v1 --size 128 --source-note "Original user-authored brown earth; Material Maker 1.8; editable earth_base_v1.ptex retained locally"
```

The material name is **`imported/earth_base_v1`**. The importer writes the verified
WAL/TGA/receipt into `mygame\textures\imported`. The WAL is grayscale for the
existing shared palette/editor path; the same-name TGA preserves authored brown
in the runtime's existing true-color override path. Do not replace the palette.
If an import already exists, stop or use a new versioned name; do not casually
add `--replace`. Keep the graph and PNG outside generated game assets.

## 4. Small floor patch in the existing sandbox

1. Save a backup of your current TrenchBroom map before editing. Reload textures
   or restart TrenchBroom, keeping the existing `mygame` setup.
2. Select only a small exposed **top floor face**, not the walls or whole room.
   Apply `imported/earth_base_v1` with ordinary opaque surface flags.
3. Start with X/Y texture scale **1**, rotation **0**, offsets **0/0**. At 128px
   and scale 1 the repeat is 128 map units. Inspect that density against the
   existing 32-unit base crate. Don't change crate scale to fit the texture.
4. Save. Compile with the accepted daylight setup:

   ```bat
   python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
   ```

   Stop on failure. Only after **SUCCESS**, and with the game closed, update the
   existing runtime's BSP and the two texture files (not the entire runtime):

   ```bat
   if not exist "build-runtime-sky-fix-v2\mygame\textures\imported" mkdir "build-runtime-sky-fix-v2\mygame\textures\imported"
   copy /Y "mygame\textures\imported\earth_base_v1.wal" "build-runtime-sky-fix-v2\mygame\textures\imported\earth_base_v1.wal"
   copy /Y "mygame\textures\imported\earth_base_v1.tga" "build-runtime-sky-fix-v2\mygame\textures\imported\earth_base_v1.tga"
   copy /Y "build-maps\tpp_sandbox\tpp_sandbox.bsp" "build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
   start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
   ```

   These explicit updates leave the old runtime manifest stale; they are not
   fresh staging receipts. Future normal staging automatically validates/copies
   registered earth imports. No sky/config/character/model replacement here.
5. Look straight down, then across the patch at the normal shallow camera angle.
   Walk over it in daylight and shadow. Check repeat visibility, color, grain,
   scale and shimmer. Preserve existing mipmap settings; nearest magnification
   is not a reason to disable mipmaps. No need for another guest launch.

Rollback: restore the backup map or reapply the previous floor material and
recompile/copy only the successful BSP. Imported material files can remain unused.
Do not overwrite the working sky launcher, saves or runtime host config.

## 5. Only then add variants

Keep the same base palette, feature scale and boundary treatment. A different
random seed alone does **not** make two self-tiling images join correctly.
Start with restrained center-only pebble/root accents and a worn/compacted
center, fading back into the **same unchanged base** before the boundaries.
Leaving a broad unchanged border is a conservative starting point, not a full
art/composition guarantee. Don't introduce a visible empty frame around each tile.
Retain separate editable versions; don't overwrite the accepted base.

Audit up to three exports together. Every ordered A→B join is shown, including
self-joins; this catches joins that work in one direction but not the reverse:

```bat
python tools\audit_ground.py "C:\game projects\heathen-art\textures\earth\earth_base_v1.png" "C:\game projects\heathen-art\textures\earth\earth_pebble_v1.png" "C:\game projects\heathen-art\textures\earth\earth_worn_v1.png" --output "C:\game projects\heathen-art\textures\earth\earth_set_v1_audit.html"
```

The checker does not test rotations/flips or arbitrary texture offsets. Keep
variant faces aligned at the same scale/rotation/UV phase for these joins.
TrenchBroom does not randomly distribute the material set for you. Use deliberate
placement only after cross-joins look right. Do not promise seamless mixing
from similar colors or individual self-tiling alone.

## Verification boundaries

Automated tests cover source-preserving PNG preview round-trip, ordered edge
orientation and known numeric deltas, offline/HTML-escaped report content, all
nine ordered joins for three tiles, RGB/RGBA input, dimension/alpha/count rejection
and no-overwrite behavior. They do not evaluate Material Maker UI rendering,
final texture composition, in-game brown appearance or cross-variant art quality.
Those remain local art/Windows acceptance checkpoints. No final PNG is bundled
or generated and no authored user image was uploaded.

Material Maker 1.8 references used for the existing graph workflow and parameters:

- [2D FBM node](https://github.com/RodZill4/material-maker/blob/1.8/addons/material_maker/nodes/fbm.mmg)
- [Colorize and paste-colors shortcut](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/node_filter_colorize.rst)
- [First steps](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/user_interface_first_steps.rst)
