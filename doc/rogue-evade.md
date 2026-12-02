# Rogue evade — first class-specific defense slice

> **Latest skill behavior:** see [Skill Gameplay Test](skill-gameplay-test.md).
> With progression enabled, Warrior Parry and Rogue Dodge now require explicit
> free test selections. This older guide records the earlier combat foundation.

> **Later update:** the user accepted this evasion slice (report/screenshot 113).
> [Attack commitment and defaults](attack-commitment.md) now adds post-contact
> defense cancels, predicted sword stepping and automatic launcher setup.
> Its launch instructions supersede the manual gates/equip steps below.
> **Current behavior:** [directional roll and Mage repulsion](roll-and-repulse.md)
> replaces the stationary evade with a physical, body-animated roll. That guide
> supersedes this historical timing-only behavior and uses the main launcher only.

This milestone follows the accepted progression/save-load menu checkpoint
(screenshots 111–112). It implements one bounded part of the consolidated
[game design](game-design.md), not the entire Rogue tree.

## What changes

Host `g_rogueevade 1`, together with `g_progression 1`, enables **Rogue-only active
evasion while the prototype sword is selected**. With the gate off, the existing
shared sword defense remains available exactly as before. Warrior block/parry
is unchanged; Mage still uses that shared prototype until its repulsion milestone.
This gate is not saved per character and is not enabled by a client menu.

- Fresh **right-click / `+use`** starts three base game ticks (**0.3 seconds**) of
  protection against the existing sentinel's confirmed melee contact.
- Rearming takes twelve base game ticks (**1.2 seconds from activation**). These
  are prototype constants, not approved final balance or resource costs.
- The window includes the activation tick and excludes its ending tick. The
  authoritative server frame, never a client timestamp, decides the outcome.
- Release does not cancel the short window. Holding never repeats activation,
  even after the cooldown; release and press again when ready.
- No random chance. Any qualifying sentinel contact during the window is
  avoided, including a rear attack or two simultaneous enemies. This does not
  stagger the enemy or grant a fresh parry.
- In this original timing slice, starting during attack/recovery fails and is
  not buffered. The later commitment update permits a fresh recovery cancel
  after tick 4; see the linked guide above. After releasing
  secondary, starting an attack cancels remaining evade protection without
  refunding the cooldown. Holding secondary still prevents a sword attack.
- The health strip says **RMB EVADE** and shows **READY**, **ACTIVE**, or
  **RECOVERY**, using server stats. The countdown is in tenths of a second.
  An actually avoided contact displays **EVADE — sentinel missed!** and health.
- Dead/spectating/disconnected players, invalid coordinates, teleport state,
  intermission, wrong equipment and disabled gates cannot claim an evade.

## Explicit limits

This is the **evasion timing foundation**, not a finished dodge roll. It adds no
forced displacement, roll animation, new input binds, movement acceleration,
collision changes or prediction flags. Move using the existing movement keys;
the brief window is the class-specific protection. A future movement/animation
slice must be implemented and tested with co-op prediction, not faked by a server
teleport. The held sword does not use the Warrior guard pose for an evading Rogue.

Protection is deliberately scoped to the sentinel-melee integration point.
Falling, drowning, lava, unrelated attacks and future projectiles are **not**
made harmless. Nothing sets godmode or modifies the global `T_Damage` pipeline.
No stamina, Focus or Combo cost is invented while resource design is provisional.
No skill purchase is required for this opt-in foundation, and no saved rank is
consumed, reset or converted. Technique still modifies Warrior/prototype parry
rearm, not this fixed Rogue cooldown.

## Lifecycle and save compatibility

Timing is private, per-client transient data within the already-transient sword
defense state. Selecting equipment cancels the active window but retains the
cooldown. Invalid state cancels protection, including when gates are disabled.
Spawn/map/load initialization resets the complete defense state; disconnect
cancels protection through existing equipment cleanup. Death cannot gain
protection; normal respawn starts a fresh state. A fresh character does not
inherit an active window from a disconnected slot.

No save fields or protocol packet layouts are added. Two existing legacy stat
slots (29/30) carry read-only magic-tagged presentation; equipment remains in 31.
Both API save versions remain **9 / 0x101**, compatible with the progression
saves from the previous milestone. Stale presentation is cleared during load
and map setup. As before, load clears transient equipment: reselect the sword.
Pre-progression saves remain incompatible. Do not delete working old snapshots.

## One Windows update

Close both games. In the same working build prompt used for previous updates:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-evade-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-evade-guest
```

Stop on a failure. Both stage outputs should say **registered custom pilot**.
If a folder exists, choose a fresh suffix rather than deleting old snapshots.
No re-export of the sword or map-source edit is required.

To retain the last progression save, copy the named save from the runtime in
which the host actually made it. For example, if the previous fix runtime
contains `character01`:

```bat
xcopy "build-runtime-character-fix-host\mygame\save\character01" "build-runtime-evade-host\mygame\save\character01\" /E /I
```

Substitute the actual source runtime/save name if different. The guest needs no
copy. Only copy the named save directory, not old game DLLs or executables.

```bat
start "" "C:\game projects\heathen\build-runtime-evade-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-evade-guest\launch-join.cmd"
```

On the **host**:

```text
set g_swordequip 1
set g_meleetest 2
set g_sentinels 1
set g_progression 1
set g_rogueevade 1
```

Optionally `load character01` **on the host only**. The saved Rogue can test this
without changing class or losing XP. Do not disconnect as a repair step: current
session-slot disconnect cleanup intentionally clears character progression.

On the player who is the Rogue, use **Equipment → Equip sword**, then **Start
sentinel encounter**. Console equivalents:

```text
cmd character status
cmd swordselect sword
cmd sentinel start
```

If starting a fresh character with **zero XP**, first use:

```text
cmd character class rogue
```

A saved Mage/Warrior with XP cannot switch; this milestone does not bypass the
accepted class lock. The other party member can keep their class and current
save. The same commands/menu work on host or guest; only server gates/save/load
are host commands.

### Focused live checkpoint

1. On the Rogue, verify **RMB EVADE / EVADE READY**, rather than RMB GUARD.
2. Allow one sentinel hit without evading; health should decrease. This establishes
   the encounter is active, not that every miss must cause damage.
3. Release secondary; when ready, tap shortly before the committed strike lands.
   An avoided contact says **EVADE**, preserves health and does not stagger the
   sentinel. Move naturally; there is no new rolling motion yet.
4. Holding right-click must not give continuous protection or auto-repeat when
   ready. Early presses during recovery do not queue a later evade.
5. A Warrior continues to use the accepted hold-block/timed-parry. A Mage retains
   prototype guard. This is not a request to repeat the entire accepted combat
   checklist—only check that the new opt-in does not relabel their defense.
6. Save/load on the host if desired, reselect equipment, and confirm the Rogue's
   class/XP/ranks survive while the transient evade does not resume mid-window.

The short window may take practice; use an open area and the sentinel's red
windup. A failed timed attempt is not itself evidence of a network bug.
For cleanup: `cmd sentinel stop`. On the host, `set g_rogueevade 0` restores the
shared prototype sword defense without changing character data.

## Automated verification

The actual-C regressions cover edges, exact expiry/rearm boundaries, no held
repeat, release behavior, independent players, invalid states, cancellation,
Warrior/Mage fallback, real sentinel front/rear/multiple contacts, no parry
stagger, wall occlusion, ordinary damage still passing through `T_Damage`, and
acknowledged HUD states. Existing guard, progression, save-codec and movement
regressions remain part of the full suite. Source-ownership checks confirm no
movement/prediction writes or client authority were introduced.

Delivered automated verification:

- **156 tests run: 155 passed, one optional Blender integration skipped.**
- Standard `ninja -C build` and UI-disabled / variable-FPS / new-game-API build
  both pass without build warnings.
- **19 actual-C test groups / 20 compiled runs pass ASan + UBSan**, including
  the new evade tests, both save-codec layouts, real damage, existing guard,
  equipment, input edges, practice and game-message rendering.
- `git diff --check` passes.

Live Windows host/guest acceptance of this new slice is separate from the already
accepted save/load fix; it is not claimed by these tests.

## Live acceptance

The user confirmed this evade slice works, with screenshot 113 showing the Rogue
at level 3, 300/600 XP, one free point and the active evasion control/readiness
strip. This records the user's acceptance, not a claim that the screenshot alone
captures every contact boundary. The subsequent movement/cancel behavior remains
a separate checkpoint.
