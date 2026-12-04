# Diagonal static-crate collision: compiled native brush hull

## Current checkpoint and scope

PR #28 is merged with user approval. Preserve the accepted `dirt_2` ground,
automatically enabled anti-repetition at .75/.12, sky, crate art and character.
This milestone addresses the oversized collision corners on a diagonally rotated
crate. It does not author chairs/trees/carts, add dynamic physics or change art.

`misc_heathen_crate` stays a point entity with the existing model preview and
uniform .5..4 half-step scale. A new **Collision mode** choice opts a crate into
an automatically compiled brush hull. Default **0: Entity box** is unchanged.
Existing maps, ordinary crates and saves do not require conversion.

## Why this approach

A `SOLID_BBOX` remains axis-aligned. Enlarging it around a rotated cube leaves
empty but blocked corners. Instead of introducing a new networked collision type,
the standard map-build script now adds an exact yawed six-plane prism to the
**disposable compiler-input copy**, as invisible solid world geometry. QBSP adds
its native bevel planes for swept player boxes. Both server and client prediction
then use the same compiled BSP collision through their existing shared code.

For opted-in, successfully baked crates the model entity becomes `SOLID_NOT`:
there is no second oversized entity box. The visible model, yaw/scale, lighting
rules and rendering are otherwise unchanged. The brush is solid/nodraw, not
playerclip-only: movement, monsters and shot masks all encounter it. A compiled
world hull can affect baked lighting/visibility like other solid geometry; this
is why the map is recompiled with the existing daylight settings. Check model
visibility/shading and nearby lighting locally, not just the collision shape.

The editor source remains byte-for-byte untouched. Reposition, rotate, scale or
Ctrl+D the **point entity only**; rebuilding regenerates its matching hull.
There is no separate proxy brush to select, align or accidentally leave behind.
The generated hull itself is not visible/selectable in the source-map editor.

## Safety and restrictions

- **Static only.** Do not teleport, hide, destroy, animate, push or remove a baked
  prop at runtime: its collision is part of the BSP and cannot follow/disappear.
- Yaw only; pitch/roll must be 0. `angle` or yaw in `angles` is supported.
- Use ordinary unconditional crates with **spawnflags 0** in the source map.
  Conditional difficulty/deathmatch spawning is rejected, because otherwise
  a missing model could leave a permanent invisible world obstacle.
- Spawnflags bit **1** is reserved for compiler output. Never set it manually or
  use a generated `build-maps` map as your editor source.
- Require `g_protocol_extensions 1` before game initialization. This is already
  enabled in the working isolated host config. Baked mode rejects a non-extended
  session rather than silently mismatching a scaled model and immutable hull.
- If a map requests mode 1 but was compiled directly without our baking step,
  the new game DLL logs a warning and retains its old solid box. It does **not**
  silently make the unbaked crate walk-through.
- Missing/invalid origin, nonfinite numbers, duplicate relevant properties,
  nonzero source spawnflags or hull coordinates outside +/-16384 stop the build.
  No successful receipt is published after a preprocessing failure.
- No generic triangle-mesh, arbitrary-model or moving oriented-box collision.
  Chairs, tree trunks and carts will need deliberately authored simple hull
  shapes in a future extension. Leaves/small plants usually should be nonsolid.

## Windows test: one 45-degree crate first

After this PR is approved/merged, save map work and fully quit the game. In the
usual **x64 Native Tools Command Prompt**:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop on any failure. The **game DLL must be updated** for the new collision mode;
updating only the FGD or BSP cannot disable the previous entity box.

### 1. Reload the entity definition

Save a backup of your current `tpp_sandbox.map`. Restart TrenchBroom so the updated
external definition reloads. If necessary, in Entity Inspector > entity browser
Settings > external definitions, select:

```text
C:\game projects\heathen\game.fgd
```

Do not import/rebake/replace crate art or dirt textures. Keep the existing game
path/mod and textured model preview.

### 2. Opt in one test crate

1. Select one `misc_heathen_crate` point entity, not a world brush.
2. In its properties, set **Facing yaw** (`angle`) to **45**.
3. Set **Collision mode** (`crate_collision`) to:
   **1 — Compiled brush hull (static; build_test_map.py required)**.
4. Keep its existing uniform `crate_scale`, for example 1 or 2. Pitch/roll 0.
   Position its bottom-center origin on the floor as before. Do not use brush
   stretching or manually change spawnflags.
5. Keep another ordinary mode-0 crate for comparison if useful. **Ctrl+S** saves.
   **Ctrl+Z** undoes an accidental edit before saving.

Mode 0 remains the old AABB behavior, so diagonally rotated crates need the
explicit mode-1 choice. No automatic conversion of every existing crate.

### 3. Compile through the standard script

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
```

Look for `Compiled static crate hulls: 1 (source unchanged)` (or the number of
opted-in crates), then **SUCCESS**. A missing count means no opted-in crate was
found in the saved source. Stop on any error; never copy a stale BSP.

This uses the existing ericw tools and Python standard library. No new user
package/tool installation, compiler flag change or renderer update is needed.
Directly running an old TrenchBroom compile profile around the script skips
baking and retains the fallback box; use the command above for this milestone.

### 4. Update the existing runtime

After successful engine/game build and map compile, with the game closed, run
each copy individually and stop if any fails:

```bat
copy /Y "build\gamex86_64.dll" "build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
copy /Y "build-maps\tpp_sandbox\tpp_sandbox.bsp" "build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Keep the accepted EXE, ground preset/client exec, sky config and host settings.
No need to replace an entire runtime or copy/reimport art. This targeted update
leaves the old runtime manifest stale, as with previous explicit updates.

### 5. Local acceptance

Use the newly spawned map, not a save from a different BSP revision.

- Walk along both diagonal sides and through the formerly empty-but-blocked
  corners. The model should no longer have the old enlarged square perimeter.
- Remember the **player also has width**. Your character cannot pass an opening
  narrower than its own collision box, even when the prop hull is exact.
- Jump onto the top from reachable geometry; check support height, side sliding
  and floor alignment. A taller crate does not grant a higher jump.
- Check model visibility from both sides and its lighting, then the unchanged
  ground/sky/ordinary crates. No changes to accepted daylight parameters.
- Save/load with this same compiled map and check the opted-in crate again.
- Changing yaw/scale/origin or deleting a baked crate requires another compile
  and BSP copy. Neither a DLL update nor loading an old save rebuilds world hulls.

No new guest launch is required for this first local test. Native shared trace
coverage is automated; live remote behavior is not claimed from those tests.

## Rollback

Set `crate_collision` back to **0**, save, recompile through the same script and
copy only the successful BSP. This removes the generated world hull and restores
the entity box on fresh spawn. Merely loading an old save or changing runtime
solidity cannot remove collision already baked into the loaded BSP.

Keep using your original editor source, never `build-maps/.../*.map`. The latter
contains reserved compiler stamps and is intentionally refused as a new hull
source to avoid double baking. No save schema/version/layout change was added.
Saved `solid` and spawnflags already distinguish the visual-only baked prop;
existing saved bounds retain scale restoration before relinking.

## Implementation and receipts

`tools/prop_hulls.py` tokenizes the map without rewriting unrelated bytes. It
skips comments/quoted braces and nested brush data, validates opted-in crate
properties, then inserts brushes at worldspawn's closing brace and stamps only
those model entities in the compiler copy. Maps without opt-in are unchanged.
Classic and Valve-style source faces can remain untouched; the pinned compiler
accepts the generated classic-style nodraw faces alongside them.

`build-success.json` retains the **original source hash**, BSP hash and existing
lighting metadata. For opted-in maps it also records hull generator version,
count and compiler-input hash. Runtime staging recomputes those values from the
original source and rejects missing/stale hull receipts before publication.
The new hulls and compiled stamp live in the BSP, not a runtime sidecar. Normal
maps without hulls retain their existing receipt shape/compatibility.

## Verification boundaries

Automated checks cover parser/source preservation, scale clamping/half-step
rounding (including C float conversion), yaw/origin, outward plane winding,
invalid/conditional inputs, duplicate-bake rejection, no stale success receipt,
compile/stage receipt agreement, and the actual game spawn/fallback/error paths.
Existing production save codecs now exercise both box-solid and visual-only
baked crates at all supported scales, on both game ABIs, without schema changes.

A real ericw 2.0.0-alpha11 QBSP build compiled a sealed 45-degree crate test map.
The test reads its actual brush planes (including swept-box bevels), verifies
no visible diagonal hull faces, and feeds them into the engine's actual shared
`CM_BoxTrace` implementation. Traces clear empty diagonal corners, hit the sides
for point/player-sized traces and support the correct top height, with legacy
and extended trace behavior. A separate real compile also accepted a Valve-style
source alongside the generated faces. This is not merely a custom geometry math
approximation or a server-only collision shortcut.

The optional real-QBSP test uses `HEATHEN_QBSP`; ordinary tests need no installed
map tools. The verification tool was built outside the repo; its source/deps and
compiled outputs are not project dependencies or committed assets. Light/VIS
stages are covered by existing fail-fast builder tests; a fresh real light/VIS
compile was not run in this sandbox. Windows model lighting/visibility, walk/jump,
save/load and live remote acceptance remain local verification boundaries.

## Follow-up: player contact footprint

The user reports that compiled collision is better but wants closer character
contact (screenshots 183–186). The subsequent approved player-footprint milestone
reduces extended player XY bounds without shrinking the crate geometry. See
[tighter player collision](player-collision.md) for the complete combined update
and test commands. That follow-up **also requires copying the rebuilt EXE**;
this document's DLL-only engine-update steps apply only to the earlier crate
milestone, not the newer shared-movement change.
