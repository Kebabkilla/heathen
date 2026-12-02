# Neutral starter sword and axe

> The subsequent [Mage-resource slice](mage-resources.md) implements the user's
> Concentration/both-floor choices and updates the save schema to 10 / 0x102,
> with a backward reader for 9 / 0x101. The subsequent
> [loot/supply update](loot-and-supplies.md) uses 11 / 0x103 and reads both older
> versions. Weapon behavior below is unchanged.

The user authorized merging PR11 and continuing without routine checkpoint
pauses. PR11 was merged as `04f2a3a19b6507e4e3d10c8a6cc31b5a6db6daf2`.
This next milestone implements explicit server weapon definitions and an original
starter axe, rather than renaming the sword or handing out specialist class kits.

## What is playable

**Escape → Equipment → Select axe** changes the held weapon and the HUD's primary
attack label. Select sword to return to the accepted weapon. Left-click attacks;
right-click keeps the selected class defense: Warrior guard/parry, Rogue roll or
Mage repulsion. Neutral starter sword/axe access is shared across current classes.
This is not permission for specialist weapons, armor or entire cross-class trees.

The initial/default weapon is still the sword. Changing weapons ends the current
practice session; start melee practice again from Equipment if needed. A live
sentinel encounter stays valid with either starter equipped. Unarmed and stock
weapon restoration remain available.

## Prototype trade-offs

| Property | Sword (unchanged) | Axe |
| --- | --- | --- |
| Base hit damage | 25 | 32 |
| Fan-sample reach from server eye | 60 units | 52 units |
| Total horizontal fan arc | 90 degrees | 110 degrees |
| Windup ticks | 0–1 | 0–2 |
| Damaging ticks | 2–4 | 3–5 |
| Recovery ticks | 5–7 | 6–9 |
| Attack complete | Tick 8 / 0.8 seconds | Tick 10 / 1 second |
| Initial grounded forward step | 60 units/s for the initial 0.2s | None |
| Earliest fresh defense cancel | Tick 5 | Tick 6 |

Ticks use the existing 10Hz game simulation. A trace's small swept sample hull
adds its existing edge tolerance; the listed reach is the sample center line,
not a claim that mesh tips define hitboxes. Both weapons trace from the accepted
server eye and stop at the first blocker. The wider axe arc is not a radial
shockwave. A target can be hit only once per swing, even if several samples or
active ticks touch it. Separate players keep independent contact sets.

The axe hits harder but requires closer positioning, contacts later, recovers
longer, and does not close distance with a step. It is not a universal damage-tier
upgrade. Neither weapon invents guard breaking, cleave-through-walls or additional
stagger. A frontal guarded practice dummy still blocks both. Boss/stagger/guard-
pressure systems remain future work. Values here are initial tuning, not final
approved balance.

Both weapons use their listed base damage against sentinels and practice
dummies; the retired Might bonus no longer applies. Dummies award no XP. Neither weapon damages players or arbitrary props/monsters.

Fresh right-click can cancel recovery only after the weapon's damaging phase.
It cannot create an early next attack. Rogue may enter its ready grounded roll;
its own completion is also required before another attack. Mage/Warrior retain
the accepted movement budget. Switching equipment or classes during attack/roll
is rejected, not used to erase commitment or refresh class-defense cooldowns.

## Implementation and art

`src/game/g_melee_weapon.h` owns the bounded neutral starter definitions:
name/model, damage, reach, arc, windup/contact/completion and initial step speed.
The accepted selection is snapshotted in the transient attack, so damage/timing
cannot mutate mid-swing. The existing nine samples/three contact ticks are
retained. Mode-1 instantaneous diagnostics explicitly retain the sword baseline.

The accepted `PM_HEATHEN_ATTACK` timer also predicts the longer axe commitment,
with zero initial horizontal step velocity. Both Pmove implementations and the
extended API are covered by snapshot/replay tests. No direct player-origin edits,
new movement type, prediction bypass or private pose-wire fields are added.

The axe is **original source-generated placeholder art**, GPL-2.0-or-later:
`tools/static_model.py::generate_starter_axe`. Its wood haft and asymmetric
stepped iron head form a separate silhouette, using a tiny two-material chunky
128×128 atlas. It is not a recolored sword. Normals and MD2 winding use the
existing validated encoder. Staging generates its MD2/TGA into the isolated
runtime; the manifest hashes both outputs. No generated binaries are committed.

The user's registered custom sword pilot, textures and provenance receipt remain
untouched. Encoder defaults are unchanged, so this feature does not invalidate
existing sword registrations. The axe uses its own fixed model/skin slot and the
same tested cosmetic hand attachment/roll-stow path. It is not a bone/socket rig,
finished animation set, imported model or new external dependency.

The internal `swordselect`, `swordattack`, `swordpractice` and held-entity identifiers
remain compatibility names for the established controls. The public Equipment
menu says melee practice. Only allowlisted weapon names are accepted; clients
cannot provide damage, attack times, hit IDs or arbitrary model paths.

## Save/load policy

This slice deliberately preserves existing transient equipment behavior. It is
**not inventory ownership**: available prototype starters are menu selections,
not earned pickups. Selection/attack fields are not added to saved clientfields.
After respawn/map/load, launcher defaults restore the sword; choose axe again if
desired. Saved class and XP are preserved; levels remain derived. The later
[rank removal](character-progression.md) discards retired ranks without refunds.

The starter-weapon slice originally used **9 / 0x101**. Current saves use
**11 / 0x103** with readers for 9 / 0x101 and 10 / 0x102; see
[loot and supplies](loot-and-supplies.md). Saved in-flight attacks do not resume. Persistent inventory
and equipped-item persistence belong to a later explicit schema/save milestone.

## Main-window update

No guest launch, new installation, map rebuild or enable-command checklist is
required for this change. Close the game and use the usual build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-starter-weapons
start "" "C:\game projects\heathen\build-runtime-starter-weapons\launch-test.cmd"
```

Stop on command failure. Use a new suffix if that runtime already exists. Staging
should report the original generated axe and the **registered custom pilot** for
the sword. The expanded map and its source textures are not changed. The usual
named-host-save copy/load procedure remains available; loading restores the saved
character and defaults to sword, not a silently persisted axe selection.

Optional focused main-window check: select axe, start melee practice, approach
closer than for sword, and compare its later/wider stroke and longer recovery.
Switch back to sword to compare. No repeat of the full accepted camera/Warrior/
co-op checklist is requested, and no new live gameplay acceptance is claimed.

## Verification

**181 tests run: 180 passed, one optional Blender integration skipped.** Standard
and UI-disabled / variable-FPS / new-game-API Ninja builds pass without warnings.
**40 actual-C groups / 48 compiled ASan + UBSan runs pass.** New coverage includes
weapon constants/phase boundaries, immutable accepted attack selection,
independent sword/axe contacts, real damage and no friendly fire, all three class
recovery-cancel boundaries, stock weapon suppression/restoration, model switching,
client input/draw attachment, native prediction snapshot replay in all movement
ABIs, dummy guard/world occlusion, deterministic art and staging manifest hashes.
`git diff --check` passes. Tests are not a claim of live network-impairment testing.

## Next design boundary: resource spending

The next roadmap slice is class resources. The existing design deliberately
leaves **Mage repulsion's pool** and **which Mage pools use the 10% passive
restoration floor** unresolved. Choosing these changes current defense access
and the saved resource model, rather than merely tuning a harmless display.
These were subsequently resolved by the user: Concentration and both pools.
See the linked resource update above. No cost was added to basic attacks, Warrior
guard or Rogue roll; this weapon milestone itself did not apply a repulsion cost.
