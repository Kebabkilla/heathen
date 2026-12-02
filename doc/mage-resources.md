# Mage resources — first spending and persistence slice

> The subsequent [loot/supply update](loot-and-supplies.md) advances current saves
> to 11 / 0x103, preserving readers for both this slice's 10 / 0x102 and 9 / 0x101.
> Mage spending/restoration is unchanged. The user also confirmed that Rogue
> rolling remains cooldown-only, with no Focus cost or separate Stamina bar.

## Author decisions

The user explicitly chose:

1. **Repulsion consumes Concentration**, not Mana.
2. **Both Mage pools passively restore up to the 10% floor.**

Those rules are now implemented. Initial capacity, price and speed are prototype
tuning, not claims that all class balance is approved:

| Parameter | Initial value |
| --- | --- |
| Mana capacity | 100 |
| Concentration capacity | 100 |
| Repulsion price | 10 Concentration per successful push |
| Passive restoration | +1 point per second to each pool below 10 |
| Passive ceiling | 10 / 100, independently for each pool |

Ten percent is a **restoration ceiling**, not a periodic refill to full and not
an automatic drain from a larger reserve. For example, 75 remains 75 until spent;
zero gradually becomes 10, then stops. Mana is stored and displayed for future
offensive spells, but no offensive spell or new Mana-spending action is invented.

Basic sword/axe attacks, Warrior guard/parry and Rogue rolling remain resource-
free. Their accepted movement/timing is unchanged. This slice does not settle
Warrior Stamina/Rage or Rogue Focus/Combo costs and regeneration.

## Repulsion behavior

A fresh right-click still requires the correct class, selected neutral melee
weapon, host gates, living active player and a ready cooldown. It also requires
at least **10 Concentration**. A successful safe sentinel push subtracts exactly
10 on the server; Mana is unchanged.

- Holding never repeats or spends another charge.
- No visible target or no safe displacement retains the existing 2-second cast-
  attempt cooldown, but spends no points because no push occurred.
- Insufficient Concentration produces feedback and no target trace, no spend,
  no new cooldown and no free sword/axe recovery cancel.
- Buying a skill, switching weapons/classes before class lock, or respawning does
  not refill the saved reserves. Class lock after first XP still applies.
- Successful late attack-defense cancellation retains the accepted attack
  budget; resource spending does not release movement or allow an early attack.

At zero, the floor is high enough to eventually fund another basic repulsion:
10 points restored over 10 active seconds. The Mage therefore cannot become
permanently unable to use its only current class defense simply because there
are not yet consumables/meditation in this slice. Recovery above the floor remains
future deliberate gameplay; no hidden refill/admin command was added.

## HUD and authority

The existing three-line strip now shows server-acknowledged Mana and
Concentration in the Mage defense row. Examples:

- `REPULSE READY | C 30 M 100 / 100`
- `REPULSE 1.2s | C 20 M 100 / 100`
- `NEED 10 CONC | C 4 M 100 | FLOOR 10`

Both capacities currently equal 100. `C` means Concentration; `M` means Mana.
The HUD reports, rather than predicts, whether the server has sufficient points.
It continues hiding for spectators/dead players and does not add another panel
over the character line. Resource stats use existing legacy slots **20–22**;
18–19 remain reserved for the extra power-up timer.

All initialization, clamping, restoration and spending are server-owned. Clients
cannot set pool values through userinfo, command arguments or an arbitrary
amount/target claim. No damage, immunity, XP or inventory ownership is created by
restoring a pool. No player velocity/origin edits or new movement types are used.

## Restoration lifecycle

Each living connected Mage gets one scheduled restoration opportunity per game
second. It works in and out of combat, only below the floor. Duplicate same-frame
updates do not restore twice. The schedule is transient and reset when inactive,
on map changes/load/spawn, or when the server frame counter resets. Long gaps do
not replay a backlog of ticks. There is no offline, spectator or dead-player
restoration windfall.

The two pools are separate per-player persistent data, independent of class/XP and the removed prototype ranks.
Normal co-op respawn retains the latest amounts, not the older co-op snapshot.
A genuinely fresh character begins at 100/100 once. Disconnect clears the slot's
resource identity together with the existing character identity; this is still
slot-based host-save persistence, not an account/login system.

## Save compatibility

The game-DLL save schema is now **10** (legacy API) / **0x102** (new API).

- Reads the immediately preceding progression schemas **9 / 0x101**.
- The previous character-field codec is unchanged. New per-client resource fields
  are a separately versioned extension after that client's old fields.
- On an old save, existing class/XP and player data are preserved; retired rank slots are discarded;
  new pools initialize once to 100/100. That is migration, not a free repeated
  refill when loading a new-schema save.
- A current save preserves exact reserves, including zero, independently for two
  different characters. New writes use the new version.
- Level entity fields did not change; the level reader explicitly accepts both
  current and immediately previous schema headers. Transient resource timers,
  attack/roll state and loaded encounter cleanup follow the existing reset policy.
- Unrecognized versions are rejected before reading player data. This is not
  general compatibility with arbitrary older Quake II or pre-progression saves.

**Keep old runtimes and saves as backups. Do not load new saves in older builds.**
Update the engine and game DLL together using the normal build/staging workflow.

## Main-window update

No map change, console enable list, new installation or guest launch is needed.
Using the normal build prompt after closing the game:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-mage-resources
start "" "C:\game projects\heathen\build-runtime-mage-resources\launch-test.cmd"
```

Use a new suffix if that folder exists. Preserve the existing custom sword pilot,
expanded map and source textures. Fresh staged defaults enable the current combat
systems. A fresh Mage starts full; an existing Mage retains saved reserves after
the one-time older-save migration. Old named-host-save transfer uses the same
copy/load procedure as before. An XP-locked Warrior/Rogue is not converted to Mage
by this update.

Optional focused main-window observation: choose Mage, start a sentinel encounter,
land a repulsion and see Concentration fall by ten while Mana stays unchanged.
A missed cast should not spend points. No repeat of accepted Warrior, camera or
co-op guest acceptance is requested. This document does not claim new live
Windows/network acceptance from automated tests.

## Verification

**187 tests run: 186 passed, one optional Blender integration skipped.** Standard
and UI-disabled / variable-FPS / new-game-API builds pass without warnings.
**45 actual-C groups / 54 ASan + UBSan compiled runs pass.** Added tests exercise
both independent floors, clamping, inactive states, duplicate updates/no catch-up,
class-switch/respawn preservation, successful/failed/insufficient casts and cancel
rules, read-only resource HUD, and **actual ReadGame/WriteGame** old-save migration,
new-save two-player round trips and unknown-version rejection in both API layouts.
Existing sword/axe/roll prediction, real damage and progression tests still pass.
`git diff --check` passes.
