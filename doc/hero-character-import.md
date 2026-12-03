# Bring the Blender hero into Heathen: safe first handoff

The current dodge/parry/bash gameplay slice is user-accepted. The next art task
is the user's model near:

```text
C:\Users\Satan\Documents\Blender Projects\tutorial\male-character-ps1-style\source\hero
```

That is a path on **your Windows PC**, not a folder the coding sandbox can read.
The model has not yet been imported, recolored, animated or visually verified in
Heathen. Do not copy unknown files into `players/male` and overwrite the accepted
placeholder. The static sword exporter is not a character exporter.

## Confirmed scope and source

The user has confirmed this is **temporary local testing only**, not final-game
art. Final models, textures and sounds must be hand-made by the user. A recolored
or modified version of this downloaded character is still temporary third-party
art; it must not be promoted into the final asset set.

- Source: [Male Character PS1-Style by vinrax](https://sketchfab.com/3d-models/male-character-ps1-style-78640adbd76b48129e9316259695c742).
- The fetched listing says **Free Standard**, **NoAI**, and describes a simple
  humanoid rig. These are not CC0/public-domain terms. Keep the download's actual
  license/receipt locally; [Sketchfab's terms](https://sketchfab.com/licenses)
  restrict standalone redistribution. No public-repository asset upload is planned.
- Respect NoAI: keep the mesh, textures and animation files on the user's PC;
  do not upload them into this assistant or a generative image/model service.
  Local deterministic inspection/export tooling is the intended workflow.
- The screenshot shows Blender objects `rig` and `male_player`, and a saved
  `tutorial.blend`. This confirms visible armature presence, not verified weights,
  bone compatibility or successful runtime animation.
- Explorer shows `hero`, two PNGs (`man_t256`, `man_tex256`), and
  `Standing Torch Light Torch`. Windows hides extensions in that screenshot, so
  “3D Object” does not establish the actual mesh format. The separate custom
  animation is **not needed** and must not be imported/exported for this pilot.
- The red shirt in the viewport and blue/teal shirt in the displayed image may
  reflect different selected images/material settings. Do not assume either PNG
  is the active base color until the local report/material assignment is checked.

### Immediate local step (no game rebuild or PR merge needed)

1. In Explorer select **View → File name extensions**. This only reveals names;
   it does not rename or convert anything. Tell me the full `hero` filename.
2. Work from the already open Blender scene. Use the safe Save As instructions
   below, then run the report script locally. No exporter add-on is needed.
3. Share only the metadata JSON (review local paths first), or paste its
   `meshes` and `armatures` sections if easier. Do not attach the downloaded
   mesh, texture PNGs, packed `.blend` or animation files to this conversation.
4. Keep `Standing Torch Light Torch` untouched in the original folder. Merely
   seeing action names in a metadata report does not mean we will use them. Do
   not delete actions, clear transforms or remove the rig to exclude that clip.

The screenshots and source URL resolve the source/intent questions. The remaining
technical blocker is the local scene report, not another request for permission
or a guest/co-op test. It will determine a concrete scale/bone/export pilot.

## 1. Keep the original; make one game-preparation copy

These are file-preparation steps, not a request to model or rig the hero yourself.

1. Keep the downloaded/existing `male-character-ps1-style` folder exactly where
   it is. Do not delete it or move its textures. Keep its license/README too.
2. In File Explorer, create these folders outside the code repository:

   ```text
   C:\game projects\heathen-art\characters\hero\source
   C:\game projects\heathen-art\characters\hero\textures
   C:\game projects\heathen-art\characters\hero\exports
   ```

3. Open the character scene you already imported in Blender. If you are not sure
   which `.blend` contains it, use **File → Open**, browse the original folder,
   and identify the saved scene. Do not enable **Auto Run Python Scripts** for
   an untrusted downloaded file. No exporter add-on is needed for this step.
4. Choose **File → Save As** (**Ctrl+Shift+S**). Browse the new `source` folder,
   name the copy **`hero_import.blend`**, then click **Save As**. Confirm the
   filename/path is the copy before doing anything else.
5. If the textures are visible, choose **File → External Data → Pack Resources**
   and **Ctrl+S**. This stores referenced resources inside the copy, not the
   original. Keep the original files anyway. If textures are pink/missing, do
   not paint over them or apply a replacement material: tell me which files the
   original folder contains. Packing cannot recover missing textures.
6. Do **not** apply transforms, join meshes, rename bones, delete the armature,
   change the rest pose or overwrite source texture files. These operations can
   break an imported rig. The inspection script does none of them.

**Expected:** the same-looking character, safely saved as `hero_import.blend`.
The original is the recovery copy. If a preparation edit changes the appearance,
use **Ctrl+Z** or reopen the original without saving over it.

## 2. Make a small character report, without an add-on

Once `tools/blender_character_report.py` is in your updated code checkout:

If the new PR is not merged yet, you can instead open
[the report script on the development branch](https://github.com/Kebabkilla/heathen/blob/arena/bc4e53d6-heathen/tools/blender_character_report.py),
use GitHub's **Download raw file**, and save it as
`C:\game projects\heathen-art\tools\blender_character_report.py` (create `tools`
first). Open that downloaded path in step 2 instead. You do not need to change
your Windows Git branch, build the game or launch a guest just to inspect art.


1. In Blender, click the **Scripting** workspace tab at the top. If hidden,
   scroll the workspace tabs horizontally until you see it.
2. In the **Text Editor** panel (the code/text area, not the Python Console),
   choose **Text → Open**. Open:

   ```text
   C:\game projects\heathen\tools\blender_character_report.py
   ```

3. Click **Run Script**, the small triangular play button in the Text Editor's
   header. Alternatively, put the mouse over that editor and press **Alt+P**.
4. A success popup should say it saved `hero_import.character-report.json`.
   Find it beside the saved copy:

   ```text
   C:\game projects\heathen-art\characters\hero\source\hero_import.character-report.json
   ```

5. The script only reads scene metadata and writes that JSON. It does not export
   geometry, apply modifiers or modify the rig/animation/texture. Re-running
   refuses to overwrite an existing report; move the previous report to a
   backup folder or rename it before intentionally reporting a changed scene.
6. If it errors, use **Window → Toggle System Console** on Windows to see the
   Python traceback. Send the error text instead of installing an old exporter.

The report lists mesh/triangle counts, UV/material names, referenced textures,
armatures, bone hierarchy and action names/frame ranges. It contains local image
paths/object names: review it before sharing. Mock/API-contract tests run in this
repository; this script has not been live-verified against your Blender 5.3 scene.

## 3. What to send next

Send metadata only; **no ZIP or third-party asset upload is required**:

- The `.character-report.json` text, reviewed for private local paths, or just
  its `meshes` and `armatures` sections first.
- The full filename/extensions revealed in Explorer and any local script error.
- Confirm that the license retained with your download matches the listing;
  source URL/creator and temporary-only intent are already recorded above.

Keep both texture PNGs and the large editable `.blend` in your external art
workspace, not in this conversation, this Git branch or `build-runtime-*`.
For a later shirt pilot we can provide deterministic local mask/recolor tools
once material/UV metadata establishes the contract; no AI recolor is planned.
The screenshot is not the mesh itself, and no actual character export is claimed.

## 4. How player two, an enemy and the rig will be handled

**Player two's T-shirt:** create a separate skin/atlas copy using the actual
shirt UV/material region, not a global hue swap that recolors skin, hair and
weapons. Assign skins independently per player so co-op identities stay distinct.
The exact alternate shirt color is still your choice. No recolor has been made. Atlas/mask selection will be checked locally,
not by uploading the NoAI texture into a generative service.

**Enemy variation:** reuse permitted geometry/rig but create a visibly different
skin/silhouette/equipment treatment in separate asset slots. Do not replace every
sentinel, increase its hitbox or change accepted damage merely by importing art.
An enemy audition comes before converting the existing encounter appearance.
Its exact appearance is not yet chosen.

**Use the rig for animations?** Potentially yes. Preserve the original armature
and animations in Blender. We must inspect bone weights/hierarchy, control versus
deform bones, available clips, scale and licensing first. The renderer loads MD2/
MD3 vertex frames and an MD5 skeletal replacement path; it does not load `.blend`,
FBX or glTF directly. A baked-frame pilot can still be authored using the rig.
A skeletal route requires a verified exporter and an adapter for independent
upper-body aim/lower-body locomotion, attachments and combat timing. The current
placeholder's split-pose frame layout is not a universal rig convention.

First prove this real mesh in an idle pose and one short animation, with the
accepted movement/camera/collision unchanged. Only then map the full locomotion,
attacks, block, parry and roll clips. See [custom model constraints](custom-models.md).


## 5. Received local inspection result

The user successfully ran the report in Blender 5.3.0 on `hero_import.blend`.
This is a real local script execution, not a real engine export/render test.
Private absolute texture paths are intentionally not retained here.

- One mesh, `male_player`: 498 vertices, 953 base triangles, `UVMap`, material
  `hero`, no shape keys. Evaluated/exported triangle counts remain unverified.
- One armature, `rig`: 32 reported deform bones, rooted at `pelvis`; spine/chest/
  neck/head, bilateral shoulder/arm/hand and thigh/shin/foot chains are present.
  Names provide a plausible humanoid mapping, not proof of correct weights.
- No actions, active action or NLA tracks: the separate torch clip is absent
  from this saved scene. No animation deletion or import is needed.
- Mesh armature modifiers report `rig` and a null target. Leave both untouched
  until the modifier settings are checked; an empty second modifier alone does
  not prove deformation failure.
- Object scale is 0.01 on all axes; reported dimensions are approximately
  (0.743, 1.910, 0.320). The long dimension is Y. These values do not establish
  evaluated world-space upright direction; inspect object/rig transforms before
  choosing an export conversion. Do not apply transforms or change collision.
- Two 256x256 image datablocks are loaded (`man_t256-wariat.png`, `man_t256.png`)
  but unpacked. `man_tex.png` reports 0x0 and an external drive reference.
  The current report does not trace material node links, so it cannot identify
  which image drives Base Color or whether the missing datablock is unused.
- `license_verified: false` is the report's deliberate default, not a license
  rejection. Source/temporary-only/NoAI restrictions remain as recorded above.

### Next local checks, before export

1. In Object Mode select `rig` in the Outliner; use the top-left mode dropdown
   to enter Pose Mode. Select `forearm_left` (confirm the bone name), press
   **R**, **2**, **0**, **Enter**. The forearm/hand mesh should follow that bone.
   If the result is unclear, report it; do not fix weights by guessing.
2. Immediately press **Ctrl+Z** once to undo this test rotation. Return to
   Object Mode using the same dropdown. Do not insert keyframes or save a
   changed pose. The saved copy can be reopened without saving as recovery.
3. Select `male_player`, open the Shading workspace and inspect material `hero`
   in the Shader Editor (not the Image Editor). Find the image texture feeding
   the Principled BSDF Base Color, possibly through intermediate nodes, and
   report its image filename. Do not reconnect nodes or delete missing images.
4. Keep the unpacked texture originals in place. Packing/remapping happens only
   after determining the used texture; do not guess that the 0x0 image is needed.

Next input needed: whether the arm follows the test pose, and the Base Color
image name. No mesh/texture upload, rerun of the same report, guest launch or
whole-game rebuild is needed for these local Blender checks.


## 6. Local preparation accepted; use the pose exporter next

The user confirmed the forearm mesh follows its bone, the `hero` material directly
uses `man_t256-wariat.png` for Base Color, and then completed the instructions to
pack/save the used texture in the external Blender copy. Do not rerun the same
inspection or request the downloaded mesh/texture as an AI upload. The next
[dedicated single-pose exporter and in-game appearance audition](character-pose-preview.md)
keeps the character separate from players/enemies/sword assets and excludes it
from default staging. It has no animation/rig-controller integration yet.


The corrected pose exporter subsequently succeeded in the user's real Blender
5.3 scene. Local pose export is now confirmed; conversion and the isolated
in-game appearance audition are next, not another rig/report preparation loop.
