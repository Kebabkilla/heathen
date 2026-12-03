# Local character pose preview: Blender to a separate in-game audition

The user confirmed that posing the arm moves the mesh, Base Color uses
`man_t256-wariat.png`, the test rotation was undone, and the working texture was
packed/saved in the external hero copy. Do not repeat those preparation steps.
No third-party mesh/texture file is needed in this conversation or in Git.

This slice exports **one evaluated pose**, not the bones or animation clips. It
uses the rig to orient a temporary appearance export without editing the rig.
The saved Blender armature remains the animation master. It does **not** replace
the player, enemy, accepted split-body poses, collision, attack timings or saves.
The borrowed model, including any derived skins, is **local test-only**; final
models, textures and sounds must be hand-made by the user.

## Current acceptance status

PR #13 was merged with explicit user approval at
`f0ae06bb8ce6baa7af6835f9545083f729a1fc79`. The user then ran the local
conversion/staging/preview workflow and reported that the character looks good.
This accepts the **overall single-pose appearance audition** in their session,
not a new co-op, animation, frame-rate or production-rig acceptance.

The user noticed a small chest protrusion but did not consider it blocking.
Leave it unchanged; the screenshot cannot establish whether the source geometry,
triangulation or shading is responsible. Do not flatten/repaint the character or
alter lighting/collision to hide it. Preserve the accepted external Blender,
pose and runtime bundles; no repeat export or guest test is requested.

The next technical milestone is one short **rig-authored animation** through a
bounded multi-frame exporter and this isolated preview. The current pose exporter
is deliberately single-frame and rejects actions/NLA: do not claim it can export
a clip, ask the user to build a full animation library, or replace the playable
character before that next path is implemented and tested. The scene report had
no clips; the unused separate torch animation remains excluded. Player-two shirt
and enemy variants, sockets and upper/lower animation mapping remain later work.

## 1. Download the one Blender script (can be done before merge)

1. Open [blender_export_character.py on the development branch](https://github.com/Kebabkilla/heathen/blob/arena/bc4e53d6-heathen/tools/blender_export_character.py).
2. Use GitHub's **Download raw file** button and save it as:

   ```text
   C:\game projects\heathen-art\tools\blender_export_character.py
   ```

   Do not accidentally give it a `.txt` extension. No add-on is needed. Do not
   double-click it in Explorer; it must run inside Blender.
3. Keep the downloaded model/textures local: its listing is Free Standard/NoAI.
   This script is deterministic geometry/file conversion, not an AI art service.

## 2. Export the saved neutral pose locally

1. Open your saved copy:

   ```text
   C:\game projects\heathen-art\characters\hero\source\hero_import.blend
   ```

2. In **Layout**, confirm the viewport's top-left dropdown says **Object Mode**.
   With the mouse over the viewport press **Alt+A** to deselect everything.
   Click **male_player** in the Outliner without holding Shift. Select only
   that mesh, not `rig`. Do not apply scale/rotation, join objects or add keyframes.
3. Click **Scripting**. In the **Text Editor**, choose **Text → Open**, then open
   `C:\game projects\heathen-art\tools\blender_export_character.py`.
4. With your mouse over the code, press **Alt+P**, or click **Run Script**.
5. Expected: a popup says **Saved exports/hero-pose-v1**. In File Explorer find:

   ```text
   C:\game projects\heathen-art\characters\hero\exports\hero-pose-v1\pose.json
   C:\game projects\heathen-art\characters\hero\exports\hero-pose-v1\skin.png
   ```

The character must remain unchanged. The source `.blend` is not saved or edited
by the script. `skin.png` is the **original packed PNG bytes**, not a screenshot,
render, AI repaint, resampled image or color-managed reconstruction.

If it fails, **Window → Toggle System Console** shows the error. Send only the
error text, not `pose.json` or `skin.png`: the pose JSON contains actual geometry,
unlike the earlier metadata report. Do not bypass validation by deleting bones
or renaming another file type. Successful exports refuse overwrite; back up the
whole `hero-pose-v1` folder externally before intentionally repeating an export.

### Orientation/scale policy

The script constructs a rigid anatomical basis from the rest landmarks `pelvis`,
`head`, `upper_arm_left` and `upper_arm_right`, including the armature's world
transform. It transforms the evaluated mesh, including its existing unapplied
scale, into **+X forward, +Y left, +Z up**, centers its horizontal bounds and
normalizes the pose to **56 units high with feet at -24 and top at +32**. This is
an explicit temporary visual normalization, **not a change to player collision**
and not a universal production rig scale/retargeting policy. Handedness is
preserved; mirrored mesh transforms reverse triangle winding appropriately.
Anatomical landmark tilt/asymmetry can affect the result: facing/upright direction
still needs the actual appearance audition, not just a passing unit test.

The pilot deliberately supports only one opaque material, one direct Image
Texture Color → Principled Base Color connection and a direct shader → Material
Output connection. It uses the active UV map and flat facet normals, not arbitrary
Blender shader graphs, vector nodes, procedural materials, smooth split normals,
transparency, shape animation or skeletal export. No action/NLA clips are allowed.
The currently empty second Armature modifier is not deleted by the script.

## 3. Convert after the code is available in your checkout

This portion needs the updated Python tools and engine. **PR #13 must first be
reviewed/approved and merged** before using the normal main-branch pull workflow.
These instructions do not ask you to switch Windows Git branches or merge now.
Do not try the new preview command with the older executable.

In your normal build prompt, from the code repository, run this as **one line**:

```bat
python tools\character_preview.py "C:\game projects\heathen-art\characters\hero\exports\hero-pose-v1\pose.json" "C:\game projects\heathen-art\characters\hero\exports\hero-pose-v1\skin.png" --output "C:\game projects\heathen-art\characters\hero\exports\hero-runtime-v1" --author "vinrax" --license "Free Standard; NoAI; temporary local test only; license retained with original download" --source "https://sketchfab.com/3d-models/male-character-ps1-style-78640adbd76b48129e9316259695c742"
```

Retain the actual download license/receipt; this descriptive CLI string is not a
new grant of permission. The converter requires an opaque, non-interlaced 8-bit
RGB/RGBA 128x128 or 256x256 PNG. If the original packed PNG is indexed or uses
transparency, the converter stops: send the error rather than overwriting the
original image. A local copy-conversion step can then be provided if necessary.

Expected: **LOCAL TEST-ONLY CHARACTER BUNDLE** followed by the external
`hero-runtime-v1` folder. It contains the pose/PNG sources, `model.md3`, `skin.tga`
and `receipt.json`. Keep these together externally; do not upload them here or
commit them. MD3 uses 1/64-unit vertex precision; degenerate/collapsed triangles,
invalid UVs/normals, oversized inputs and overwrite attempts are rejected rather
than silently changing the mesh. The texture's source RGB colors are preserved.

## 4. Stage an explicitly test-only main-window runtime

After building the updated code, stage a **new** runtime. Reuse your existing
successfully compiled map; no map/FGD entity edits or rebuild are needed.

```bat
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-hero-v1 --character-preview "C:\game projects\heathen-art\characters\hero\exports\hero-runtime-v1"
```

If your successfully compiled map has another name, use that map's basename in
`--map`. Staging validates receipt hashes **and regenerates both model and skin**
from the retained sources before copying anything. It copies only the MD3/TGA to
`mygame/models/heathen_character_preview/` in the new runtime, never to player or
sword paths. Geometry JSON and source PNG are not copied into the runtime.

The manifest marks `character_preview.test_only: true`, and the runtime root gets
`LOCAL-CHARACTER-TEST-ONLY.txt`. Omitting `--character-preview` excludes this
character even when an external bundle exists. This is an opt-in development
snapshot, **not a release packaging system or redistribution approval**.

## 5. Appearance audition (no guest needed)

1. Open that runtime's **launch-test.cmd** as usual.
2. Stand on reasonably level open floor, with space ahead; look horizontally
   toward where you want the model placed.
3. Open the console and enter:

   ```text
   character_preview
   ```

4. Close the console and walk around the model. It is placed about 96 units ahead
   of the player's position, facing back toward you, on nearby floor. It stays
   there while you move; repeating the command repositions it. Check upright
   orientation, front/back, feet height, texture seams/colors, facet lighting and
   apparent size next to the existing player. Use ordinary level lighting; no
   always-white/fullbright appearance override is applied.
5. Remove it with:

   ```text
   character_preview clear
   ```

This is **one client-only non-solid draw entity**. Other players do not see it;
it cannot block movement, take damage, grant XP, change inventory or be saved.
It is not an enemy/target and does not cast gameplay effects. It clears when the
client state is cleared (disconnect/map transition); renderer restarts re-register
the model instead of retaining a stale renderer handle. If placement is blocked
or there is no nearby level floor it reports that without changing gameplay.

## Acceptance and next milestone

The user's rig-follow test and packed-image save are confirmed. Automated tests
use original synthetic geometry and mock Blender API objects; no actual hero mesh
was received or tested here. The exporter has not yet been run on this real scene.
Source-level builds/renderer validators do not establish Windows/GPU acceptance.

After a successful export and appearance audition, the next milestone is one
short rig-authored animation and a deliberate mapping into the player controller.
Do not make the user author a full animation library before proving that path.
Player-two shirt and enemy variants remain pending local texture/mask design and
per-identity integration. This single-pose model is not falsely advertised as a
finished rig adapter or playable replacement.

### Automated verification for this milestone

- Full suite: **231 tests run, 230 pass, one optional Blender API skip**.
- Standard Ninja build and alternate UI-disabled / variable-FPS / new-game-API
  build pass; no external runtime/project dependencies added.
- New synthetic tests cover anatomical basis/unapplied and mirrored transforms,
  evaluated-mesh cleanup on failure, original packed PNG bytes, external atomic
  export, source preservation and overwrite refusal.
- Converter tests cover MD3 offsets, winding, UVs, normals/bounds, geometry limits,
  quantization collapse, PNG/color retention, receipts and regeneration. Actual
  renderer MD3 header/mesh validators and production preview command functions
  compile/run under ASan+UBSan in the focused test configuration.
- Staging tests prove default exclusion, explicit opt-in, isolated paths, test-only
  marker/manifest and omission of geometry JSON/source PNG from the runtime.
- The existing shader-generator sanitizer and optional GLSL compiler/link tests
  also pass in the full suite. No binary exports or third-party art are committed.

These are automated source/synthetic checks, not execution of this new exporter
inside the user's Blender scene or a live GPU appearance/performance check.

### First real-scene export failure: corrected armature lookup

The first real Blender 5.3 attempt stopped with `Selected mesh needs an armature`
before writing an export. The earlier report already showed `[rig, null]`
Armature modifier targets. Blender's convenience `find_armature()` lookup can
return that final empty target when the rig is not selected; selecting only the
mesh is still correct. Do not delete the empty modifier or change the character.

The exporter now resolves unique, enabled Armature modifier targets explicitly,
ignoring empty/viewport-disabled modifiers and refusing multiple distinct active
rigs. It does not search for an arbitrary object named `rig` or bypass evaluated
geometry. Regression tests reproduce the failed convenience lookup with the
reported targeted-plus-empty stack in both orders, check no scene mutation, and
check ambiguity/disabled/invalid targets. This fixes the observed discovery bug;
a successful real-scene export is still pending.

To avoid reusing Blender's old in-memory text, download the updated script as
`C:\game projects\heathen-art\tools\blender_export_character_v2.py`. Open that
new filename with **Text → Open** in the Text Editor and confirm its header says
`blender_export_character_v2.py` before **Alt+P**. The new code includes
`def resolve_armature(obj):`; the old script did not. The output folder remains
`characters\hero\exports\hero-pose-v1`. No previous export needs deleting for
this particular failure, because execution stopped before output creation.

After this lookup fix: **233 tests run, 232 pass, one optional Blender API skip**,
including the existing sanitizer/optional GLSL checks; standard Ninja and
`git diff --check` pass. No C/runtime behavior changed in this correction.


### User-confirmed real Blender export

After downloading/running the corrected exporter, the user reported success.
This confirms execution on the actual local Blender 5.3 scene after the explicit
modifier-target lookup fix. Keep `exports/hero-pose-v1` unchanged; do not rerun
inspection or ask for another export merely to repeat this confirmation.

The exported geometry/PNG remain local. This is not yet converter validation,
MD3 loading or GPU appearance acceptance. Next is conversion and the isolated
in-game audition from sections 3–5. PR #13 remains an approval checkpoint before
the normal main-branch update/build/staging workflow; export success is not
permission to merge. Full animation/player replacement and derived test skins
remain separate later milestones.


## Next: bounded local rig-animation pilot

The user supplied a closer screenshot and explicitly reaffirmed **do not change
the model**. Keep the chest, geometry, texture and weights unchanged. The
[new animation guide](character-animation-preview.md) uses a separate Blender
copy and three rotation keys, then a dedicated clip-export launcher. The accepted
single-pose workflow remains valid. Multi-frame conversion and preview playback
are a new PR milestone; do not infer their live acceptance from the static test.
