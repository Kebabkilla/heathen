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

Send these small items first; **no ZIP is required**:

- The `.character-report.json` file, or open it in Notepad and paste its text.
- The original download/product URL, creator name, and license/README text.
  If this is your own model, say so and distinguish any third-party animation
  or texture sources. “Free download” alone does not establish modification or
  redistribution rights.
- The main base-color texture PNG, if you can attach it separately, and a front
  screenshot showing the T-shirt. Keep a copy in the external `textures` folder;
  do not convert/repaint the only original. If image files are packed only in
  the `.blend`, report that first rather than unpacking over existing files.
- Optionally a screenshot of the **Outliner** and **Dope Sheet → Action Editor**,
  showing whether Idle/Walk/Run/Attack animations already exist.

If attachments do not arrive, paste the report and license text first. That is
enough to choose the next export step; I will not claim to have received the
mesh itself. Keep the large editable `.blend` in your external art workspace,
not this source-code Git branch or a disposable `build-runtime-*` folder.

## 4. How player two, an enemy and the rig will be handled

**Player two's T-shirt:** create a separate skin/atlas copy using the actual
shirt UV/material region, not a global hue swap that recolors skin, hair and
weapons. Assign skins independently per player so co-op identities stay distinct.
The exact alternate shirt color is still your choice. No recolor has been made
without seeing the atlas/mask.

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
