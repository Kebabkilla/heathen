# Directional Rogue roll and Mage repulsion

> **Latest skill behavior:** see [Skill Gameplay Test](skill-gameplay-test.md).
> With progression enabled, Warrior Parry and Rogue Dodge now require explicit
> free test selections. This older guide records the earlier combat foundation.

> PR11 was merged with user approval. The subsequent
> [starter-weapon update](starter-weapons.md) adds a neutral axe with the same
> class defenses. Its axe recovery cancel begins at tick 6; sword remains tick 5.
> This guide's timing/defense rules remain unchanged for the sword.
> [Mage resources](mage-resources.md) now adds the user-approved Concentration
> spending and both-pool restoration floors, with backward-readable save migration.

This combined checkpoint follows the user's report that the expanded map and
current game work. The user requested an actual directional roll and continued
development through the next milestone without more design questions.

**Standing workflow:** routine instructions use the main/host launcher only.
Do not ask the user to launch the guest unless a particular check genuinely
requires another client. Shared movement replay and existing co-op regressions
remain automated checks; they are not a claim of new live multiplayer acceptance.

## Rogue: a moving, animated roll

With Rogue selected, tap **right-click**:

| Held movement input at activation | Roll direction |
| --- | --- |
| None | Backward |
| W | Forward |
| S | Backward |
| A | Left |
| D | Right |
| Two adjacent directions | Normalized diagonal |

Direction is relative to the accepted player aim/movement yaw, as normal WASD
movement is, not the shoulder camera's offset position. Opposing keys cancel;
if the resulting input is zero, the backward default applies. Direction is
committed at activation. Turning the view or pressing a different direction does
not steer an already-started roll. Diagonals have the same speed as cardinal rolls.

Prototype constants:

- **0.6-second movement/animation**, initially 240 units/second horizontally
  (up to about 144 units on unobstructed level ground before fixed-point
  quantization/collisions).
- **0.3-second evade window**, preserving the accepted sentinel-melee protection.
- **1.2-second cooldown from activation**; holding never repeats the roll.
- Starts grounded, outside deep water and native teleport/waterjump/landing holds.
- Uses normal swept player-hull collision. A tucked visual does not grant a new
  smaller hull or let a standing player pass under low ceilings. Existing crouch
  is preserved when already crouched.
- Walls stop/clip travel. Leaving a ledge stops powered horizontal travel while
  gravity still applies. This is not a hover, teleport, wall pass or fall immunity.
- The roll cannot be interrupted by a new sword attack or equipment/class swap.
  Releasing right-click does not cancel it. Ordinary control returns on completion.

### Animation and prediction

The original placeholder's crouched body tumbles around a low center in the
travel direction, including a real backward tumble when no direction is held.
The renderer rotates the **body only**; camera/view input and collision geometry
are not rotated. It uses reserved entity-frame presentation tags, remapped to an
existing valid MD2 pose before drawing. No new imported model, binary asset or
private pose-wire format is needed. Split-body drawing is temporarily bypassed,
and the held sword is stowed during the tumble instead of floating beside it.
Leaving the roll clears presentation tags safely, including with smooth frame
interpolation selected. This is procedural placeholder animation, not finished
skeletal animation/art.

`PM_HEATHEN_ROLL` carries the accepted roll velocity and timer through both shared
Pmove implementations. Snapshot prediction replays the same hull sweeps and
control lock; no client position, distance or immunity claim is trusted. Both
legacy timer units and the new API's extended timer units are covered by tests.
As before, requests take effect when accepted by the server; this does not claim
zero input/acknowledgement latency under network impairment.

### Attack recovery interaction

Fresh defense still cannot cancel sword windup or damaging ticks 2–4. At tick 5
or later, a **ready, grounded** Rogue may cancel recovery into the roll. This is
now a deliberate evasive-movement exception to the earlier stationary timing
slice: it is not a return to unrestricted walking. The next sword attack remains
blocked until both the old attack budget and the roll have finished. Rolling
never replays sword contacts or refunds cooldowns. An unavailable/airborne roll
cannot be used as a free animation cancel.

## Mage: single-target repulsion

With Mage selected, tap **right-click** while facing a nearby sentinel.

- Selects the nearest visible live original sentinel within **112 units**,
  **48 vertical units**, and the frontal cone (60-degree half-angle).
- Pushes up to **64 units** away, using the sentinel hull and normal collision.
  Partial travel against a wall is allowed only when it leaves safe support.
- Requires walkable world/brush support within a short downward trace. It does
  not throw enemies into pits, through walls, onto a player as floor support, or
  outside their existing 768-unit encounter boundary.
- Interrupts its current windup and gives **0.6 seconds of recovery**. The
  **2-second cast cooldown** prevents continuous stun locking.
- No damage, XP, loot, player shove or arbitrary-entity control. No invulnerability
  or held block fallback; a recovering Mage can still be hit normally.
- A cast with no valid target or no safe room gives feedback and consumes the
  cooldown. Holding does not repeat. Equipment toggles do not reset cooldowns.
- A fresh ready cast can cut sword recovery from tick 5, but does not end sword
  movement commitment or permit another early attack.

The HUD shows **RMB REPULSE**, readiness and cooldown. This is the first bounded
Mage defense slice against the current enemy, not a complete spell/equipment kit,
projectile reflection, multi-target knockdown or finalized mana economy. No skill
point or resource cost is invented while progression/resources remain provisional.
Warrior's accepted frontal block/parry is unchanged.

## Defaults, persistence and limits

Normal staged launchers already enable Rogue defense. They now also enable
`g_magerepulse 1`. The existing `g_rogueevade` gate retains its name but now includes
the physical roll. These are host-owned runtime settings, not client authority or
map keys. Encounters remain deliberate Equipment-menu actions.

Roll/cast state lives in transient defense fields and existing stat slots.
Cooldowns survive equipment clearing; normal spawn/map/load resets the transient
state. Interrupted rolls preserve native teleport/waterjump/landing timers instead
of leaving a stuck flag or overwriting native movement. Save/load also clears
roll movement and presentation tags. Character class/XP/ranks are not reset.
Save schema stays **9 / 0x101**; the updated build reads earlier progression saves.
Do not downgrade new saves into older executables with unknown movement types.

Update matching engine and game DLL together. Future multiplayer participants
must use the same updated build, but a second client is not required for the
routine check below. The code adds no external dependency or generated asset.

## Update and play (main launcher only)

Close the game and use the usual build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-class-defense
start "" "C:\game projects\heathen\build-runtime-class-defense\launch-test.cmd"
```

Stop on any failure. Confirm **registered custom pilot** in the staging output.
Use a new suffix if that runtime name exists; keep old snapshots as backups.
Your expanded map is not modified by this code update. Recompile with the usual
`build_test_map.py` command only if you have edited the map again since its last
successful build. No new map compile/entity placement is required for abilities.

There is no enable-command list and no automatic encounter spawn. In a fresh
session use **Escape → Character → Choose Rogue** or **Choose Mage**, then
**Escape → Equipment → Start sentinel encounter**. Classes still lock after
first XP. To try both in one fresh session, switch before defeating an enemy and
earning XP; using defense or taking damage does not itself award XP. Existing
saved characters are not silently respecced.

Optional save continuation works as before: copy the named host save from the
runtime that actually contains it into the new runtime's `mygame\save` directory,
then use host `load <name>`. No equipment/enable commands are required after load.

### Focused main-window check

- Rogue: tap right-click with no keys, then with each movement direction; verify
  backward default, diagonal travel and a visible body tumble without camera spin.
- Roll near a wall: it must not pass through it. The entire animation is not
  invulnerable; the original short timing window still matters.
- Mage: face a sentinel, cast as it approaches/winds up, and see it pushed back.
  A cast facing away should report no valid target, not hit through the player.
- Warrior needs no repeat of the full accepted guard checklist.

## Verification

**169 tests run: 168 passed, one optional Blender integration skipped.** Standard
and UI-disabled / variable-FPS / new-game-API builds pass without warnings.
**30 actual-C groups / 36 compiled ASan + UBSan runs pass.** Coverage includes
all direction combinations, diagonal speed, old/new/extended Pmove snapshot
replay, wall/air behavior, body pivot and render remapping, native-timer
interruptions, Mage targeting/safe displacement/cooldown, real incoming damage,
recovery cancels, Warrior defense preservation and both saved-character layouts.
Diff check passes. Live confirmation of these newly added abilities is not
claimed by the automated tests.
