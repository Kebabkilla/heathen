# Sandbox: separate surface anti-repetition and authored encounters

## What this checkpoint does

The shared engine/game code already contains sky, melee, inventory and storage;
their visible behavior depends on the runtime, configuration, available art and
map entities. The user's pasted `tpp_sandbox` contains `imported/dirt_2`, an
`imported/masonry_dark_v1` floor, mossy/brick walls and crate entities. The
pasted version had no authored sentinel or storage; later screenshots show the
user adding a guard and trigger. Their current saved file has not been inspected.
Its earlier worldspawn says `sky heathen_cloud_study`; local sky-slot names can
be reversed, so the name alone does not identify the actual artwork. Do not
silently replace the map's sky, lighting, geometry or materials. The pasted map
is not added to this repository and no local Windows map has been edited.

A separate, **default-off** renderer preview supports a whitespace-separated
list of exact BSP material names on opaque static world surfaces of any
orientation, including walls, floors and ceilings. No renderer/prediction or
server/game authority changes are needed for placing an encounter. The existing
accepted dirt path and its `.75` scale and `.12` macro remain unchanged: when a
face qualifies for both, the existing ground path wins.

The new preview uses four offset samples blended smoothly in the face's existing
texture coordinates, preserving its editor scale/rotation and orientation (no
random quarter-turns or mirroring). UV seams already present between differently
aligned faces can remain. Four reads can blur cobble features or break up aligned
brick joints, and may cost performance; it is a reversible experiment, not an art
acceptance. An individual source must still tile. GLSL is required; meshes,
moving brush entities, animated textures, sky, alpha/blended/scrolling/warped
surfaces, glowmapped textures and lightmap-only debug rendering are excluded.
This is not a universal automatic per-material database or physically based
lighting. No PNG, source graph, ground config or accepted map is modified.

The user accepted the preview on `imported/cobble1` but prefers untreated
masonry. After the effect disappeared on a later launch they were advised to use
these console commands to enable and archive the cobble-only selection:

```text
seta gl_heathen_surfacetexture "imported/cobble1"
seta gl_heathen_surface 1
```

The user responded positively; persistence across a subsequent restart has not
been confirmed. The renderer defaults remain off and unarchived; `seta` opts
those settings into the user's saved configuration. Names must match the BSP
exactly, and the effect applies to every eligible face using a listed name, not
just one brush. No special material extension or file path belongs in the list.
Disable only this separate preview with:

```text
gl_heathen_surface 0
```

That does not disable the accepted dirt effect. Existing world-projected dirt
can still be toggled separately with `gl_heathen_ground`; do not change its
settings just to undo this preview.

## Separate masonry previews

The user liked the offset blend on cobble but saw layered-over masonry joints.
Do not put masonry in the offset-blend list for this comparison. The first
masonry mode uses one unshifted sample and broad brightness variation of at most
±8%; the user found that it only made masonry slightly brighter or darker.

A second experimental mode smoothly displaces UV coordinates and samples the
texture **once**, instead of superimposing different stones. The user reported
it looked slightly bent but still similar to the original, and chose
`gl_heathen_masonry 0`: leave their masonry untreated. The mode changes joint
shapes and positions; it can bend straight courses or look distorted. It does
not generate new stones or eliminate all underlying repetition. The bounded
smooth field avoids local folding mathematically; differently aligned editor UVs
can still produce face seams. It is not accepted lighting or replacement art.

After the updated engine has been built and installed, try these temporary
console commands (material names must match the BSP exactly):

```text
gl_heathen_surfacetexture "imported/cobble1"
gl_heathen_surface 1
gl_heathen_masonrytexture "imported/masonry_dark_v1"
gl_heathen_masonry 2
```

Compare from the same position: `gl_heathen_masonry 0` is untreated, `1` is the
brightness-only experiment, and `2` is the single-sample displacement. Turn it
off if the bending or seams look worse. Like the surface preview, this uses GLSL
on eligible opaque static world faces, not models/moving brushes, and cvars are
not archived. If lists overlap, accepted ground wins first, then the cobble-style
offset blend, then masonry; remove a name from the surface list to see masonry.
No map compile is needed for this engine-only preview. The user prefers mode 0.

## Place a dormant guard and trigger in TrenchBroom

These existing entities are already described in
`C:\game projects\heathen\game.fgd`. No new renderer change is required to
place them. Save your map; use File > Save As for a backup before experimenting.
Keep `mygame` enabled and the existing external `game.fgd` selected in the
Entity Inspector. Use File > Reload Entity Definitions (F6) if definitions have changed.

1. In the 3D view, right-click a clear supported floor away from spawns and
   walls; choose **Create Point Entity > monster_heathen_sentinel**. The
   Entity Inspector shows its properties. Its box is 32x32, from 24 units below
   to 32 above its origin. On a flat floor at Z 0, place its origin at Z 24;
   leave the entire box clear of walls, other entities and players. Do not put
   it in a ceiling or over a drop. Set **Activation name** (`targetname`) to
   `sandbox_guard_1` and check **Start dormant (hidden; activate by target)**
   (spawnflag 1). Set its facing angle as desired.
2. Draw a **new** box-shaped brush across the route where a player should
   activate the encounter. Give it enough width/height to intersect the player,
   e.g. about 64 units deep and 96 high. Keep the guard's intended spawn clear
   of the volume and of likely player positions. Do not convert an existing
   floor/wall or start-area brush into a trigger.
3. Select the entire new brush, right-click in a viewport, choose **Create Brush
   Entity > trigger_multiple**. Set its `target` to exactly `sandbox_guard_1`
   and `wait` to `1`. Leave angle/direction, delay, message and sounds unset.
   Like the existing camp trigger, an ordinary `heathen/blockout` brush with
   the Quake 2 **nodraw surface flag** can be used for its faces. It is an
   invisible, nonblocking trigger entity in-game, not a solid barrier.
4. Save and compile the map before testing. An eligible player crossing the
   volume wakes the same authored guard. If its full hull is blocked or lacks
   safe support, activation fails safely and retries about once per second while
   the player remains in the trigger. Moving the blocker away may allow it to
   activate. Repeated crossing does not create another guard or refill it.
   `cmd sentinel stop` removes console-spawned test enemies, not this authored
   guard. A fresh map starts a new encounter; a named save restores saved state.
5. For another independent guard use a different `targetname` and matching
   trigger `target`. Shared target names activate all matching entities; use
   that only intentionally. Guards use the existing bounded chase, not general
   pathfinding.

The host must run the matched game module with `g_protocol_extensions 1`,
`g_sentinels 1`, `g_swordequip 1`, and `g_meleetest 2`. Host inventory/loot
features also need `g_lootbags 1`. The tracked isolated host config sets these,
but a particular existing Windows runtime must be checked rather than assumed.

## Place storage

Right-click clear supported floor in the 3D view and choose **Create Point
Entity > misc_heathen_storage**. Its origin is at the floor; the box extends
16 units in each horizontal direction and 32 units up. Leave space to approach
within interaction range, with a clear line of sight. It uses the existing
crate visual and starts empty; there are no scale, angle or initial-item keys.
Use **Escape > Inventory > Camp storage** to inspect, deposit or take existing
draughts. Storage is shared and saved with this level, not a cross-map database.

## Readable note marker

`misc_heathen_note` is an optional invisible point entity for a user-authored
sign, note or other readable object. It adds no quest flag, reward, model,
collision, animation, trigger, use-key binding or story text. Existing maps are
unchanged. Put a separate visible brush/object in the editor if desired; the
marker itself does not render in game.

In TrenchBroom, right-click open air near the sign and choose **Create Point
Entity → misc_heathen_note**. Place its origin roughly at player eye height,
with a few units of clear air between it and the wall/object. Set `message` to
1–160 printable ASCII characters, for example `Welcome to the sandbox.`
Empty, overlong or control/non-ASCII text is rejected at spawn; the original
map text is never edited. Save the sandbox, compile and update the runtime.
The game module and `mygame/q2pro.menu` must contain this milestone; use
File > Reload Entity Definitions (F6) after updating `game.fgd`.

In game use **Escape → Read nearby note**. The server chooses the nearest
valid visible marker within 80 units of the player origin and traces from the
player's eye to the marker; walls, props or players may block the trace. No
facing is required. The output is sent only to the requesting live player.
Everyone in co-op can read it repeatedly; no player, item, XP, HP, trigger or
world state changes. Text and position use existing entity save fields; no new
saved callback or save schema is introduced. A save from the same BSP can
restore a placed marker, while old saves don't gain newly placed entities.
Do not load old saves against a newly compiled BSP.

## Optional one-shot interaction marker

`misc_heathen_action` is an invisible, nonblocking point marker for a separately
placed visible object. Set its `target` to the `targetname` of an existing map
entity that supports native target activation. Place it in open air within reach,
like the note. It adds no model, quest, reward, story, or map geometry. Use
**Escape → Activate nearby interaction**. The server picks the nearest available
marker within 80 units of the player origin with an unobstructed eye-to-marker
trace; no facing is required. It sends the existing native target dispatch with
the requesting player as activator. Map authors are responsible for what those
targets do; they can have their own gameplay effects. Different target entities
with the same targetname all receive the native dispatch.

The marker is consumed for everyone **before** dispatch and does not retry,
including when a target is missing, disabled, or cannot act. Consequently it
is not suitable for the dormant sentinel activation, which may need a retry when
its spawn area is occupied. The marker's consumed state is saved with its level;
a fresh level starts again, and this is not cross-map quest or campaign state.
Existing saves do not acquire markers added to a newer BSP. No new save callback
or save schema is introduced. Save/load must use the same BSP revision.

`target` is required; `message`, `delay`, `killtarget` and nonzero initial
`count` are unsupported and cause the marker to be removed at spawn. To use it,
update the game DLL, menu and FGD, reload entity definitions in TrenchBroom
(**File → Reload Entity Definitions**, F6), add and link the marker, save the
map and recompile. Merely updating the game does not change existing maps.
This is an optional foundation, not a tested Windows/co-op checkpoint yet.
The read-only sandbox audit reports marker counts and possible source-map text or
link problems; it does not validate compiled BSP behavior, line of sight, actual
target callbacks, or prove an interaction succeeded. It never prints note text.

## Update the existing sandbox runtime in place

The user wants one working sandbox/runtime rather than accumulating new copies.
After this tool is available on their Windows checkout, save the sandbox in the
editor and quit the game. For the previously used daylight preset:

```bat
cd /d "C:\game projects\heathen"
python -B "C:\game projects\heathen\tools\update_sandbox.py" --tools "C:\game projects\ericw-tools" --daylight
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Only launch after `DONE`. The existing launcher already starts the sandbox;
there is no need to enter a map command. `--daylight` overrides worldspawn sun
keys during compile. If the user wants to test their own worldspawn lighting,
choose `--map-lighting` **instead of** `--daylight`. Never infer which the user
wants after they change lighting.

The tool calls the existing map builder and receipt-verified installer, reads
referenced imported materials from the compiled BSP texinfo, validates each
source WAL/TGA/receipt, and copies only missing runtime pairs. Matching files
remain unchanged. It refuses a differing runtime copy by default; investigate
before explicitly adding `--update-materials`, which authorizes replacing only
referenced verified runtime WAL/TGA files. It protects locally modified built-in
compiler assets from the builder's regeneration. The existing builder may
create missing generated default assets and overwrites its own `build-maps`
compiler scratch/receipt; it does not change the editor map or original PNGs.

No new backups or runtimes are created; EXE, DLL, launchers, configs, sky files,
saves, unrelated materials and other maps are not updated. This is not an engine
update; install a matched engine/game build separately when needed. A failed
compile or preflight does not install the BSP or copy textures. File publication
is atomic **per file**, not as a whole: a later write failure can leave earlier
texture copies updated, although the BSP is installed last. Retry after fixing
the error. It does not execute the launcher or prove Windows appearance, live
sky, gameplay or save safety. Existing saves must not be loaded against a changed
BSP; starting the sandbox fresh discards unsaved progress. No old backups are
deleted. The optional Windows/GPU test remains outstanding.

## Read-only local preflight and safe delivery boundary

The user's Windows map, local textures, launcher, sky config and save files are
not present in this checkout. Once this branch's diagnostic is available in the
Windows checkout, save the map in TrenchBroom and run:

```bat
cd /d "C:\game projects\heathen"
python -B "C:\game projects\heathen\tools\audit_sandbox.py" --runtime build-runtime-sky-fix-v2
```

The script reports map material names, sky key, guard/trigger/chest counts and
simple name links, compiled-crate count, the last map build receipt's recorded
lighting, and source/runtime file comparisons. It validates local registered
imports and checks whether matching WAL/TGA files are present in that runtime.
It does not read saves, execute configs, change files or prove live appearance.
The `-B` option avoids Python bytecode output. Send the report; if it reports an
error, stop and send that instead. A count/link alone does not prove safe guard
placement. A changed source hash means the receipt is stale; even a matching
source hash does not by itself validate the built BSP or establish live settings.

Before giving a destructive update/compile recipe, confirm the actual runtime
launcher/configs, available registered material files, intended sunny-sky
selection and sandbox compiler lighting. In particular, do not blindly add
`--daylight` to an existing map, copy a BSP from another map, or load an old
save against a recompiled BSP. `map tpp_sandbox` starts a fresh world and
discards unsaved progress; it does not load an existing save. Keep old saves and
use a new slot for a new BSP revision.

## Verification limits

Focused tests compile the production face gate into a native harness, generate
shader sources for desktop 130/140 and ES 300 including lighting/fog/bloom, and
check exact matching, exclusions, dirt precedence and lattice continuity. GLSL
compilation/linking is optional when a local validator is available; these tests
do not establish GPU/Windows appearance or frame rate. Full engine build and
real map compiler execution remain separate checkpoints. No binaries or user
art are committed.
