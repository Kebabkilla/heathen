# Beginner sword, part 2: UVs, pixel texture and a real in-game preview

Continue from [part 1: make the sword](blender-first-sword.md). You need the four
original sword pieces saved as `sword_pilot.blend`. You do **not** need a model
from the internet, a paid tool or an MD2 export add-on.

This lesson goes all the way to loading **your mesh and your texture in-game**
as a stationary, non-solid art preview. It does not claim to equip the sword,
animate it, implement an inventory item or make its blade deal damage. Existing
melee tests still use server collision samples, not this artwork. Equipping and
attack animation are separate game features; this import foundation is what
makes those possible without guessing whether the art loads.

**Version note:** you reported Blender 5.3. These are standard Blender workflows
and our own static exporter script, not a claim that I have operated your exact
release. Brush names/layout can differ. Use the named controls described below;
if a label isn't present, don't install an arbitrary old add-on to compensate.
The optional real-Blender API smoke test in this repository could not run in the
Linux sandbox because required Blender system libraries were absent. Converter,
asset validation/staging and actual server preview code are automatically tested;
Blender 5.3 UI/export and live Windows rendering are not yet verified here.

## 1. Protect the editable master

1. Open your saved `sword_pilot.blend`.
2. Choose **File → Save As**, usually **Ctrl+Shift+S**.
3. In the same external art folder, save as `sword_pilot_game.blend`.
4. Check the title/save path is the new filename. Subsequent Ctrl+S saves affect
   the game-preparation copy, not your original four-piece master.
5. Move the mouse over the 3D viewport. Ensure **Object Mode** in its top-left
   selector. Select only the four sword pieces: if the scene contains nothing
   else, **A** selects them. Otherwise use Shift+left-click in the Outliner.
6. Press **Ctrl+A → Rotation & Scale**. Their visible shape stays the same.
7. Press **Ctrl+J** to **join** the selected meshes into one object.
8. Press **F2**, name the object `Sword_Export`, **Enter**.
9. Press **Shift+S → Cursor to World Origin**.
10. Press **F3**, search **Origin to 3D Cursor**, run that command. It changes
    the reference point, not the visible geometry. The origin is now at the
    center of the grip, where the first cube was created.
11. **Ctrl+S**.

**Expected:** one selected sword object, same shape as before. The grip center
is still at world (0,0,0), blade extends up along Z, width along X, thickness Y.
Don't move it to the floor or rotate it to point sideways. Our exporter keeps
these axes and multiplies positions by 8: the lesson's roughly 5-unit sword
becomes roughly 40 game units tall. A preview is deliberately upright, not held.

If Ctrl+J wasn't available, ensure Object Mode and that all selected items are
meshes. Do not include cameras/lights/armatures. Undo with Ctrl+Z if you joined
the wrong items; the separate master remains your safety copy.

## 2. Check faces and make flat shading intentional

A **normal** tells the game which direction a surface faces for lighting and
back-face culling. A backwards face may disappear when viewed from outside.

1. Select `Sword_Export`; **Tab** enters Edit Mode.
2. Press **A** to select all of its geometry.
3. Press **Shift+N** to recalculate normals outside.
4. **Tab** returns to Object Mode.
5. Press **F3**, search **Shade Flat**, run it.

**Expected:** crisp planar surfaces, not rounded/subdivided edges. This pilot
exports flat triangle normals. Smooth shading, materials, lights and shader
nodes are not baked into the mesh. Avoid bevel/subdivision modifiers for now;
the pilot limits the evaluated export to **512 triangles**.

## 3. UV unwrap: give every surface a place on the texture

A **UV map** is a flat layout of the mesh's surfaces on a picture. Think of
opening a cardboard box and laying it flat so you can paint the cardboard.
**UV islands** are separate flattened pieces. We want them not to overlap, or a
paint stroke on the grip could also appear on the blade.

1. Click **UV Editing** in the workspace tabs at the top of Blender. It normally
   shows a UV editor on the left and a 3D viewport on the right.
2. Select `Sword_Export` in the right viewport; **Tab** to Edit Mode if needed.
3. With the mouse over the right viewport, press **A** to select all geometry.
4. Press **U**, then choose **Smart UV Project**. Alternatively **F3 → Smart UV
   Project**. Accept the default angle limit (normally around 66 degrees).
5. Set **Island Margin** to about **0.04**, if that field is in the dialog, then
   confirm. If your version shows options after the command, press **F9** before
   performing another operation and adjust that margin there.
6. Look at the left UV editor: small polygons should appear within the main
   square. Hover over it and press **Home** if the layout is offscreen.

**Expected:** separate little strips/shapes inside the 0–1 texture square, with
space between them. A narrow sword produces long thin islands; that isn't an
error. Don't move islands beyond the square or stack them on top of each other.
This first layout prioritizes reliability over optimal texel density.

**Texel** means one texture pixel on the model. A 128-pixel atlas has limited
room; broad bands will read better than tiny text or individual scratches.

## 4. Create a small opaque texture image

1. In the left UV editor's header, click **New** to create an image. If the button
   is hidden, use its **Image → New** menu instead.
2. Name it **Sword_Atlas**.
3. Set **Width 128**, **Height 128**.
4. Choose **Blank** generated type, not UV Grid or Color Grid.
5. Set the starting color to an opaque medium grey. A suitable hex color is
   `747C88` (or `747C88FF` if the hex field includes alpha).
6. Disable **Alpha** if offered, and leave **32-bit Float** off. Confirm.
7. In the image editor, choose **Image → Save As**.
8. Save next to the `.blend` file as **`sword_atlas.png`**.
9. In the save options choose **PNG**, **RGB**, **8-bit** (not RGBA with
   transparent pixels, not indexed color, not 16-bit). Confirm **Save As Image**.

**Important:** Ctrl+S saves the Blender scene; it does **not reliably replace
saving the painted image separately**. After painting you must also use
**Image → Save**. An asterisk near the Image menu/name means unsaved changes.

This model texture uses a true-color TGA at runtime, converted by our tool from
your PNG. It is **not** a wall texture, so don't send it through the WAL/TrenchBroom
texture importer or try to create a new Quake palette.

## 5. Connect the image to one simple material

A **material** is Blender's surface setup. A **shader** computes its lighting.
For this pipeline only the mesh, UVs and saved picture are exported—not the
whole Blender shader. We connect the image so you can preview/paint it correctly.

1. Return the object to **Object Mode** (mouse over the 3D viewport, **Tab**).
2. Click the **Shading** workspace tab.
3. Select `Sword_Export`. The lower panel should be the **Shader Editor**.
4. If no material exists, click **New** in that panel's header. Rename it
   **Sword_Pilot** in the material name field.
5. You should see **Principled BSDF** connected to **Material Output**. Leave that
   connection intact. If you don't, make sure the shader editor is showing the
   object's material rather than World nodes.
6. Hover over the shader editor. **Shift+A → Texture → Image Texture**. Click to
   place that new node to the left of Principled BSDF.
7. On the Image Texture node, use its image selector/dropdown to choose
   **Sword_Atlas**. Do not create another new blank image with the same name.
8. Drag from its yellow **Color** dot to the Principled shader's yellow
   **Base Color** dot.
9. Set the Image Texture node's **Interpolation** dropdown to **Closest**.
10. On Principled BSDF set **Metallic 0**, **Roughness 1** for a simple preview.
11. Click the Image Texture node so it remains the active selected node.
12. Hover over the 3D viewport, press **Z**, choose **Material Preview** (or click
    its material-preview sphere at the top right of the viewport).

**Expected:** the sword looks grey and the material uses Sword_Atlas. Pink means
Blender cannot find an image—select/open your saved PNG in that image node.
If it is still showing random object colors, you are likely in Solid mode.

Closest is for Blender preview only. In-game filtering is controlled by the
game's nearest-filter setting; Blender's nodes/roughness are not exported.

## 6. Paint broad base colors directly on the sword

Texture painting means changing pixels in Sword_Atlas by brushing on the model.
First choose the active image node as above. Save a checkpoint with Ctrl+S.

### Select only the grip's faces

1. Go to **Layout** or use a convenient 3D viewport. Select `Sword_Export`.
2. Enter **Edit Mode** with **Tab**.
3. Press the ordinary **3** above the letters for **Face Select** (not Numpad 3).
4. **Alt+A** deselects everything; alternatively **Select → None**.
5. Move the mouse over a visible grip face and press **L** (**Select Linked**).
   Because we joined separate cubes without welding them, this selects the grip,
   not the guard/blade/pommel. Orbit if you can't see the grip clearly.
6. Check only the grip is orange. If another piece is orange instead, Alt+A and
   try again. Do not press L over the UV editor or Outliner.
7. Change the 3D viewport mode selector to **Texture Paint**. You can use the
   **Texture Paint** workspace too, but keep the same Sword_Export object active.
8. Enable **Face Selection Masking for Painting** in the viewport header (the
   small face/selection-mask button; hover to read the tooltip). This tells
   Blender to paint only the faces selected in Edit Mode.

### Fill the grip brown

1. Ensure the paint image/material slot is **Sword_Atlas**. If Blender shows a
   missing paint slot warning, return to Shading and select the Image Texture
   node connected to Base Color. Don't add a second unrelated image.
2. In the paint toolbar, choose **Fill** (paint-bucket icon). Press **T** to show
   the toolbar if hidden. Some versions group tools: hold a tool icon to reveal
   its group, and use tooltips to find Fill.
3. Open the active tool's color swatch (top Tool Settings or the right-hand
   **Active Tool** settings panel). Set brown, for example hex **`68422EFF`**
   (without the final FF if the field takes six digits).
4. Set strength to **1.0** if shown, then left-click a selected grip face once.
5. Orbit to check the other grip faces. If Fill only affected one area in your
   version, fill the remaining selected grip surfaces too.

**Expected:** the grip is brown while the other pieces stay grey. If the whole
sword changes color, **Ctrl+Z immediately**: the paint mask wasn't active or too
many faces were selected. Redo face selection/masking before continuing.

### Repeat for the other pieces

Use the mode dropdown to return to **Edit Mode**, Alt+A to deselect, hover a
surface of the desired piece and L to select that connected part. Return to
Texture Paint, keep the face mask enabled, choose Fill and its color, then fill:

| Piece | Suggested base color | Hex (with opaque alpha) |
| --- | --- | --- |
| Blade | blue-grey steel | `8998A6FF` |
| Guard | muted brass | `AA8348FF` |
| Pommel | darker brass | `876736FF` |

You don't need these exact colors. They are an original starter palette, not a
requirement to imitate another game's artwork.

**Expected:** one image supplies all four colors through the non-overlapping UVs.
This is real texture color, unlike the Random object-display colors in part 1.
Save the image now (**Image → Save**) and save the `.blend` (**Ctrl+S**).

## 7. Add a few readable pixel details

Do one piece at a time with the same face mask to avoid painting adjacent parts.

1. Select the blade faces as above and return to Texture Paint.
2. Choose a **Draw/Paint** brush instead of Fill. In newer Blender layouts,
   brushes live in the bottom **Asset Shelf**: choose a built-in hard paint
   brush, often **Paint Hard**. Do not download a brush pack. **T** shows tools;
   Tool Settings/Active Tool shows the selected brush's settings.
3. Choose a pale steel color such as **`BCC6CCFF`**. Use strength 1 and a small
   radius initially (about 2–4 screen pixels when zoomed close). Turn brush
   falloff hard/constant if available; do not enable smooth/blur tools.
4. Draw a simple highlight band near one long blade edge. Hold left mouse to
   draw; release to finish. Orbit and draw the back too if desired.
5. Choose a darker steel **`53616FFF`** and add one broad darker band/short nick.
6. On the grip, add a few horizontal dark-brown wrap marks (**`3D2A20FF`**).
   Keep them thick enough to survive viewing the sword at game distance.
7. **Ctrl+Z** removes a bad stroke. You are editing pixels, not cutting geometry.

Brush radius in the 3D viewport is not the same as a guaranteed one-texel width.
For exact pixel touch-up, use the **Image Editor** displaying Sword_Atlas, set
its mode to **Paint** if necessary and zoom into the actual pixels. Use a hard
one-pixel brush there. The UV overlay helps identify islands. Do not rescale or
blur the image after painting. Keep a few pixels of painted padding outside
island edges (the paint tool's **Bleed** setting, around 2–4 pixels) to avoid
visible seams; the island margin provides space for that padding.

No need for noise, gradients, normal maps, roughness maps or automatic PBR
materials. Start with a readable silhouette and a handful of deliberately
placed bands. The engine will still light the mesh; a texture highlight is
painted color, not an actual metallic reflection.

**Save twice:** Image → Save for `sword_atlas.png`, then Ctrl+S for the `.blend`.
To check the external image is real, use Image → Open in another editor panel
and open that PNG from disk; don't rely only on an unsaved Blender image.

## 8. Export geometry with our script (not an add-on)

First update the game checkout using your usual Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

Stop if that fails. No new Meson option/dependency is required for the game.

In Blender:

1. Save the game-preparation copy and its painted PNG as above.
2. Return the 3D viewport to **Object Mode**. Select **only Sword_Export**.
3. Switch to the **Scripting** workspace. In its Text Editor choose **Text → Open**
   (or its Open button).
4. Open this repository file:
   `C:\game projects\heathen\tools\blender_export_sword.py`.
5. Read its header if you wish; it exports selected static meshes to JSON beside
   the saved `.blend`. It does not install an add-on or change your model.
6. Click **Run Script** (the triangular play button in the Text Editor header),
   or hover over the Text Editor and press **Alt+P**.
7. Expect a confirmation **Saved sword_pilot_game.mesh.json**. Check File Explorer
   beside the `.blend` for that file.
8. If no confirmation appears, use **Window → Toggle System Console** on Windows
   to read the error/traceback. Do not repeatedly run without reading the error.

The exporter triangulates the evaluated mesh temporarily without changing your
editable source. It exports world-space positions x8, flat normals and the
active UV map. It does not export animation, rig, shader nodes, lights or images.
The importer separately takes your explicitly saved PNG.

The exporter refuses to overwrite its `.mesh.json`. For another revision, move
that exchange file into an external backup folder, save your revised scene/image
and run again. Do not delete your `.blend` or PNG to resolve this warning.

## 9. Convert and register your sword safely

Assume your art folder is:

```text
C:\game projects\heathen-art\weapons\sword_pilot\source\
    sword_pilot.blend
    sword_pilot_game.blend
    sword_pilot_game.mesh.json
    sword_atlas.png
```

If you used another folder, replace the two absolute paths in the command below.
In the normal Windows build prompt (not Blender's Python console):

```bat
cd /d "C:\game projects\heathen"
python tools\static_model.py "C:\game projects\heathen-art\weapons\sword_pilot\source\sword_pilot_game.mesh.json" "C:\game projects\heathen-art\weapons\sword_pilot\source\sword_atlas.png" --author "Your name" --license "Original mesh and texture by me; CC0-1.0"
```

Replace **Your name**. The CC0 wording is an example **only if you actually
choose to dedicate your original work under CC0**. Use the real license you
choose instead. Do not claim an imported/downloaded mesh or texture is your
original work. Preserve any attribution/license notices required by its source.
The tool records what you supply; it cannot verify ownership for you.

**Expected:** `IMPORTED: ...\mygame\models\imported\sword_pilot`.
This local ignored directory contains the exchange/PNG inputs, converted MD2,
TGA and a hash/provenance receipt. No Blender executable is required to convert
that already-exported geometry. The original art files are not modified.

The converter rejects missing/invalid UVs/normals, nonfinite positions, zero-area
triangles, oversized meshes/bounds and non-128/256 square atlases. It deliberately
supports one static sword slot, not arbitrary models or skeletal animation.
It uses the bundled engine's normal table, handles UV vertical orientation and
MD2 winding, and quantizes positions to MD2's single-frame byte coordinates.
Small quantization changes are expected. Detailed/deforming models need a later
pipeline decision, not a higher polygon count forced through this pilot.

If it says the pilot already exists, **move that entire local sword_pilot import
folder to an external backup folder** before reimporting. Don't edit its receipt
by hand or copy a new skin into it: staging validates hashes and regenerates the
outputs from the stored inputs. Keep your master and provenance backed up.

## 10. Stage a fresh host/guest pair

Close old games. Use a map that has already compiled successfully, such as your
`tpp_sandbox`. In the build prompt:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sword-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sword-guest
```

Existing runtime folders are never overwritten. For another revision, use a new
suffix, for example `build-runtime-sword02-host`/`-guest`, and launch those exact
new folders. An already-running old snapshot will not acquire your new asset.
If staging reports a map/BSP mismatch, rebuild the saved map using the normal
map tool first. No map source edit is required just to preview the sword.

Both snapshots get the **same validated mesh and texture** at the fixed runtime
path `mygame/models/heathen_sword/`. The staging manifest records provenance.
No unrelated model files, Blender projects or source PNGs are copied into the
runtime. Never overwrite `players/male/tris.md2`, `players/male/weapon.md2` or the
reserved split-body preview meshes.

If you have not imported a sword, staging generates a plain original grey
fallback at that path instead. This lets code development/testing continue
without requiring you to complete the art lesson first. The manifest's
`sword_pilot` field is null for fallback, or your receipt for a custom import.

Launch host first:

```bat
start "" "C:\game projects\heathen\build-runtime-sword-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-sword-guest\launch-join.cmd"
```

## 11. View the sword in-game

In the **host** console:

```text
set g_swordpreview 1
```

In either player's console, while alive on an open floor:

```text
cmd swordpreview
```

Close the console. An upright sword preview is placed about 64 units ahead,
with its grip at player-eye height. Walk a short distance back if needed to see
its tip, and walk around it to inspect both sides. It floats deliberately: no
pedestal, physics or pickup is being tested. Open floor/clearance is needed; its
placement trace only checks the grip path and does not guarantee the full tall
mesh fits under a low ceiling.

**Expected with your import:** your silhouette and your brown/brass/steel painted
texture. **Expected without one:** the plain cuboid grey fallback. Both clients
should see the same preview placed by either player, subject to ordinary PVS
visibility (being in the same visible area). The game uses server entities for
placement; clients do not send arbitrary model paths or hit claims.

For chunky filtering, query the game console:

```text
gl_texturemode
```

If necessary, temporarily set `gl_texturemode GL_NEAREST`; record your old value
first so you can restore it. This affects other game textures too. Do not confuse
the renderer's scene lighting with the base texture: try a reasonably lit area.

Spawn again to reposition your own preview (wait about a second between requests).
Each player gets at most one. The model is **non-solid, non-damageable and not
an item**. You can walk through it. Swinging near it does not use its blade or
make it take damage. Dummy melee/guard remain independent and unchanged.

Cleanup in the requesting player's console:

```text
cmd swordpreview clear
```

Clear works even after host `set g_swordpreview 0`. Disconnect also cleans up that
player's preview, not the other player's. The usual new-map reset removes runtime
entities. These are temporary art auditions, not persistent inventory objects.

## 12. Troubleshooting without guessing

| Symptom | Check/action |
| --- | --- |
| Wrong grey sword | Check staged manifest `sword_pilot`; null means fallback. Import first, stage fresh, launch the new folder. |
| Pink/checker skin or invisible faces | Verify image/node in Blender, normals outside, and use staged validated files. Don't rename FBX/GLB to MD2. |
| Color/texture looks stale | Image → Save in Blender, reimport a new validated revision, stage/launch fresh. Ctrl+S alone is not image save. |
| Texture painted on the wrong part | Undo; check UV overlap and face-selection mask. |
| Export says missing UV | Smart UV Project on all faces; ensure the intended UV map is active. |
| Export says too many triangles | Remove subdivision/bevel/high-poly modifiers. The limit is after evaluated modifiers. |
| PNG rejected | Save 128x128 or 256x256, RGB 8-bit, no interlace/transparency; don't submit a screenshot/JPEG renamed PNG. |
| Model huge/offset | Keep the lesson's world coordinates, origin at grip center, no extra x8 scale in Blender. Exporter already scales x8. |
| Placement blocked | Face a clear open area, then retry after a second. No collision override required. |
| No preview command/result | Use a newly rebuilt/staged runtime and enable the host gate, not only a guest-local cvar. |
| Export script error | Read the Windows system console traceback. Keep the source; no exporter add-on installation is needed. |

## What this completes—and what remains game development

Completed path: original Blender geometry → UV layout → saved painted PNG →
static JSON exchange → validated MD2/TGA → explicit staging → server-owned
in-game art preview. Both source art and runtime provenance are preserved.

Not completed by this lesson: a held-weapon attachment, socket/bone animation,
collision-driven sword trails, a weapon item/pickup, skills, stamina or parrying.
Those need game code and separate acceptance, not a last-minute rename of the
preview model. You do not need to finish the lesson or send screenshots before
unrelated game development can continue.

## Follow-up: select and hold the imported sword

The separate [equipment milestone](sword-equipment.md) now adds per-player menu
selection, a temporary right-hand attachment and primary-attack timed training
swings. This extends the static import/preview path without replacing its assets
or requiring a new export. The user reports their sword imported in-game; live
held-weapon fit and new primary routing still need their own focused check.
This is not final skeletal hand animation, mesh-driven damage or a first-person
viewmodel. Existing standalone previews remain available.
