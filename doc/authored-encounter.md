# Authored upper-clearing encounter

## Accepted baseline and bounded scope

The user accepted the exterior slice with “everything is fine” and asked to
continue. PR #32 is merged. Keep `tpp_exterior` quiet and unchanged.

This milestone adds **`tpp_encounter.map`**, an independent copy of that exterior
with identical world geometry, starts, crates, materials and lighting inputs.
One silent native `trigger_multiple` spans both stair arrivals at the upper
clearing. Crossing it wakes **one preauthored shared sentinel**, not a per-player
spawn or a wave. No `cmd sentinel start` is needed. No quest, locked gate, new
reward, XP value, skill unlock, difficulty tuning or new artwork is introduced.
The accepted camera, 24x24 extended player bounds, .5-unit crate inset/support
height, swoosh, HP-loss flash, dirt and sky settings remain unchanged.

Source: `C:\game projects\heathen\mygame\maps\tpp_encounter.map`.

## Runtime/editor contract

- `monster_heathen_sentinel` spawnflag **1 / Start dormant** requires a nonempty
  `targetname`. Dormant entities are hidden, nonsolid, invulnerable, ignored by
  sentinel AI and ineligible for Repulsion. Missing names are diagnosed/removed.
- A targeted use from a live, connected, nonspectating player activates the
  entity only with the existing host sentinel/equipment/melee-mode gates on.
  Activation traces the full enemy hull to supported floor, then checks that
  its destination is unoccupied. It never telefrags or pushes another occupant.
- Failed placement leaves the same entity dormant. The silent volume has `wait
  1`, retrying at most once per second while a player touches it. It has no
  message, sound, delay, killtarget or directional restriction.
- Success unhides/relinks the same entity, clears its dormant flag and use
  callback, and resets transient AI with its normal initial reaction delay.
  Health and the existing death/progression receipt are not refilled/reset by
  activation. Further crossings, another player and repeated use cannot create
  another enemy, heal this one or duplicate rewards. Existing server death,
  shared progression and loot rules remain responsible for any normal rewards.
- This is a map entity, not a console-owned test enemy. `cmd sentinel stop` and
  disconnect cleanup remove runtime-owned enemies only; they do **not** remove
  this guard. Kill it normally or reload the map for a fresh encounter.
- Dormant/active state uses existing saved entity fields. The new saved callback
  is appended after all 603 existing pointer-table entries; do not regenerate or
  sort that table. Existing saves retain their callback indices. An activated
  map guard retains saved health and cannot be rearmed by the trigger. A dead,
  freed guard is absent from the saved level. Load resets transient windup so a
  saved attack is not replayed. No save schema/version change is required.

`game.fgd` exposes the dormant flag/name and native repeatable target volume.
The guard is at `(0, 896, 152)`, facing south; the activation volume covers
`(-768,448,128)` through `(768,576,224)`. The accepted startup map is unchanged.
The existing AI remains bounded open-floor chase, not general pathfinding.

## Complete Windows update, compile, copy and launch

Quit the game. Open your usual **x64 Native Tools Command Prompt**. Run each
line separately; stop if any command fails. No new tool installation, Git
identity setup, art import, launcher replacement or runtime regeneration is
needed. Keep your existing local art and runtime folder.

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C "C:\game projects\heathen\build"
python "C:\game projects\heathen\tools\check_exterior_assets.py" --runtime build-runtime-sky-fix-v2
python "C:\game projects\heathen\tools\build_test_map.py" --tools "C:\game projects\ericw-tools" --map tpp_encounter --daylight
```

Expected preflight: `READY: 15 existing loose assets checked; no files changed.`
Expected map build: `Compiled static crate hulls: 5 (source unchanged)`, then
**SUCCESS** after QBSP (`-q2bsp`, not `-q2`), VIS and LIGHT. The build tool bakes
crate hulls into a disposable compiler map; do not bake over your editor source.
Do not copy a stale BSP if compilation fails. No replacement dirt/sky is allowed
when the read-only preflight reports missing/mismatched local art.

Copy the matched engine/game build and **new map name**:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
copy /Y "C:\game projects\heathen\build-maps\tpp_encounter\tpp_encounter.bsp" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\maps\tpp_encounter.bsp"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Each copy should report `1 file(s) copied`. The targeted copies do not rewrite
the old runtime snapshot manifest. Neither the quiet exterior nor sandbox BSP
is overwritten. The launcher still starts its usual map.

Open the console with the key below Escape (usually backtick/tilde), enter:

```text
map tpp_encounter
```

Close the console with the same key. This starts a fresh map session: do not
switch away from a live party's unsaved progress. No video restart or camera
change is needed. The normal test configuration already enables `g_sentinels
1`, `g_swordequip 1`, `g_meleetest 2`; the map does not silently change host cvars.

## Local checkpoint

1. At arrival there should be no visible guard and no combat. Walk up the left/
   western stairs normally; crossing into the upper clearing wakes one guard
   ahead. Do not run the manual sentinel-start command during this check.
2. Fight with the existing LMB attack/RMB guard controls. Check the existing red
   windup, pale swing swoosh and white HP-loss pulse. Existing class restrictions
   still apply: entering this map does not grant Parry or any new ability.
3. Walk back through the stair arrival volume and return. No second guard and
   no health refill should occur. After killing it, cross again: it stays dead.
4. To test the other approach afresh, enter `map tpp_encounter` again, then take
   the right/eastern stairs. It should wake the same single authored encounter.
   Existing dirt/sky/contact should look and feel unchanged on either route.
5. Optional host save check, using **new slots** on this compiled map revision:
   save before entry, activate the encounter, then load the earlier slot. It
   should be dormant again. Save a living, damaged guard in another new slot;
   loading that slot must not refill it or replay a saved windup. A post-kill
   save should remain cleared after load. Host saves the party as before. Do
   not reuse saves from another map or a different compiled BSP revision.

For an exact console version of the optional three save checks (each `load`
restores that named checkpoint and discards progress since it):

```text
save encounter_dormant_v1
load encounter_dormant_v1
```

After activation and damage, but before killing the guard:

```text
save encounter_active_v1
load encounter_active_v1
```

After killing the guard:

```text
save encounter_cleared_v1
load encounter_cleared_v1
```

Only use those names for this BSP revision; choose fresh names after recompiling.
No guest launch is requested for this local checkpoint.

Return to the accepted quiet exterior:

```text
map tpp_exterior
```

Or return to the normal sandbox:

```text
map tpp_sandbox
```

To reset just this encounter for another fresh run:

```text
map tpp_encounter
```

No rollback of art, ground/sky settings, collision or launch scripts is needed.

## Automated verification boundaries

`tests/test_encounter.py` exercises production sentinel activation, native
trigger touch/target dispatch and entity save-field codecs. It checks invalid
activators/settings, unsupported/occupied floor, deferred retry, shared one-shot
activation, no refill/allocation/reward receipt reset, dormant AI/Repulsion
exclusion, map ownership, both game ABIs, and dormant/active/cleared saved fields.
The test hashes all 603 previous save-pointer entries in order and checks the
appended callback. It proves identical exterior world planes and walks the
encounter world's stair loop through real shared movement/collision code.
With `HEATHEN_QBSP`/`HEATHEN_VIS`, a separate test compiles the actual hull-baked
encounter into sealed IBSP 38 with one trigger submodel and one map sentinel.

These headless tests are not Windows rendering, live engine save/load, camera,
play-feel, network/performance or remote co-op acceptance. A local real LIGHT
pass is not claimed; the full Windows command above performs it before SUCCESS.

Milestone verification: **314 tests run, 313 passed, one optional Blender skip**
with sanitizer-enabled native harnesses and real ericw 2.0.0-alpha11 QBSP/VIS
checks enabled. Both the accepted exterior and encounter map compiled sealed;
encounter trigger submodel and single guard checks passed. Full Ninja engine/
game builds passed with both game APIs, and the local build was returned to the
original API setting. `git diff --check` passed. Verification tools were built
outside the repository; no user/project dependency or generated BSP is added.
New encounter saves require this updated game DLL; backward loading of them in
an older DLL is not promised.

## Accepted result and safer delivery follow-up

The user reports “everything is perfect” and asks to continue; PR #33 is merged.
The encounter map and behavior remain unchanged. The subsequent
[receipt-verified map installation guide](verified-map-install.md) provides the
complete update workflow with a checked, atomic map-only install in place of
manual BSP copying. It preserves the same runtime, art/configs and launcher.
