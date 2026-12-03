# Bake the crate's adjusted color in Blender 5.3

PR #23 is merged. The user shows `crate1_64.png` feeding a Brightness/Contrast
node (brightness -0.020, contrast 0.100), then Principled Base Color. The desired
game image is the **adjusted color**, not the unmodified input PNG.

Blender's Image > Save As on the source image does not evaluate shader nodes.
Exporting only mesh/UVs also does not carry the node graph into MD2/TGA. Bake the
color chain through an Emission shader so lights, HDRI, shading and shadows are
not painted into the texture. The result preserves the base-color adjustment,
not the exact lit appearance of the Blender material-preview viewport. In-game
map lighting will shade it separately. No runtime fullbright flag is added.

The source name suggests 64 square but does not prove the actual dimensions.
Check its dimensions and keep them. The crate importer follow-up accepts 64 as
well as 128/256/512/1024, so do not upscale a 64 image to satisfy the importer.
No external add-on, art upload, new model, UV edit or procedural repaint needed.

## Before starting

1. Open:

   ```text
   C:\game projects\heathen-art\models\crate1\crate1.blend
   ```

2. Press **Ctrl+S** now, saving the current material with its Brightness/Contrast
   adjustment. Keep the original texture and existing `crate1.png` backed up;
   the newly baked file will be saved under a separate name first.
3. Select only the crate in **Object Mode**. If in Edit Mode, put the cursor over
   the 3D view and press **Tab**. Keep its active UV map; do not unwrap it again.
4. Work in the **Shading** workspace, where your screenshot already shows the
   image -> Brightness/Contrast -> Principled -> Material Output chain.

The following node/engine changes are temporary. **Do not save the blend again
while they are in place.** At the end, File > Revert restores this saved source.

## 1. Select a bake-capable engine

In the Properties editor on the right, open **Render Properties** and set
**Render Engine** to **Cycles**. CPU is sufficient for this tiny bake; no GPU
setup is needed. Wait for compilation if Blender is busy.

## 2. Send only adjusted color to the material output

1. Put the cursor over the Shader Editor. Press **Shift+A**, choose **Search**,
   type **Emission**, and select the **Emission shader** node. Place it in an
   empty area without dropping it onto an existing wire.
2. Drag from the **Color output** (yellow dot) of your **Brightness/Contrast**
   node to the new Emission node's **Color input**. Leave its existing Base
   Color connection in place.
3. Set Emission **Strength** to **1.000**.
4. Drag Emission's shader output to Material Output's **Surface** input. This
   temporarily replaces the Principled -> Surface connection; do not delete
   Principled or any of the source nodes.

Expected: the adjusted color now goes directly to the output without material
lighting. The model may look flatter/brighter in the viewport; that is expected
for this temporary bake setup, not the intended game lighting.

## 3. Create a different image as the bake target

1. In the Shader Editor press **Shift+A**, search **Image Texture**, and add a
   new node in empty space. **Do not connect it to anything.**
2. Click **New** on this new node. Name it **crate1_color_baked**.
3. Set Width/Height to match the source image. If it really is 64 square, use
   **64** and **64**. Leave **32-bit Float** off and **Alpha** off for an opaque
   standard image. Click **New Image**. Keep its color space **sRGB**.
4. **Click the new target node last**, so it is the active node. The original
   source-image node must NOT be the active bake target. Leave the target node
   disconnected, avoiding a read/write feedback loop.

## 4. Bake

1. In Render Properties expand **Bake** (scroll down if necessary).
2. Set **Bake Type** to **Emit** (Emission).
3. Leave **Selected to Active** off. Bake target should be **Image Textures**.
   Keep **Clear Image** on. A small margin such as **2 px** is sufficient for
   this first small atlas; retain existing UV layout.
4. With only the crate selected and the new image node still active, click
   **Bake**. Wait until the progress indicator finishes.
5. In the Image Editor, choose **crate1_color_baked** from the image dropdown.
   Expected: a flat wood/braces atlas with the Brightness/Contrast adjustment,
   not a rendered perspective cube, and no newly baked light/shadow direction.

If Blender reports no active image or a circular dependency, stop: confirm
that the new **disconnected target image node** is active, not the source node.
If nothing baked or the result is black, do not overwrite your previous PNG;
report the exact error/setup. This workflow requires actual local Blender
verification; automated importer tests cannot prove the bake result.

## 5. Save the baked pixels, then restore your original material

1. In the Image Editor choose **Image > Save As** and save:

   ```text
   C:\game projects\heathen-art\models\crate1\crate1_color_baked.png
   ```

2. Select **PNG**, **RGB**, **8-bit**. Keep **Save As Render** off, if shown,
   so the view transform/look is not applied again. Save the image. It is a
   separate external file; Ctrl+S on the blend alone would not save its pixels.
3. Open that PNG in your normal Windows image viewer. Confirm it is the intended
   adjusted atlas. Keep the untouched source image for future revisions.
4. In Blender choose **File > Revert**, then confirm **Revert**. This reloads the
   saved source from Before starting, removing temporary bake nodes/engine
   changes. Do not save the temporary setup over it. The externally saved baked
   PNG remains on disk. Your original Brightness/Contrast material is restored.
5. In Windows Explorer back up the previous `crate1.png` if desired, then copy
   `crate1_color_baked.png` to:

   ```text
   C:\game projects\heathen-art\models\crate1\crate1.png
   ```

   The importer command in the crate guide will now use the corrected pixels.
   Do NOT feed the baked PNG back through the Brightness/Contrast node unless
   you intentionally want the adjustment applied twice.

Continue with [crate mesh export/import](crate-import.md), using the restored
original scene and the new baked `crate1.png`. If the old PNG was already
registered, do not overwrite just skin.tga in the registry: the retained PNG
and receipt must correspond. Back up the whole old crate registry externally
before a deliberate reimport. Current screenshot shows only blend/PNG, so no
existing registered crate is assumed. Ground work follows this crate check.
