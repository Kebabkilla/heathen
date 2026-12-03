# Brown-earth ground: first quiet tile, then compatible variants

## Current checkpoint

PR #26 is merged. The user accepted crate runtime scale, collision and textures
(screenshot 165). Preserve those assets, the existing character and the accepted
sunny sky. The mirrored-looking sky report is noted, not part of this milestone.

This is the next ground-authoring workflow, not a claim that final earth art has
been created or approved. There is no user-authored earth PNG/graph in this
checkout. The new audit tool prepares repeat/join inspection without generating,
recoloring or uploading artwork. No renderer, terrain, movement, palette or
map-generation changes are needed.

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

### A. Create and connect three nodes

1. Open Material Maker 1.8. Choose **File > New material**, then **File > Save as**
   and save `earth_base_v1.ptex` at the path above. Do not open/overwrite the sky
   project. Use **128x128** for the Material output's resolution.
2. Move the mouse over empty graph space, press **Space**, search **FBM**, and
   add the ordinary 2D **Noise / FBM** node (not 3D/SDF). Click its title to see
   grayscale noise in the 2D preview.
3. Set these starting values, pressing Enter after each typed value:

   | Parameter | Value |
   | --- | --- |
   | Noise | Perlin |
   | Scale X | 8 |
   | Scale Y | 8 |
   | Folds | 0 |
   | Iterations | 3 |
   | Persistence | 0.45 |

   Keep scale values integral for this periodic-noise starting point. Leave
   unrelated settings alone. Expect medium/small soft soil clumps, not stones
   with black outlines. This is a starting recipe, not a guaranteed final look.
4. Copy only this color line (not the code fences):

   ```text
   #51402F #604B36 #70583F #80674B
   ```

   Click empty graph space, then **Ctrl+V**. Material Maker's paste-colors shortcut
   creates a **Colorize** node. These are color values, not terminal commands.
   If it does not create the node, use Space > Colorize and its gradient editor.
5. Drag **FBM's right output port → Colorize's left input port**. Click Colorize's
   title: its 2D preview should be muted brown, not gray. Dark/light noise maps
   across the narrow brown gradient. No bright yellow/white highlights.
6. Press Space in empty graph space, search **Quantize**, and add that ordinary
   2D filter. Connect **Colorize output → Quantize input**, then set **Steps 32**.
   This is per-channel banding, not a guarantee of exactly 32 image colors.
7. Connect **Quantize output → Material Albedo**. Do not connect Normal, Height,
   Roughness or Metallic. Our game uses base color, not this PBR material's
   sphere lighting. Select Quantize to judge the final flat image.
8. In the 2D preview use **Filter: None** as in your earlier texture work.
   **Ctrl+S** saves the graph. To undo a wrong operation use **Edit > Undo**;
   to disconnect, drag the connected input into empty space and release.

Expected graph:

```text
FBM (8x8, 3 iterations) → Colorize (quiet browns) → Quantize (32) → Material Albedo
```

### B. Export and judge, before adding more nodes

9. Select Quantize's output so it is the image shown in the 2D preview.
   Right-click that preview and choose its still-image export action, not
   animation or the entire PBR export set. Export **PNG, 128x128**, opaque RGB
   or RGBA with fully opaque alpha, as `earth_base_v1.png` beside the graph.
10. In Explorer, right-click the PNG > **Properties > Details**. Verify width
    and height are both **128 pixels**. Preview zoom does not set export size.
11. Run the audit below and look for repeated lines, dark islands or unusually
    recognizable clumps. If the texture is cloud-like/blotchy, first narrow the
    gradient's dark/light range; don't immediately pile on more noise nodes.
    If tiny grain dominates, reduce Iterations to 2 and compare. Change one
    setting at a time, save and export a new version so rollback is easy.

This intentionally omits roots/pebbles and a second detail field until the base
is visible in-game. Noise alone may still look too soft; that is an art feedback
checkpoint, not a reason to silently ship it as accepted final ground.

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
