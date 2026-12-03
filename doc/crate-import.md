# Import your original Blender crate

One static, non-breakable crate with a **32 x 32 x 32 game-unit base size**
and solid box collision. The placement/scale follow-up adds uniform half-step
scales from 0.5 to 4; see [placement and audit](crate-placement-and-audit.md). No loot, pushing, physics simulation or destruction is added. This
is separate from the accepted character/animation import, which remains unchanged.
The user's screenshot is Blender 5.3, Edit Mode, with a textured cube. A screenshot
is not a mesh/UV/texture export; the actual files remain on the user's PC.

The exporter reads the evaluated selected mesh (including modifiers), preserves
UVs/hard normals, accounts for mirrored transforms, and fits its cube bounds to
X/Y -16..16, Z 0..32. It writes a JSON exchange without applying transforms or
editing the scene. One mesh, one material, no rig/shape keys/animation, at most
512 triangles. The importer validates all geometry and an opaque square
64/128/256/512/1024 PNG, writes MD2/TGA plus retained sources/provenance into an
ignored local registry, and refuses overwrites. Runtime uses only model/skin.
No source mesh, texture or blend upload is needed.

## 1. Save an external Blender source copy

1. In Blender, put the cursor over the 3D view. Your screenshot says **Edit Mode**:
   press **Tab** once to return to **Object Mode**. The mode selector should now
   read Object Mode. Press Tab again to undo the mode change if necessary.
2. Press **Ctrl+Shift+S** for Save As. Create/select this folder using the file
   browser (create missing folders first in Windows Explorer if easier):

   ```text
   C:\game projects\heathen-art\models\crate1
   ```

3. Set the filename to **crate1.blend**, then click **Save As** and confirm if
   asked. Your previous source stays where it was. From now on, Ctrl+S saves
   this external copy, not a file in a generated game runtime.
4. Select only the crate with a left click in Object Mode. Do not select cameras
   or lights. Its evaluated XYZ dimensions must be approximately equal; a normal
   cube is suitable. Do not rotate the cube in Blender for placement: use the
   game entity's angle later. No manual scale/origin/transform application is
   needed. The output is fitted to a 32-unit cube regardless of Blender units.

## 2. Save the texture used by the crate

The user's material includes a Brightness/Contrast node. To preserve that
adjustment, follow [bake the adjusted crate color](crate-baked-color.md), saving
its result as the `crate1.png` used below. Do not simply save the original image
and expect shader adjustments to be included. 64-pixel support requires the
follow-up importer update after PR #23.

For a material with no color-changing nodes, export the **same image already
used by your UVs**, not a screenshot/render of the cube:

1. Open Blender's **UV Editing** workspace. In the Image Editor, choose the
   crate's color image from the image dropdown. If necessary use the editor-type
   button at the area's top-left to choose **Image Editor**.
2. Choose **Image > Save As**. Save as PNG to:

   ```text
   C:\game projects\heathen-art\models\crate1\crate1.png
   ```

3. Keep its original supported square resolution (64, 128, 256, 512 or 1024). Use
   RGB or fully opaque RGBA; do not arbitrarily upscale or repaint it. Confirm
   the saved image shows the same wood/braces seen on your cube. No UV changes.
4. If the material is procedural-only, has several materials/images, or transparent pixels, stop and report that condition. A single
   atlas/bake is needed; do not flatten it by screenshotting the model. The
   PR #25 follow-up supports repeating crate UVs within +/-8 without re-unwrapping.

Keep actual mesh/texture authorship and license information. If the texture is
third-party, preserve its source/license and do not describe it as your original
work. Final-game art remains user-authored; borrowed textures stay test-only.

## 3. Export the mesh after the crate PR is approved and merged

In the normal Windows build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop if either command fails. In Blender:

1. Keep the crate selected in Object Mode. Open **Scripting** at the top. In
   the Text Editor choose **Text > Open** and open:

   ```text
   C:\game projects\heathen\tools\blender_export_crate.py
   ```

2. Put the cursor over the Text Editor and press **Alt+P** (Run Script).
3. Expected: a popup naming **crate1.mesh.json**, written beside the blend:

   ```text
   C:\game projects\heathen-art\models\crate1\crate1.mesh.json
   ```

   The scene should look unchanged. No FBX/MD2 add-on is needed. If an error
   appears, send its exact text rather than repeatedly running it. Existing
   exchange files are never overwritten: back up the previous JSON outside
   this folder before exporting a revision. Do not delete the blend or PNG.

## 4. Convert and register locally

If **both mesh and texture are your own original work**, paste this command as
one line in the normal build prompt:

```bat
python tools\import_crate.py "C:\game projects\heathen-art\models\crate1\crate1.mesh.json" "C:\game projects\heathen-art\models\crate1\crate1.png" --author "Local artist" --license "Original user-authored mesh and texture"
```

Replace the author label if desired. If the texture is borrowed, replace the
license argument with the actual attribution/license before running; do not
assert ownership. Do not upload the art to this conversation for conversion.

Expected: **CRATE REGISTERED**. The generated local registry is:

```text
C:\game projects\heathen\mygame\models\imported\crate_v1
```

It retains mesh.json, skin.png, model.md2, skin.tga and receipt.json as a validated
set. Do not selectively delete registry files. Conversion rejects bad/oversized
inputs before publishing; future staging regenerates and compares outputs to
retained sources even if someone edits hashes in the receipt.

## 5. Place one crate in your edited map

Save your map before refreshing the editor. Reload the updated game definition,
or close/reopen TrenchBroom if the entity list has not refreshed.

1. Open:

   ```text
   C:\game projects\heathen\mygame\maps\tpp_sandbox.map
   ```

2. Press **Escape** to deselect geometry. Use the **Entity Browser**, search for
   **misc_heathen_crate**, and drag one into an open floor area. It is a point
   entity, not a conversion of a world brush. The initial definition displays a box proxy. The placement/scale follow-up
   adds a textured model preview after the generated files are copied into
   the editor asset path; see the linked placement guide.
3. Its `origin` is the **bottom center**. For example, if the floor top is Z=0,
   an empty position could be `0 0 0`; choose an actually clear XY location in
   your map, not blindly the example. The crate extends 16 units each way in XY
   and 32 upward. Do not put it inside the floor or on a player start.
4. Leave `crate_scale` at 1 and `angle` 0 initially. Multiples of 90 give exact box collision. Other
   yaw angles use a conservative enclosing axis-aligned box, so corners have
   extra collision. Pitch/roll are not supported. It cannot move or break. Scale through the `crate_scale` property, not by
   stretching a brush; after the follow-up update its model and collider scale
   together.
5. Press **Ctrl+S**. Ctrl+Z undoes an accidental placement before saving.

## 6. Compile daylight and update the existing runtime

Close the game. Compile the saved map with the approved daylight preset:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
```

Stop on any failure; wait for **SUCCESS**. The preset applies sun160/sky45,
not global fullbright, and does not edit your map. See
[outdoor daylight](outdoor-daylight.md) for worldspawn tuning and rollback.

Before launching, enable scaled props in the existing runtime host config:
open `build-runtime-sky-fix-v2\mygame\heathen-test.cfg`, add
`set g_protocol_extensions 1` before its `map tpp_sandbox` line, and save.
Do not overwrite this file with the stock config (that would select `tpp_test`).
Fully quit/relaunch for this latched switch. Look for
`Game supports Q2PRO protocol extensions.` during server startup.
If textures/editor placement already work and only runtime scale is wrong,
[apply just the config correction](crate-placement-and-audit.md#existing-windows-runtime-no-reimport-or-map-rebuild);
no repeat import, build or map compile is needed for that correction.

Only after successful import/build/compile, copy into the existing runtime:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "build\gamex86_64.dll" "build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
copy /Y "mygame\heathen-sky-animated.cfg" "build-runtime-sky-fix-v2\mygame\heathen-sky-animated.cfg"
copy /Y "build-maps\tpp_sandbox\tpp_sandbox.bsp" "build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
if not exist "build-runtime-sky-fix-v2\mygame\models\heathen_crate" mkdir "build-runtime-sky-fix-v2\mygame\models\heathen_crate"
copy /Y "mygame\models\imported\crate_v1\model.md2" "build-runtime-sky-fix-v2\mygame\models\heathen_crate\model.md2"
copy /Y "mygame\models\imported\crate_v1\skin.tga" "build-runtime-sky-fix-v2\mygame\models\heathen_crate\skin.tga"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

The game DLL copy is essential for the new entity. Keep your local day config
as `sky heathen_sunny_hd_v1 0` followed by `exec heathen-sky-animated.cfg`. That
keeps the HD art, evolving shapes, smaller 0.5 scale, opacity 0.65 and 2048/4096
heights. No new runtime snapshot or sky reimport. Existing runtime manifest is
not a fresh hash receipt after these explicit updates. Future normal staging
includes validated optional crate model/skin/provenance automatically.

Check the crate's wood/braces on all sides, position/scale, ordinary map lighting,
walking collision and jumping onto its top. Confirm the updated exterior gets
sunlight while roofed areas keep shade. No guest test requested at this stage.
Actual Blender/API and Windows gameplay checks remain pending the local export.

## Next: ground, not another prop detour

After one crate works, return to the requested **brown-earth ground set**:
quiet seamless earth, sparse pebble/root variant, and compatible worn path.
Avoid a bright pebble/root stamped in the same spot of every tile. Seamlessness
only hides boundaries; non-repetition needs low-contrast base detail and varied
placement/patches across the map. TrenchBroom does not automatically randomize
textures. Keep the Material Maker 1.8 workflow native 128 square/no PBR and user-
authored; no AI-generated replacement ground, unrelated palette overhaul,
additional character work or forced crate feature expansion.
