# Diagnose the crate import and place scalable props

The user reports `Expected finite numeric vector within model limits` from
`import_crate.py`. This message alone cannot establish whether a position,
normal or UV is invalid. The actual exchange file has not been supplied/read in
the agent workspace, but the user supplied the local audit output (see below). Do not assume UV layout, change the texture, or request a
new Blender export before collecting the failing field.

## Read-only audit, without another bake/export

Save `tools/audit_crate_mesh.py` from the working PR's GitHub **Download raw file**
button as:

```text
C:\game projects\heathen-art\tools\audit_crate_mesh.py
```

Then run in the existing Windows prompt as **one line**:

```bat
python "C:\game projects\heathen-art\tools\audit_crate_mesh.py" "C:\game projects\heathen-art\models\crate1\crate1.mesh.json"
```

Paste the console output, not the full mesh or texture. The standalone stdlib
script reads at most 2 MiB, prints triangle count, per-axis field ranges and the
first eight invalid field reports. It writes nothing and needs no engine build,
Blender restart, package install or PR merge. It is a field-range audit, not a
substitute for the importer's full shape/degeneracy/texture checks.

The updated importer also labels vector errors with triangle index, corner
index, field name and rejected value. Position and normal limits remain unchanged. The audit-confirmed repeat-UV
follow-up accepts crate UVs within +/-8, preserving signed tile offsets in MD2
texcoords and GL commands; sword atlas imports remain restricted to 0..1. There
is no automatic per-corner modulo/clamp, rescaling, remapping or error suppression.
Out-of-range UVs may reflect an intentionally repeated material, a small
floating-point border error, or a genuine unwrap problem; determine which from
the actual values before deciding a correction. The user's observed offsets are real repeated tiles, not floating-point edge noise.

## Placeable game object, not a brush texture

The crate is a **point entity**, `misc_heathen_crate`. It can be placed and
repeated around the map. It has a fixed asset path and static, non-breakable
solid collision, not arbitrary models or destructible gameplay.

`game.fgd` now declares the model for a textured TrenchBroom preview, including
its uniform scale expression. Syntax follows the editor's own Quake2.fgd and
manual, but actual model loading/display remains a local editor check:

- https://github.com/TrenchBroom/TrenchBroom/blob/master/app/TrenchBroom/resources/games/Quake2/Quake2.fgd
- https://github.com/TrenchBroom/TrenchBroom/blob/master/app/TrenchBroom/resources/documentation/manual/index.md

The validated registry remains `mygame/models/imported/crate_v1`. After a
**successful** import, publish its two generated files to the checkout's normal
asset path so the editor can resolve the preview:

```bat
cd /d "C:\game projects\heathen"
if not exist "mygame\models\heathen_crate" mkdir "mygame\models\heathen_crate"
copy /Y "mygame\models\imported\crate_v1\model.md2" "mygame\models\heathen_crate\model.md2"
copy /Y "mygame\models\imported\crate_v1\skin.tga" "mygame\models\heathen_crate\skin.tga"
```

This editor folder is ignored/regenerable; don't edit the model or skin there.
Normal runtime staging still validates/regenerates from the retained registry,
not from these loose editor preview copies. For the existing manual runtime
update, use the model/skin copies in [crate import](crate-import.md).

Save the map and restart TrenchBroom to reload `game.fgd`/assets if needed.
Use the existing Heathen game setup pointing at `C:\game projects\heathen` and
its `mygame` search path. Search **misc_heathen_crate** in the Entity Browser and
drag it into the map. If a proxy box remains, check the active FGD and those two
asset paths; do not re-bake or re-unwrap just to repair an editor search path.

Select a placed crate and use **Ctrl+D** to duplicate, then move the duplicate
with the move tool's handles. Repeat for scattered placements. **Ctrl+Z** undoes
an accidental duplicate/move. Keep player starts and passages clear. These are
explicit placements; the editor does not auto-scatter or randomize them.

## Uniform scale with matched collision

The export's base cube remains 32 units with bottom-center origin. Set the
entity property **crate_scale** to one of:

| Value | Side length |
| --- | --- |
| 0.5 | 16 units |
| 1 | 32 units |
| 1.5 | 48 units |
| 2 | 64 units |
| 2.5 | 80 units |
| 3 | 96 units |
| 3.5 | 112 units |
| 4 | 128 units |

This is uniform entity scaling, not non-uniform mesh stretching with the brush
resize tool. The textured editor model scales; a missing-model fallback proxy
may retain its base 32-unit box. Keep the bottom at the floor's top Z; scale
grows upward without moving the bottom-center origin. Use angle 0/90/180/270
for tight stacks and exact axis-aligned cube collision. Other yaw angles get
a conservative enclosing box, so their collision corners are larger than art.
Pitch/roll are not supported.

Server spawn clamps scale to 0.5..4 and rounds to half steps. Missing, negative
or nonfinite scale uses 1. These steps keep right-angle bounds representable in
the existing packed collider. Rotated extents round outward to the same box
coordinate quantum. The network's existing model-scale extension carries the
matching visual scale; no movement prediction rules are changed. Legacy
non-extended sessions fall back to scale 1 for both model and collider.

Save/load restores the visual extension from the existing saved collider height
before relinking crates. No save schema changes, new persistent edict fields or
inventory migration. Existing unscaled saved crates restore as scale 1. Other
entity classes are not touched.

After the update is approved/merged, pull/build, then replace both engine
executable and **game DLL**, copy the valid crate model/skin, recompile the edited
map (with --daylight for the accepted light preset), and copy the successful BSP
using the exact commands in the crate guide. No new runtime or character edits.
The game DLL is essential for scale/collider support; merely changing an FGD
only changes editor UI, not runtime behavior.

## Verification boundaries

Tests cover field diagnostics/read-only audit, production spawn scale/clamp/
rounding/yaw bounds/legacy fallback, production save codecs for all supported
scales and both game ABIs, restore hook ordering before link, fixed-path registry
conversion/staging and editor-definition wiring. These do not establish the
cause of the user's actual failed mesh, TrenchBroom model-display acceptance,
network loss behavior or live Windows collision acceptance. First get the audit
output, correct only its demonstrated cause, then place/test a few sizes before
scattering many. Ground remains the next art task after one working crate.


## Confirmed audit result: repeated UVs

Image 158 reports 12 triangles; positions -16..16 XY, 0..32 Z; normal ranges
-1..1; UV U approximately -0.984..1.984, V approximately -1.971..1.987.
The old audit reports 18 UV failures against its former 0..1-only limit.
These are substantial multi-tile offsets. The screenshot's source Image Texture
uses Repeat and the renderer already uses GL_REPEAT for IT_SKIN textures.
Support the existing mapping rather than demanding a new unwrap or painting.

The crate converter now allows bounded repeat UVs (+/-8); MD2 ST coordinates
remain signed, including negative values, and tile offsets survive the command
stream. Never modulo each corner independently: that collapses spanning edges.
Existing fully 0..1 atlas sources retain the previous byte-for-byte encoding,
so their registered outputs remain regenerable. This is crate-only opt-in;
shared encoder default/sword validation stays unchanged. PNGs/normals/positions
still undergo all existing validation. No image/source writes or UV corrections.

After PR #25 approval/merge, pull and build in the normal Windows build prompt,
then rerun the **same** import command using the current mesh JSON and baked
PNG. The previous rejection occurred before registry publication, so no existing
successful import is assumed and no cleanup/re-export is requested. If it now
reports an existing registry, stop rather than selectively replacing files.
On success, follow the editor asset-copy and placement steps above. No further
audit download is required to retry the import.

A successful numeric import does not prove the baked image contains the intended
color for every repeated face. Inspect all six sides in TrenchBroom/in-game.
If one differs, diagnose that bake/UV interaction before changing the mapping.
The Windows import, texture appearance and scaled TrenchBroom preview are now
confirmed by the user. Runtime scaling/collision were subsequently accepted
after enabling the host extension switch (see acceptance below).


## Runtime scale requires the host extension switch

The user's next screenshots confirmed correct textures and editor scale but a
base-size runtime crate. The host configuration omitted `g_protocol_extensions`,
whose engine/game default is deliberately 0. That selects the legacy fallback
above: both model and collider become scale 1. Protocol 36 alone does not prove
that the game extensions are enabled.

`mygame/heathen-test.cfg` now sets `g_protocol_extensions 1` before `map`.
The isolated runtime stager copies that setting and preserves it when selecting
another map. The generic game default and legacy fallback are unchanged; the
join config needs no server switch. Extended hosts require the supplied modern
Q2PRO client rather than legacy clients.

### Existing Windows runtime: no reimport or map rebuild

1. Fully quit the game (the switch is latched at game initialization).
2. Open the **runtime** host config, not the repository copy:
   `C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\heathen-test.cfg`.
3. Add `set g_protocol_extensions 1` near the top, before the existing `map`
   line, and save. If the setting already exists, change it instead. Preserve
   the existing `map tpp_sandbox` and all other settings. Do not copy the stock
   host config wholesale: its default map is `tpp_test`.
4. Relaunch the existing `launch-advanced-sky.cmd`. During server startup the
   console should print `Game supports Q2PRO protocol extensions.`. A protocol
   number without that message is not sufficient.
5. Start from the newly spawned map, not an old save made with fallback-size
   crates. Compare the two authored sizes and walk/jump onto them. Old saves
   correctly retain the collider size they saved; they cannot recover a map's
   intended larger scale from an already saved scale-1 collider.

No changes to the JSON, baked PNG, model, BSP, placement, character or sky are
needed for this correction. Setting the cvar in a live console without quitting
and restarting does not reinitialize game feature negotiation.

Regression coverage checks host-command order, selected-map staging, the actual
production feature gate with support/enabled combinations, and the production
crate helper through entity packet packing. Earlier save/collision tests remain
in place. These headless tests do not replace live Windows visual/collision
acceptance or claim a full client/server network session was exercised.


## Windows acceptance

After adding `set g_protocol_extensions 1` to the existing runtime host config
and relaunching, the user confirmed: "Scaled properly, collisions are ok,
texture is ok" (screenshot 165). Runtime model scale, collision and texture
appearance are accepted. The screenshot shows the small and large crates
together. No art reimport or map rebuild was needed for the extension correction.
This confirms the reported local runtime issue is resolved; it does not claim
new remote co-op or save/load acceptance. The next planned art task is the
seamless, less repetitive brown-earth ground. The mirrored-looking sky report
remains noted separately; no sky or character changes were made here.

## Diagonal static collision follow-up

For rotated crates without the oversized axis-aligned entity-box corners, see
[Compiled diagonal prop collision](diagonal-prop-collision.md). The new mode is
explicitly opt-in and requires a map rebuild plus updated game DLL; the accepted
crate art/scale and ordinary mode-0 behavior remain unchanged.
