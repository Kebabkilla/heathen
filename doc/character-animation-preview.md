# First rig-animation pilot: a local one-second arm bend

**Keep the model unchanged.** The user accepted the static in-game appearance
and explicitly asked not to change the chest/model after the close-up screenshot.
Do not sculpt, flatten, recolor, replace weights or change lighting to hide it.
This exercise adds three pose keys on a **separate saved copy**, not geometry or
rest-rig edits. The downloaded torch animation remains unused. All third-party
mesh/texture/clip data stays local under the test-only/NoAI policy. Final models,
textures and sounds must be hand-made by the user.

The new code samples one short rig-authored clip, bakes the evaluated deformation
to MD3 frames and plays it on the **same isolated non-solid preview**. It is not
a skeletal player controller, full locomotion library, root-motion system,
retargeter, enemy replacement, socket system or attack/roll timing change.

## A. Save a separate animation copy

1. Open the accepted file:

   ```text
   C:\game projects\heathen-art\characters\hero\source\hero_import.blend
   ```

2. Press **Ctrl+Shift+S** and save beside it as **`hero_arm_test.blend`**.
   Check the Blender title bar now shows that new filename. Keep the original
   and the accepted `hero-pose-v1` / `hero-runtime-v1` folders untouched.
3. Choose **Layout**. If the lower panel is still an Image Editor, use its
   editor-type button at the far left of its header and choose **Timeline**.
   The Timeline provides playback buttons, a current-frame number field, and
   **Start/End** fields. Header placement can differ in a customized layout.
4. Set **Start = 1** and **End = 24**. In **Output Properties** (printer icon on
   the right), set **Frame Rate = 24 fps**. If a custom FPS Base is shown, use 1.
   The scene report already used 24 FPS; do not change it if already correct.
5. Leave automatic keying (the Timeline's record-circle toggle) **off**. We will
   explicitly insert only the keys we need.

## B. Create just three rotation keys

A keyframe stores a bone's pose at a particular time. Blender fills the motion
between keys. Changing a pose is not editing the mesh or the armature's rest pose.

### Frame 1: unchanged arm

1. Click the Timeline's **current-frame number**, type **1**, and press Enter.
   This is not the Start or End field.
2. Select **rig** in the Outliner. In the viewport's top-left mode dropdown,
   choose **Pose Mode**.
3. With your mouse over the viewport, press **Alt+A** to deselect bones. Click
   the same forearm bone you successfully tested before (`forearm_left`).
   Confirm only that bone is highlighted; do not select the mesh in this mode.
4. With the mouse over the viewport press **K**, then choose **Rotation** in
   the keying-set menu. This explicitly inserts rotation keys for the selected
   bone. Under Blender's default keymap, K opens this menu; I can insert the
   current/default keying set directly, so this guide deliberately uses K.
   Menu alternative: right-click the selected bone in the viewport and choose
   **Insert Keyframe with Keying Set…**,
   then **Rotation**. If your labels/keymap differ, stop and report what appears.
5. With the mouse still over the viewport, press **Ctrl+C** to copy this neutral
   pose to Blender's pose buffer. Keep the same bone selected for this exercise.

**Expected:** a key marker at frame 1. The mesh has not moved. An action may be
created automatically on the rig; no manual action/NLA setup is needed.

### Frame 13: bend the arm slightly

1. Click the Timeline's current-frame number, enter **13**, and press Enter.
2. Put the mouse over the viewport. Press **R**, type **20**, then press Enter.
   This repeats the small rotation test that already moved the mesh correctly.
   It is a diagnostic bend, not a finished combat animation. If the direction
   looks awkward, that is not a rig failure; do not edit the rest pose to fix it.
3. Press **K → Rotation** to record that pose.

**Expected:** another key marker at frame 13, and the forearm/hand visibly move.
If you accidentally rotate the wrong thing, undo the key insertion and rotation
with **Ctrl+Z**, return to the correct frame/bone, and retry before continuing.

### Frame 25: return to the exact first pose

1. Enter **25** in the current-frame field. This is allowed even though playback
   End is 24. Do **not** change End to 25.
2. Put the mouse over the viewport and press **Ctrl+V** to paste the neutral pose
   copied at frame 1. This avoids assuming that clearing rotations matches the
   imported character's original pose.
3. Press **K → Rotation** again.
4. Return to frame **1**. With the mouse over the viewport or Timeline, press
   **Space** to play, then Space again to stop.

**Expected:** the arm bends and returns in a repeating one-second loop. The body
and feet stay still. Frame 25 supplies the closure key; only frames 1–24 will be
exported, so the duplicate endpoint is not played twice.

If nothing moves, stop here: confirm keys exist at 1/13/25 rather than importing
other animations or changing weights. Report the symptom. If you get lost,
reopen `hero_import.blend` without saving over it and make a fresh animation copy.

Return to frame **1**, select **Object Mode**, then **Ctrl+S** to save
`hero_arm_test.blend`. Do not save over `hero_import.blend`.

## C. Download the two updated local scripts

This can be done **before the new PR is merged**. No game update is needed just
to author and export locally. Use GitHub's **Download raw file** for each:

- [blender_export_character.py](https://github.com/Kebabkilla/heathen/blob/arena/bc4e53d6-heathen/tools/blender_export_character.py)
- [blender_export_character_clip.py](https://github.com/Kebabkilla/heathen/blob/arena/bc4e53d6-heathen/tools/blender_export_character_clip.py)

Save both under these **exact filenames** beside one another:

```text
C:\game projects\heathen-art\tools\blender_export_character.py
C:\game projects\heathen-art\tools\blender_export_character_clip.py
```

The `v2` script used for the successful static export may remain as a backup, but
it is not the new helper. The clip launcher loads the updated helper directly
from disk, avoiding Blender's old in-memory Text code. No exporter add-on or
Python package installation is needed.

## D. Export the clip, without touching the accepted pose export

1. With `hero_arm_test.blend` open, confirm **Object Mode**, Start 1 / End 24 and
   24 FPS. Deselect all objects with **Alt+A** over the viewport, then click only
   **male_player** in the Outliner without Shift. Do not select the rig.
2. Click **Scripting**. In the Text Editor choose **Text → Open** and open
   **`blender_export_character_clip.py`** from the external tools folder.
   Use the downloaded file, not an unnamed pasted Text.
3. Put the mouse over that code and press **Alt+P**.
4. Expected: **Saved exports/hero-clip-v1**, containing:

   ```text
   C:\game projects\heathen-art\characters\hero\exports\hero-clip-v1\clip.json
   C:\game projects\heathen-art\characters\hero\exports\hero-clip-v1\skin.png
   ```

The script temporarily samples the Timeline and restores the original frame and
subframe, including on failure. It never inserts/deletes keys, changes modifiers,
changes geometry or saves the `.blend`. It uses the same packed PNG bytes as the
accepted pose workflow. Do not upload the geometry JSON, PNG or packed `.blend`
into this conversation. Send success or error text only. **Window → Toggle System
Console** shows a traceback if needed. A successful export refuses overwrite;
back up the whole clip folder externally before intentionally re-exporting.

### Export contract and limitations

- 2–48 frames inclusive, exactly 24 FPS / FPS Base 1, one active rig action and
  no NLA tracks. The first frame must be the neutral reference pose.
- Scale/origin/anatomical basis are locked to that first reference frame. Later
  samples are not individually resized/recentered, so movement is not erased or
  converted into artificial whole-body bouncing. Root displacement, if authored,
  is simply baked into vertices; the game player/controller is never moved.
- First-frame triangle diagonals are retained across the clip without editing
  Blender's mesh. Changes in actual evaluated vertex/loop topology, UV order or
  texture are rejected. Ordinary armature deformation remains supported.
- Opaque single-atlas/direct-material restrictions remain those of the accepted
  pose pilot. There is no new material/normal/palette overhaul. Static exports
  stay backwards compatible; existing accepted receipts still validate.
- Converter checks include finite bounded geometry, 1/64-unit precision collapse,
  frame count, fixed UVs/corner order, split-vertex limits and actual vertex motion.
  A keyframed action with no visible deformation is rejected, not called a success.
- This is vertex-baked rig-authored animation, **not runtime skeletal animation**.
  The editable rig/keys remain in the external `.blend` for later work.

## E. Convert and stage after the next approved merge

The new multi-frame converter and play/pause/rewind command changes are **not in
PR #13**. They require the new PR's approval/merge before the normal main-branch
pull/build workflow. Do not merge/switch branches just to follow the authoring
steps above, and do not run these commands with the older single-pose converter.

In your usual Windows build Command Prompt, after that approved update/build:

```bat
cd /d "C:\game projects\heathen"
set "HERO=C:\game projects\heathen-art\characters\hero\exports"
```

Paste this conversion as **one line**:

```bat
python tools\character_preview.py "%HERO%\hero-clip-v1\clip.json" "%HERO%\hero-clip-v1\skin.png" --output "%HERO%\hero-clip-runtime-v1" --author "vinrax" --license "Free Standard; NoAI; temporary local test only; license retained with original download; local test pose keys" --source "https://sketchfab.com/3d-models/male-character-ps1-style-78640adbd76b48129e9316259695c742"
```

The bundle retains the input clip under the internal source filename `pose.json`
for receipt compatibility. This is expected; schema 2 identifies its frames.
Retain the original download license locally. Do not overwrite the accepted
`hero-runtime-v1` static bundle or distribute a temporary test runtime as a release.

```bat
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-hero-clip-v1 --character-preview "%HERO%\hero-clip-runtime-v1"
start "" "C:\game projects\heathen\build-runtime-hero-clip-v1\launch-test.cmd"
```

Use the existing successfully compiled map; no new map entities or map rebuild
are needed. Default staging still excludes all character preview art. Explicit
staging validates/regenerates the clip and copies only MD3/TGA, with a test-only
marker/manifest. It does not add the source geometry JSON/PNG to the runtime.

## F. In-game playback acceptance (main window only)

Stand on open level floor and use:

```text
character_preview
```

The placed non-solid preview automatically loops its loaded frames at 24 FPS.
The frame count comes from the registered alias model, not a user-supplied count
or guessed placeholder layout. Existing single-pose bundles remain stationary.

```text
character_preview pause
character_preview play
character_preview rewind
character_preview clear
```

Pause holds the interpolated pose; play resumes without resetting it. Rewind
pauses at the first pose; play starts it again. Clear removes it. Model handles
are re-registered after renderer restarts, and client-state clearing removes the
preview and playback state. There are no saved settings or new server messages.

Acceptance target: the arm bends and returns without the whole model resizing,
turning, drifting or changing texture; pause/play/rewind behave as described.
This is not a movement, combat, guest or packet-loss retest. No playable character
or enemy replacement occurs. Keep the chest geometry unchanged regardless of the
close-up; only report newly observed animation/export issues.

## Verification boundary

Automated coverage uses original synthetic geometry and mocked Blender scene
operations, including restoration on evaluation/topology/size failures. The real
static scene export and static Windows appearance were accepted previously; this
new clip exporter and actual animation/GPU playback are **not yet user-verified**.
Real renderer MD3 validators, alias-frame queries and client playback functions
are exercised by compiled C tests; passing them does not prove an authored clip
looks correct. The next real input is the local arm-loop/export result, not an
upload of third-party art or an invented animation-library requirement.

### Current automated results

- **241 tests run: 240 pass, one optional Blender API skip.**
- Standard and alternate UI-disabled / variable-FPS / new-game-API Ninja builds
  pass; `git diff --check` is clean.
- Production renderer MD3 header/mesh validators, the alias-frame query and the
  client preview/playback command harness pass ASan+UBSan. Existing shader-source
  sanitizer and optional GLSL compile/link tests also pass in the full suite.
- New synthetic tests cover fixed normalization under moving bounds, cross-frame
  vertex correspondence, immutable UV/topology rules, retained triangulation,
  packed PNG bytes, frame/subframe restoration on success/failure, overwrite
  refusal, old static-bundle compatibility and explicit clip staging.
- No generated model, texture, animation, binary or new project dependency is
  committed. No real-scene clip-export or GPU playback acceptance is inferred.


## User acceptance and priority handoff

PR #14 merged with explicit approval at
`851a123270329e50b4f97a59b804f801777e051d`. The user confirmed the local arm
animation/export, then the in-game clip playback and controls: “everything is
absolutely fine.” This accepts the isolated preview milestone, not full playable
character/guest/network acceptance. Keep the borrowed mesh/chest unchanged and
pause character expansion. Next: [finish the supplied sunny/stormy skies](sunny-stormy-sky.md),
then original brown-earth ground textures and exterior mapping.
