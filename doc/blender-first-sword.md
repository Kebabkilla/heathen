# Blender beginner exercise: make and save a simple sword

This is the first **model-making** exercise, not an engine-import tutorial.
You do not need a downloaded model, an exporter or any paid add-ons.

You reported **Blender 5.3**. The instructions use Blender's standard keymap,
left-click selection and English command names. I have not run that exact
Blender release here. The core modeling shortcuts below are longstanding;
if a menu label differs, use the command search described below rather than
installing an old Blender version or an unverified exporter.

**Goal:** four simple pieces—grip, guard, blade and pommel—saved in an editable
`.blend` file. We are proving basic modeling first. No UVs, textures, armature,
animation, game-scale conversion or export are required for this exercise.
Game development continues independently with our existing placeholders.

## 0. What the words mean

- **Viewport:** the large area where you see the 3D scene.
- **Object:** one item in the scene, such as a cube, camera or light.
- **Mesh:** the points, edges and flat surfaces making up a model.
- **Vertex:** one corner point. **Edge:** a line between corners. **Face:** a surface.
- **Object Mode:** move/resize a whole item.
- **Edit Mode:** change that item's actual corners/edges/faces.
- **Origin:** the object's reference point, shown as a small dot when selected.
- **3D cursor:** the red/white crosshair where new objects are normally added.
- **Outliner:** the list of scene objects, usually at the upper right.
- **Pommel:** the small end cap at the bottom of the sword's grip.

This exercise uses Z as the sword's long/up direction, X for blade width and Y
for thickness. These are **art-workspace units**, not yet meters or game units.
Do not change the game's collision boxes to make this exercise fit.

## 1. Open a clean scene safely

1. Start Blender. Dismiss the splash panel by clicking outside it.
2. If you already have something open, save it first. Then choose **File → New →
   General**. Do not discard unsaved work you want to keep.
3. Move the mouse over the large 3D viewport. Most shortcuts act on the area
   beneath the mouse; typing while hovering over another panel may do something else.
4. Press **Tab** only if the top-left mode selector says **Edit Mode**. It should
   say **Object Mode** for the next step.
5. Press **A** to select all scene objects.
6. Press **X**, then confirm **Delete**. The default cube, camera and light go away.
   This deletes only scene objects, not files on your computer.
7. Press **Shift+S**, then choose **Cursor to World Origin**. This puts the red/white
   3D cursor at coordinates (0, 0, 0), ready for our new pieces.

**Expected:** an empty grid with the red and green axes crossing at its center.

### Controls you will use

Keep the mouse over the viewport unless a step says otherwise.

| Action | Control |
| --- | --- |
| Select an object | Left-click it, or click its name in the Outliner |
| Orbit around the model | Hold the middle mouse button/wheel and drag |
| Pan the view | Hold Shift + middle mouse button and drag |
| Zoom | Roll the mouse wheel |
| Undo | Ctrl+Z |
| Cancel the current move/scale | Esc or right-click, before confirming |
| Confirm a numeric action | Enter |
| Move / resize / rotate | G / S / R |
| Restrict that action to an axis | Then X, Y or Z |
| Toggle Object/Edit Mode | Tab |
| Rename selected object | F2, type name, Enter |
| Find a command by name | F3, type the command, choose the matching result |
| Front / side / top view | Numpad 1 / Numpad 3 / Numpad 7 |
| Frame the selected object | Numpad decimal point, or F3 → Frame Selected |
| Frame all scene objects | Home, or F3 → Frame All |

The **number pad** is the separate cluster on a full-sized keyboard. The number
keys above the letters do different things. Without a number pad, use the
viewport's **View → Viewpoint → Front/Right/Top** menu. Middle-mouse orbit is
convenient but exact front/top views also work for this exercise.

**Notation:** `S`, `X`, `0.12`, `Enter` means press those in sequence, not together.
After pressing S and X, simply type `0.12`; you do not need to click a text box.
For a negative number, type the minus key before the digits. Use a decimal point.

## 2. Make the grip

1. Press **Shift+A** → **Mesh** → **Cube**. It appears at the world origin.
2. Press **F2**, type `Sword_Grip`, press **Enter**.
3. Press **S**, **X**, type `0.12`, **Enter**.
4. Press **S**, **Y**, type `0.12`, **Enter**.
5. Press **S**, **Z**, type `0.5`, **Enter**.
6. Press **Numpad 1** (front view), then use the wheel to zoom closer if needed.

A default cube is 2 units across each axis. You have made it 0.24 wide,
0.24 thick and 1 unit tall. Its center is still at Z=0, so it spans Z=-0.5..+0.5.

**Expected:** a narrow rectangular grip centered on the horizontal red axis.
It is intentionally simple; we can make it more interesting later.

## 3. Make the guard (the short horizontal crosspiece)

1. Stay in **Object Mode**. Press **Shift+A** → **Mesh** → **Cube**.
2. Rename it with **F2** to `Sword_Guard`.
3. **S**, **X**, type `0.7`, **Enter**.
4. **S**, **Y**, type `0.12`, **Enter**.
5. **S**, **Z**, type `0.08`, **Enter**.
6. **G**, **Z**, type `0.58`, **Enter**.

**Expected:** a horizontal bar sitting directly on top of the grip. The bar is
1.4 units wide and 0.16 tall, so its bottom is at Z=0.5 and top at Z=0.66.

If your grip changed shape instead, you may have stayed in Edit Mode. Undo those
steps with Ctrl+Z, return to Object Mode and add a genuinely new cube.

## 4. Make the blade body

1. Press **Shift+A** → **Mesh** → **Cube**.
2. Rename it `Sword_Blade` with **F2**.
3. **S**, **X**, type `0.25`, **Enter**.
4. **S**, **Y**, type `0.06`, **Enter**.
5. **S**, **Z**, type `1.8`, **Enter**.
6. **G**, **Z**, type `2.46`, **Enter**.
7. Press **Home** or use **F3 → Frame All** to see the whole sword.

**Expected:** a tall, thin rectangular blade above the guard. Its bottom meets
the guard at Z=0.66 and its top is at Z=4.26. It is 0.5 wide and 0.12 thick.
It looks like an unsharpened slab for now—that is correct.

### Give the blade a tapered tip

First save a checkpoint if you wish: **Ctrl+Shift+S** opens Save As; choose a
safe art folder and a filename such as `sword_before_tip.blend`.

1. Select `Sword_Blade` in the Outliner so the grip/guard aren't accidentally edited.
2. Press **Ctrl+A** and choose **Scale**. Do not choose All Transforms or Location.
   The visible size stays the same; the blade's scale values are now 1.
3. With the mouse over the viewport, press **Tab** to enter **Edit Mode**.
4. Press the ordinary **3** above the letters—not Numpad 3—to select faces.
   Alternatively, click the little face-selection square in the viewport header.
5. Press **Alt+A** to deselect the mesh faces. If your keymap differs, use
   **Select → None** in the viewport menu.
6. Press **Numpad 7** (top view). The top cap is a small rectangle, because the
   blade is tall along Z. Zoom in until you can comfortably click that rectangle.
7. Ensure **X-Ray is off**: the X-Ray/two-overlapping-squares header button should
   not be highlighted. Do not toggle blindly if it is already off.
8. Left-click the blade's small top face. It should highlight orange. You are
   selecting the flat end of the blade, not all its side faces.
9. Press **E**, then **Z**, type `0.4`, press **Enter**.
   This **extrudes**: it grows a new section from the selected top face upward.
   From top view you may not see the change yet.
10. Press **S**, type `0.05`, press **Enter**. The new end shrinks almost to a point.
11. Press **Numpad 1** to see the tapered tip from the front.
12. Press **Tab** to return to Object Mode, then **Home** to frame all pieces.

**Expected:** the blade now ends in a narrow tapered section, rather than a flat
wide end. The cap is deliberately tiny, not mathematically zero-sized. This
avoids collapsing vertices/creating degenerate faces in a first exercise.

**If it goes wrong:** Ctrl+Z undoes the most recent operation. If you pressed E
and then cancelled its movement, Blender may still have created a zero-distance
extrusion; undo that extrusion once before retrying, rather than stacking faces.

## 5. Make the pommel (bottom end cap)

1. Ensure **Object Mode**, then **Shift+A** → **Mesh** → **Cube**.
2. Rename it `Sword_Pommel`.
3. **S**, **X**, type `0.18`, **Enter**.
4. **S**, **Y**, type `0.18`, **Enter**.
5. **S**, **Z**, type `0.12`, **Enter**.
6. **G**, **Z**, type `-0.62`, **Enter**.
7. Press **Home** to see the whole sword.

**Expected:** a slightly wider end cap just below the grip. Its top meets the
grip at Z=-0.5. You should now have four named objects in the Outliner.

## 6. Inspect the result before adding detail

1. Look from the front (**Numpad 1**) to check the silhouette.
2. Look from the side (**Numpad 3**) to check blade thickness.
3. Orbit slightly with the middle mouse button to check all four parts align.
4. If Blender's top-level menu is active instead of the viewport, move the mouse
   back over the model before using shortcuts.

Do not worry that it is grey. Solid viewport shading is a modeling view, not a
finished texture/material. Optional inspection: open the small arrow beside
the viewport shading spheres and choose **Color → Random** in Solid mode. This
can give each object a different display color. It **does not paint a texture**
and is not evidence those colors will appear in-game.

Leave bevels, subdivision, detailed engravings and smooth shading alone for this
first pass. In particular, Subdivision can round a sword into an inflated shape;
it is not required to make a low-poly mesh game-ready.

## 7. Save an editable source file

1. Choose **File → Save As** (usually **Ctrl+Shift+S**).
2. Pick an art folder outside disposable game runtime/build folders, for example:
   `C:\game projects\heathen-art\weapons\sword_pilot\source\`.
   Create folders in the save dialog or File Explorer if they don't exist.
3. Name the file `sword_pilot.blend`, then click the dialog's Save As button.
4. For later saves of the same file, use **Ctrl+S**.

Keep the four pieces separate in this master file so each is easy to edit.
**Do not join everything, apply a new global scale or move origins at random**
to guess what the game needs. Those are controlled export-preparation steps.
Do not commit `.blend` or binary exports to this source-only game branch.

For an original model made entirely by you, add a small `provenance.txt` in your
art folder stating that you authored it, which external resources (if any) were
used and what reuse license you choose. Do not claim that textures/meshes copied
from a tutorial/download are original simply because they were edited in Blender.

## 8. Stop here for the first art checkpoint

You have made source geometry, **not yet a game-ready weapon**. Next art stages:

1. Decide the actual grip attachment point and export axes/scale.
2. UV unwrap (lay the surfaces out flat so texture pixels have places to go).
3. Paint a small original atlas, in the same beginner-friendly style as our
   texture workflow.
4. Validate one exporter against your actual Blender version and the engine.
5. Audition the model in isolation without overwriting the current player meshes.
6. Attach/animate it only after the import path is proven.

No game file needs changing while you do this exercise. A screenshot of the
Blender sword would help tailor the next art lesson **when you choose to do it**;
it is not a prerequisite for continuing game-code work. See
[the model pipeline overview](custom-models.md) for format/license constraints.
