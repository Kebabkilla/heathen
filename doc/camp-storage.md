# Empty shared camp storage

**Current status:** PR #36 is merged and the user accepted the Windows
save/load/retrieval check. `camp_storage_v1` contained zero stored draughts;
`camp_storage_probe_01` contained one and was successfully loaded/retrieved.
The original zero-count cause remains unknown. The issue and verification
statements below are retained as historical checkpoint notes.

**Historical open save/load issue:** the user reports deposited supplies missing after
load (screenshots 191–193). PR #36 is not accepted/merged. See the
[non-destructive save inspection and engine restore fix](storage-save-recovery.md)
before creating another save or starting a fresh map. Transfers were reported
working; full Windows persistence is not yet accepted.

## Why this is the next step

The user accepted the exploration route (“it's all fine,” screenshot 190), asked
for a plan and continued implementation, and authorized merging the next PR if
needed. PR #35 is merged. The current work moves from route/camera blockouts
toward the opening playable loop, rather than adding more traversal geometry.

The sequence is:

1. **Existing foundation:** movement/camera, class defense/melee, one authored
   outdoor encounter, loot/healing supplies, saved party state and tested routes.
2. **This milestone:** return to camp and store/retrieve actual supplies safely.
3. **Subsequent bounded work:** reusable world interactions and shared quest-state
   infrastructure, then the authored home → farm → return opening loop.
4. Replace blockout presentation with the user's hand-made art as it becomes
   ready. Final class trees/passive values, crafting recipes, economy and
   unresolved campaign decisions are not silently invented by these prototypes.

The existing crate is an explicitly temporary storage visual, **not a finished
chest model, opening animation or new art import**. Its model/texture files are
not modified. This is shared party supply storage, not personal ownership,
loadout/equipment storage, an inventory grid, crafting or a cross-map hub database.

## What is implemented

- New map-authored `misc_heathen_storage`, always **empty on a fresh map**.
  Arbitrary map `count` values do not grant starting items. Its fixed unit crate
  has an axis-aligned 32x32x32 box, origin at the floor, no scale/yaw controls,
  no damage, movement, pickup, death reward or per-player ownership.
- **Escape → Inventory → Camp storage** offers **Inspect nearby chest**,
  **Deposit 1 draught**, **Take 1 draught**. Existing RMB defense and binds are
  untouched; this does not overload `+use` or add an E-key conflict.
- The server selects the nearest valid visible chest within the existing
  80-unit supply-interaction scale. Walls, intervening players/props and an
  obstructed eye block access. A visibility trace may hit the solid chest
  itself. Clients cannot send a chest ID, item path, amount or target player.
- Transfers move exactly **one existing healing draught** between the player's
  saved count and the shared chest's saved count. Both sides change in one
  serial server request. No entity allocation, healing, XP, drops, free refill,
  remote gift, cooldown reset or delayed callback is involved.
- Carried capacity stays nine. Empty deposit/take and a full carried inventory
  leave both sides unchanged. Stored supplies are not capped at nine; no new
  gameplay capacity/upgrade system is chosen here. Signed integer overflow is
  refused, and malformed negative contents/inventory are rejected, not repaired
  into free goods.
- Only live connected active nonspectating players can access it. Transfers
  require finishing melee/roll/stock firing/grenade recovery and lowering held
  defense; inspecting does not cancel anything. Existing `g_lootbags` gates
  access without deleting contents when switched off.
- A shared chest remains in the level after transfers, death, respawn or a
  depositor disconnect. Any eligible party member can retrieve stored goods.
  The existing party-save policy stores both players' carried supplies and
  level chest contents. This is an intentionally shared prototype allocation
  rule, not a final personal/rare-item ownership policy.

Compatibility command forms are strict:

```text
cmd storage inspect
cmd storage deposit
cmd storage take
```

Extra quantities/IDs/actions are refused. The menu is the normal interface.

## Save and map boundaries

The chest uses the existing entity `count`, origin, model, bounds, solid and
movement fields; carried supplies already have their own saved fields. Loading
restores the chest rather than calling its empty-on-fresh-spawn initializer.
No new callback is saved and no callback index or game-DLL save version changes.
Old maps/saves contain no chest and do not receive a retroactive one.

**Persistent here means saved with this level and party save.** Starting a fresh
map with `map tpp_camp` resets its world chest to empty. It is not a mechanism to
carry a chest across arbitrary console map changes, a new campaign hub-revisit
system, or a promise to recover unsaved supplies after quitting. Load a host save
from the same map/BSP revision to restore its exact state. Keep EXE/DLL matched;
backward use of new-feature saves with an older DLL is not promised.

## Isolated playable checkpoint

`tpp_camp.map` is the accepted exploration layout **plus one chest at arrival**,
not another new route or a replacement of an accepted map. Original world
geometry, starts, five baked crates, guard and activation volume are unchanged.
The chest is at `(224, -1152, 0)`, ahead/right of the arrival group. Its collision
is a new ordinary fixed-size entity box; the accepted .5-unit baked-crate inset,
24x24 player bounds and all existing prop/camera/art tuning are unchanged.

Source: `C:\game projects\heathen\mygame\maps\tpp_camp.map`.

## Complete Windows update, compile, install and launch

Quit the game. Open the usual **x64 Native Tools Command Prompt**. Run each line
separately; stop if anything fails. No new tool installation, art import,
configuration reset, Git identity setup or runtime regeneration is required.

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C "C:\game projects\heathen\build"
python "C:\game projects\heathen\tools\check_exterior_assets.py" --runtime build-runtime-sky-fix-v2
python "C:\game projects\heathen\tools\build_test_map.py" --tools "C:\game projects\ericw-tools" --map tpp_camp --daylight
```

Expect asset preflight **READY** for 15 existing assets. Expect **five** compiled
static crate hulls (the new chest uses its own ordinary entity box), then map
**SUCCESS** after QBSP (`-q2bsp`, not `-q2`), VIS and LIGHT. Never copy a stale BSP
after failure. The temporary work map does not overwrite editor source.

```bat
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_camp --daylight --check
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_camp --daylight
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
copy /Y "C:\game projects\heathen\mygame\q2pro.menu" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\q2pro.menu"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Installer: **READY**, then **INSTALLED** or **UNCHANGED**. Each copy: `1 file(s)
copied`. The explicit menu copy adds the new Inventory submenu; no other configs,
art, skies, ground settings, launchers or existing BSPs are overwritten. The old
runtime snapshot manifest is not regenerated by these targeted updates.

In the console (key below Escape, usually backtick/tilde):

```text
map tpp_camp
```

This starts a fresh session; do not switch away from unsaved party progress.
Close the console. No video restart or camera adjustment needed. Normal launcher
settings already enable the existing loot/progression gates; the map does not
silently change host cvars.

## Focused local check

1. Walk to the crate ahead/right of arrival, within about two player widths.
   **Escape → Inventory → Camp storage → Inspect nearby chest** should report
   zero stored supplies. Taking from it should not grant anything.
2. Fight the existing clearing guard. Collect its ordinary green loot bag via
   **Inventory → Take nearby loot** if the existing safe-floor drop succeeds.
   There is no new guaranteed reward, debug item grant or changed drop rule.
3. Return to the arrival chest. **Deposit 1 draught** should reduce your carried
   count by one and increase the stored count by one. **Take 1 draught** reverses
   that movement; **Show supplies** still reports the ordinary carried count.
   Neither action heals, grants XP, changes class or creates another bag.
4. Step away or move behind a solid obstruction: access must fail. At empty
   counts, repeated clicks must not create supplies. No guest launch or repeated
   combat/camera checklist is requested for this storage checkpoint.

Optional host save check, using a **new slot on this compiled revision**: deposit
one draught and note both counts. Close menus and enter:

```text
save camp_storage_v1
```

Take it back through the menu, then restore the earlier checkpoint:

```text
load camp_storage_v1
```

Both counts should return together: the saved chest contains the draught and the
saved player does not. Taking it once should leave the chest empty again. Loading
discards progress since the save; it is not item duplication because it restores
both sides of the old state. Use a fresh slot name if that name already exists,
and never reuse saves from another map or different compiled geometry revision.

Return to the accepted exploration map:

```text
map tpp_exploration
```

Or the normal sandbox:

```text
map tpp_sandbox
```

Or the other accepted checkpoints:

```text
map tpp_encounter
```

```text
map tpp_exterior
```

## Verification boundaries

Native tests execute the production storage and existing character/supply
modules, checking empty initialization, both game APIs, serial two-player
conservation, carrying limits/overflow, strict requests, nearest visible chest
(including hitting the chest itself), range/occlusion, invalid/hidden chest
states, host gates, player/attack/roll/defense states, unchanged client timers,
existing loot-to-storage flow and unchanged HP/XP. Actual entity/client supply
save-field codecs round-trip exact counts for both ABIs; no saved callback is
introduced. Source checks retain the accepted world/entity prefix and startup.
Shared native movement walks the retained routes; optional real QBSP/VIS checks
seal the camp BSP and verify one empty chest and the same single guard.

These are not live Windows UI/save/load/network acceptance, final chest art,
a new quest system or complete campaign hub persistence. A fresh real LIGHT pass
is not claimed inside this sandbox; the Windows map command performs it before
SUCCESS. No copyrighted/new third-party art, generated binaries, BSPs or external
verification tools are committed.

Milestone verification: **333 tests run, 332 passed, one optional Blender skip**,
with sanitizer-enabled native harnesses and real ericw 2.0.0-alpha11 QBSP/VIS
checks. Camp compiled sealed with one empty chest and the existing single guard;
accepted exterior/encounter/exploration regressions also passed. Full engine/game
Ninja builds passed with both game APIs, then the local API setting was restored.
Final `ninja -C build` and `git diff --check` passed before commit. Live Windows
menu/transfer/save behavior remains a local acceptance boundary, not an outcome
inferred from the field-codec or compiler tests.
