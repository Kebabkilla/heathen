# Custom models: Blender masters, licensed imports, and an engine-tested export

## Recommendation

Yes, pre-made models can be used **when their license permits the intended use
and redistribution**. Blender is the recommended authoring/cleanup/rigging tool.
Keep an editable master rig there; the game-ready format is an export, not your
only copy of the model. The user reports Blender **5.3** and has now selected a local PS1-style hero
candidate. Follow [the safe hero handoff](hero-character-import.md) for its
non-destructive rig/material/animation report. The source is now identified as vinrax's Sketchfab model (Free Standard, NoAI),
**temporary local testing only**. Final models, textures and sounds must be
hand-made by the user. Keep the downloaded art out of Git and AI uploads; the
local metadata report has been received: 953 base triangles, 32 bones, no clips.
The user confirmed arm deformation, the Base Color image and packing/save.
The user has now accepted the overall isolated in-game single-pose appearance,
with a nonblocking chest protrusion left unchanged. Animation integration remains
unverified; the single-pose exporter does not export clips. That exact
release and third-party exporter compatibility have not been verified here.
Start with [the complete-beginner sword exercise](blender-first-sword.md): exact
keys, mouse actions, expected results, undo/recovery and saving the editable file.
No exporter installation is needed for that lesson.

Do not spend weeks making every animation before proving the pipeline. First
bring one licensed mesh through scale/orientation/UV/lighting checks, then one
short animation. This need not block continued game-DLL development.

## What this checkout actually loads

Checked against `src/refresh/models.c`, `src/refresh/mesh.c`, `meson_options.txt`
and upstream `doc/client.asciidoc` in this repository:

| Asset format | Current engine situation | Practical meaning |
| --- | --- | --- |
| MD2 | Existing direct alias-model loader | Fastest compatibility experiment; baked vertex poses, not a runtime bone rig |
| MD3 | Direct loader when `md3` is enabled; defaults enabled in Meson | Also vertex-frame animation; better position precision than MD2, not automatic skeletal layering |
| MD5 mesh + animation | Skeletal **replacement** path when `md5` is enabled; defaults enabled | Real skeletal data exists, but tied to a successfully loaded base MD2/MD3 and frame-driven renderer |
| Blender `.blend`, FBX, OBJ, glTF/GLB | Not direct model formats in `R_RegisterModel` | Authoring/interchange inputs; need a verified conversion/export pipeline or new engine support |

Do **not** rename an FBX/GLB to `.md2`: that doesn't convert anything. The loader
inspects file magic. Although genuine MD3 data can be used under an MD2 filename
in upstream replacement workflows, that is not a generic conversion method.

The MD5 path constructs `md5/<basename>.md5mesh` and `.md5anim` beside the base
model and requires both files. It gets skin names and culling bounds from the
base MD2/MD3. Renderer controls include `gl_md5_load`, `gl_md5_use` and
`gl_md5_distance`; inspect the actual build's options rather than assuming an
old/custom build has every default enabled. A complete MD5 import therefore
needs correctly matched base geometry/bounds/skins/frame mapping, not just a
standalone skeletal mesh copied into a folder.

MD5 skeleton rendering currently interpolates whole precomputed skeleton frames
using entity frame/oldframe/backlerp. That is **not yet** Heathen's production
animation controller with upper/lower bone masks, attacks over locomotion,
weapon sockets, animation events or root-motion policy. Existing support is a
useful foundation to evaluate, not a claim that all those systems already work.

### Short-term vs long-term

- **Short-term import proof:** a separate static prop/weapon-sized test mesh in
  MD2 or MD3 is the smallest way to check exporter orientation, size, UVs,
  normals and textures. No character retargeting or final weapon socket needed
  merely to test whether it renders.
- **Character proof:** one full-body humanoid in an idle pose, followed by one
  short idle/walk animation. Use a separate registered test identity/path, not
  the generated player's reserved path. An explicit test-only [single-pose audition](character-pose-preview.md)
  now provides isolated MD3/TGA staging and a client-only non-solid draw entity.
  It does not replace the player or implement animation layering.
- **Long-term character route:** retain a unified Blender armature and evaluate
  the existing MD5 foundation for a proper layered skeletal controller. Choose
  the final export contract after a small real-asset experiment. MD2 is not a
  requirement for final character art, and MD5 is not a completed layered pipeline.

The accepted split preview uses generated upper/lower meshes and a four-bank
frame layout authored specifically for the placeholder. It cannot automatically
split or correctly animate an arbitrary downloaded humanoid. Keep that adapter
intact while developing the production rig path.

## Before downloading or importing a pre-made model

Obtain all of these together:

1. Source/product URL and author's name.
2. License text, attribution requirements, and any receipt needed for a paid
   license. "Free download" alone is not permission to redistribute a model.
3. Mesh, textures and any separate material/animation licenses.
4. Native/source file if available, plus interchange exports and rig details.
5. Animation list, bone hierarchy, vertex/triangle counts and texture sizes.

CC0 assets are a simple starting point. Clearly licensed CC-BY assets may also
work with correct attribution; other licenses need review for the actual game
and distribution. Don't assume the engine's GPL automatically licenses imported
art or forces every independently authored art file to have the same license.
No ripped Heretic II/Quake II assets, unknown-license mod packs, or unreviewed
retail textures/animations should enter this standalone project.

An asset advertised as "game ready" for another engine may still need skeleton
retargeting, texture baking, scale changes, material cleanup and animation export.
Inspect add-on scripts before installing them; exporter support is specific to
Blender versions. We have not selected or tested an MD2/MD3/MD5 add-on, so no
one-click exporter instructions or version compatibility are promised here.

## Beginner-friendly Blender plan

All future modeling lessons should follow the texture-guide style: assume no
modeling experience, define unfamiliar words, give exact keys/menu actions,
explain what should appear and show how to undo a mistake. Do not substitute
"just rig/UV/export it" for instructions. The overview below describes the larger
plan; [the first sword lesson](blender-first-sword.md) is the hands-on starting point.
The full sword follow-up now supplies our own static exporter script, without
an add-on. Blender 5.3 UI/API compatibility is not yet live-verified; other model
formats/add-ons still require their own compatibility checks.

### 1. Keep source art separate and backed up

A suggested **external art workspace**, not a current importer convention:

```text
C:\game projects\heathen-art\
    characters\warrior_pilot\
        source\warrior.blend
        textures\body.png
        exports\
        provenance.txt
```

In `provenance.txt`, record author, source URL, license and modifications. Keep
backups/versioned art storage; a `.blend` under an ignored throwaway build folder
is not a backup. Don't commit binary exports, large downloads or `.blend` files
to this code branch under the current source-only policy. An art-storage policy
can be chosen separately if binary source assets need shared versioning.

### 2. Make or clean up one simple mesh

For an original character, start with a low-poly humanoid blockout, not high-poly
sculpting. For an import, inspect its silhouette and simplify only as needed.
A **rough art target**, not an engine limit: about 500–1,500 triangles for a first
body and one 128x128 or 256x256 base-color atlas. Adjust once tested; don't destroy
a good silhouette just to hit an arbitrary number.

Prefer one simple base-color material for the pilot. Bake any procedural/PBR
material down to a texture the selected runtime path can use; Blender material
nodes do not transfer as executable game shaders. Keep the editable material
sources. Use chunky color regions/nearest filtering for the intended late-1990s
look, not a compulsory new palette or modern PBR overhaul.

### 3. Establish axes, scale and pivot before rigging

The export must match the game, not merely look upright in Blender:

- Runtime Z is up; yaw-zero forward is +X and +Y is left.
- The current player collision box is 32 wide/deep and 56 high when standing.
  This is a **collision reference**, not a rule that mesh bounds must be identical.
- Existing placeholder feet are at local Z=-24, top at +32, with player origin
  between them. A Blender master can use feet at Z=0 if export applies an
  intentional, tested offset. Do not guess a compensation by moving game collision.
- Blender scene units/exporter scale can differ. Verify an exported reference
  object and a facing marker; do not assume one meter or one Blender unit maps
  correctly without checking the selected exporter.

Check object transforms and normals before skinning. Apply/resolve transforms
carefully on a copy **before** rigging; blindly applying transforms to an already
animated armature can break the bind pose. Preserve the original imported file.

### 4. UV unwrap and paint one atlas

UVs tell the game which texture pixels go on which triangles. Start with a small
base-color atlas and inspect it with a checker texture before painting details.
Check seams, mirrored writing/details and texture-path case. Choose flat/smooth
normals deliberately; incorrect or missing normals change lighting, not just
appearance in Blender. Avoid baking strong one-direction lighting into every
surface when the game will light the mesh again.

### 5. Keep a reusable armature, even if a pilot export bakes frames

For a humanoid, keep a clear hierarchy around root/pelvis, legs, spine/chest,
head, arms and hands. Reserve a documented weapon attachment bone/point on the
master rig; actual engine socket support remains implementation work.
Independent aim/body/legs should eventually be handled with a deliberate bone
mask/controller, not by destroying the master into disconnected body pieces.
The temporary MD2 split adapter does not dictate the final model structure.

Make **only one short test clip first**. Once export/playback and frame mapping
are proven, expand to idle, forward/back/strafe locomotion, crouch/jump, one
attack and block. Retargeted pre-made animations still need foot placement,
root motion and weapon-contact review. The present game never derives damage
from a client animation: authoritative windup/active/recovery remains in the DLL.

### 6. Export a disposable pilot and validate it separately

The first pipeline acceptance should check:

- File loads in the actual engine/build, not only in another model viewer.
- Correct size, +X facing, Z-up, pivot/feet and texture paths.
- Correct lighting/normals and no disappearing/culling geometry.
- One short animation plays in the intended order without topology changes.
- Source/license/texture files can be located and the export reproduced.

MD2 export bakes positions per frame into a compact quantized format; that can
introduce visible wobble. MD3 also bakes vertex animation but stores positions
with finer fixed precision. Neither keeps the Blender bone rig as runtime bones.
MD5 retains skeletal data but has the replacement and animation-controller
constraints described above. Do not animate the entire game before validating
which trade-off is acceptable.

## Current staging warning

`tools/stage_runtime.py` deliberately stages generated original placeholders,
explicit runtime configs, validated map files, registered textures/skies and one
validated static sword pilot (or an original fallback). It is **not** a recursive
arbitrary-model importer. Merely dropping a model into
`mygame/models` does not mean a fresh snapshot will include or spawn it.

Do not manually overwrite `players/male/tris.md2` or the `heathen_preview` meshes.
The current split adapter identifies the reserved placeholder path/handle, not
an arbitrary mesh's actual geometry. Overwriting it can combine a custom full
model with unrelated generated upper/legs and mislead testing.

The sword pilot provides a validated isolated path, explicit staging/provenance,
a server-owned test prop and FGD documentation. No user-authored custom model has yet been imported/visually accepted here.
The repository now supplies its own static Blender JSON exporter and bounded
MD2/TGA converter for the isolated sword preview. This does not establish a
humanoid, animated-model or general third-party-asset pipeline.

## What to provide for the first real import

- A model link or the actual model/source/texture files and license.
- Blender 5.3 is already reported; verify add-on compatibility with the actual
  installed version before giving exporter-specific steps.
- Whether the first asset should be a **static sword/prop** or a **humanoid**.

The safest first character candidate is a simple, clearly licensed low-poly
humanoid with a conventional rig and one texture, not a huge multi-material
character with a proprietary animation controller. If no asset is chosen, we
can keep coding gameplay with the accepted placeholders; final art is not a
prerequisite for game-DLL work.

## Implemented first art pilot

The [full beginner sword lesson](blender-sword-to-game.md) continues through UVs,
painting/saving an opaque 128-square atlas, running `blender_export_sword.py`,
converting/registering with `static_model.py`, explicit staging and the server
`swordpreview` command. No external Blender exporter add-on is needed for this
static path. Runtime outputs are ignored/regenerable; sources stay in an external
art workspace. This deliberately does not replace the current player model or
implement a held weapon, inventory item, skeletal rig or animation controller.

## Follow-up: select and hold the imported sword

The separate [equipment milestone](sword-equipment.md) now adds per-player menu
selection, a temporary right-hand attachment and primary-attack timed training
swings. This extends the static import/preview path without replacing its assets
or requiring a new export. The user reports their sword imported in-game; live
held-weapon fit and new primary routing still need their own focused check.
This is not final skeletal hand animation, mesh-driven damage or a first-person
viewmodel. Existing standalone previews remain available.


## First rig-authored animation experiment

A [bounded local animation pilot](character-animation-preview.md) now samples
2–48 frames at 24 FPS from one active Blender rig action, using one fixed export
basis/scale/origin and stable reference triangulation. It restores the scene's
frame/subframe, preserves original packed PNG bytes, and validates/stages a
multi-frame MD3 only through explicit test-only opt-in. The local non-solid
preview can play, pause and rewind using the renderer's actual alias-frame count.
This proves a vertex-baked path once visually accepted, not runtime bone masks,
retargeting, player animation integration or weapon sockets. The user explicitly
prohibits changing the test model after the chest close-up; no such edit is made.
