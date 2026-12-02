# Camera-first dummy-only melee test

## Purpose and temporary rules

The Windows close-player and behind-pillar checks accepted camera-first intent
separate from the character obstruction path. This next opt-in prototype applies
real **game-DLL damage to original-placeholder training dummies only**. It does
not modify stock weapons or damage players, monsters, doors or other props.

Host gate: `g_meleetest` defaults to 0, unarchived. Updated clients explicitly
issue `meleetest`; the client snapshots the same finite/bounded applied camera
settings as `cameraaimcheck`. No client position, target, hit, damage, reach,
arc or cooldown value is accepted. It works independently of `g_cameraaimcheck`,
`posefollow` and local body preview toggles. No automatic network requests and no
new service opcode/userinfo fields. Use only with an updated Heathen test host.

The fixed test parameters are deliberately temporary, not class/weapon balance:

| Parameter | Prototype |
| --- | --- |
| Origin | Current server eye (not the camera or a final hand/socket) |
| Direction | Eye toward the reconstructed camera-center intent endpoint |
| Arc | Nine instantaneous samples, yaw offsets -45..+45 degrees |
| Collision | +/-2-unit boxes, 60-unit centerline, `MASK_SHOT`, ignore attacker |
| Reach envelope | Less than 64 units from the eye (60 + sqrt(12) < 64) |
| Damage | 25 through existing `T_Damage`, no knockback |
| Cooldown | 0.6 seconds per player; shared with runtime target placement |
| Eligibility | Living damageable `misc_heathen_dummy`, never a player |

The character's ordinary network aim angles, velocity, input and hitbox are not
changed. Lower-body pose does not steer attacks. View pitch participates in
camera convergence; sample yaw offsets rotate about world up, preserving pitch.
Invalid/behind/embedded camera targeting aborts the attempt. A failed valid
attempt still consumes the cooldown, bounding trace work under repeated commands.

A distant camera target chooses direction only; it does not extend the short
character-origin collision rays. Every sample stops at its **first** shot blocker.
World geometry and players can block a sample even though they are ineligible
for damage. No selected-enemy substitution, wall penetration or continuation
through an ineligible blocker. An obstructed center ray does not cancel all
other samples: a side sample may legitimately reach something around an edge
if its own character-origin path is clear.

All nine collisions are collected **before damage**, deduplicating target pointers
so multiple overlapping samples cannot damage a dummy twice in one swing.
Removing a killed blocker therefore cannot expose a second target to later
samples in that same swing. At most three camera traces plus nine short attack
traces per accepted attempt, independent of how many entities are on the map.
This bounds work; it isn't a continuous angular/time sweep. Tiny targets can
fall between samples. No windup, active frames, recovery animation, weapon mesh,
trails, parry, block, stamina, knockback, hit stop, XP or production melee claimed.

## Training fixture

`misc_heathen_dummy` is a fixed 100-HP, nonmoving solid box with the generated
`players/male/tris.md2` placeholder and a standing frame. It has no AI, sounds,
loot, XP, armor or monster surprise-damage multiplier. At zero HP it disappears.
It uses the existing save-registered free-only `debris_die` callback, which calls
`G_FreeEdict` without gibs, sounds or spawns. No save callback indices are changed.
Existing `T_Damage` emits built-in spark effects; no retail sound/model assets
are added. This is not an enemy or class design. Stock attacks can still damage
a damageable dummy if used outside the asset-independent test configuration.

The entity is registered in the spawn table and tracked `game.fgd`, with bounds
(-16,-16,-24)..(16,16,32) and optional facing yaw. HP is always 100; it has no
new health/loot map keys. For this checkpoint **no map edit/recompile is needed**:

```text
cmd meleetarget
```

When enabled by the host, this places one runtime dummy 96 horizontal units ahead
and drops its full box up to 128 units onto a walkable world/brush floor. Blocked,
embedded, absent or steep floor results reject placement; it won't sit on a
player/ordinary bbox entity. Use a static, open floor (moving platforms aren't a
supported fixture). Any prior runtime dummy placed by this requester slot is
removed first, even if the replacement position is rejected. Dummies placed by
other players or the map are not removed. Each player slot can have at most one
runtime fixture; placement/removal shares the attack cooldown to bound churn.

```text
cmd meleetarget clear
```

Removes only that requester's runtime fixture, not anyone else's or a map dummy.
Explicit `clear` is also allowed after the host sets `g_meleetest 0`; creating a
new fixture still requires the gate. Existing living/connected-player, active
attack and cooldown guards remain, so wait for the current attack to end and its
cooldown before clearing. Disconnect automatically removes that slot's runtime
fixtures without depending on the host gate or sending cleanup text. Other
players' fixtures and map-authored dummies stay intact.
`activator` tracks the requester, not `owner`: engine traces can skip owned
entities, which would otherwise make a player's own fixture unhittable. These
are test entities, not persistent RPG inventory/XP. Save/load has not received
live acceptance; diagnostic cooldowns explicitly clear on spawn/new level/load.

## Windows test

Close games, update, rebuild and stage fresh snapshots. Adding a Meson source is
handled by Ninja's automatic regeneration; no manual setup/wipe is needed.

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-melee-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-melee-guest
```

Stop on any failure. Recompile the saved map only if staging reports a source/BSP
receipt mismatch. Use new suffixes if these names exist. Launch successful
snapshots host first:

```bat
start "" "C:\game projects\heathen\build-runtime-melee-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-melee-guest\launch-join.cmd"
```

Host console:

```text
set g_meleetest 1
```

In the window you will attack from, on an open floor:

```text
set cl_aimdebug 0
set cl_cameraaimdebug 1
cmd meleetarget
bind F10 "meleetest"
```

Use F10 only if you can temporarily replace its binding. Close the console and
wait a second after placement. You should see a new standing white box dummy
in front of you. It resembles a player but isn't the guest. It is deliberately
placed initially outside melee reach. The cyan cross indicates intent, not a
confirmed hit. No `+attack` or mouse-button binding is changed by our configs.

1. **Range:** aim at the new dummy and press F10 without approaching. Console
   should report `MELEE swing: dummy hits=0`. Camera visibility alone cannot hit
   a target outside the short reach.
2. **Damage/dedup:** close the console, approach a little (don't walk inside the
   solid dummy), aim at its upper body and press F10 once. Open the console:
   `MELEE dummy=... hp=75` and `dummy hits=1` means one 25-damage hit, not nine.
3. Wait at least a second between deliberate presses. Further hits should give
   **50, 25, 0**, then the dummy disappears. It should disappear in both windows.
   There is no swing animation/sound yet; text, sparks and disappearance are the
   feedback. The requester alone gets HP text; the other client sees the world
   entity update. A second player can attack the same dummy too.
4. If practical, place another dummy and check a pillar blocks an otherwise
   camera-visible close strike. Each sample must collide normally. A side of the
   swing that is genuinely unobstructed can hit; this isn't a center-only attack.
5. Aiming/pressing F10 at the other player must **not** reduce their health.
   They remain a blocker, not an eligible training target. No friendly-fire
   policy for final combat is established by this safe dummy-only restriction.

The basic Windows check below has now passed (see acceptance record). These
steps remain a regression checklist, not a request to repeat accepted tests.
Report if placement fails on an ordinary open floor or health decreases more
than once per press. No repeat of accepted camera/pose baseline tests needed.

Clean up: `cmd meleetarget clear` after the cooldown, `unbind F10` (or restore its
old binding), `set cl_cameraaimdebug 0`. The host can turn `g_meleetest` back to 0
before cleanup: explicit clear remains available after the attack finishes.
Placement stays disabled; disconnect also cleans up your runtime fixture.

## Verification and limitations

112 automated tests pass. Compiled harnesses run actual command parsing, shared
camera-query function, sample collection, fixture placement/spawn and the
free-only death callback. Tests cover host/living/argument guards, per-player
cooldown including tick zero/rewind, finite unit direction/reach bounds, masks/
hulls, once-per-target damage, multiple dummies, collect-before-kill ordering,
world/player/invalid blockers, pitched convergence, invalid placement and bounded
requester-only fixture replacement. Existing camera/client parity, pose and
prediction-related regressions remain enabled.

A separate harness exercises actual existing `T_Damage` and `Killed` with real
fixture/free-only death code: 100->75->50->25->removed, player health unchanged,
and godmode not bypassed. Armor/team/AI/effect dependencies irrelevant to this
nonclient, nonmonster fixture are mocked; it is not a live engine/BSP test.
Normal and UI-disabled/variable-FPS builds compile. **Basic Windows dummy-only
melee acceptance passed.** Production combat, real network lag, save/load and
animated weapon alignment remain outside that acceptance.

## Accepted Windows checkpoint (screenshots 91–94)

The first two console captures show `MELEE swing: dummy hits=0` before approaching.
The next capture shows `MELEE dummy=25 hp=75` and `dummy hits=1` after an in-range
hit. The user confirmed visible damage particles and that the dummy disappeared
after multiple hits, reporting that everything worked as intended.

This accepts basic placement, initial out-of-range misses, a single 25-damage hit,
visible impact feedback and destruction. The complete 50/25/0 sequence and
simultaneous disappearance in both windows are not separately captured; exact
four-hit arithmetic also has automated real-damage-path coverage. No new claim
of live cooldown-spam, pillar-strike, latency or save/load acceptance is made.

The cyan marker label is now `CAMERA CENTER - INTENT ONLY, NOT A HIT`: it is still
not a hit confirmation, but no longer says `NO DAMAGE` while the separately
enabled melee prototype can apply damage. This text-only clarification does not
change aim, collision, rendering geometry or damage and needs no repeated live
melee test. The non-firing `cameraaimcheck` report still correctly says no damage.

## Follow-up: timed mode

Host `g_meleetest 1` retains the accepted instantaneous test. The separate
[timed mode-2 test](timed-melee-test.md) adds windup/active/recovery using game
ticks and a whole-swing hit set. Its timing/steering behavior is opt-in and not
inferred from the accepted mode-1 screenshots.

## Fixture-cleanup follow-up

The cleanup helper is shared by placement/removal and `ClientDisconnect`. It
only frees live nonclient `misc_heathen_dummy` entities whose `activator` is the
departing/requesting player, with no traces, spawns, damage, cleanup network
messages or requester text. This avoids carrying a disconnected player's
training blocker into the next occupant of that client slot. It does not alter
save formats, attack timers, camera geometry, collision or damage rules.

Compiled regressions exercise the actual disconnect path with the host gate
off, including attack cancellation, normal logout behavior, preservation of
other players/map dummies and idempotent fixture cleanup. Command tests verify
clear-with-gate-off, strict arguments, retained cooldown and gated creation.
These are automated checks, not new Windows disconnect/save-load acceptance.
The full suite now has 116 passing tests. No repeat of accepted melee visuals
is needed for this cleanup-only change.

## Follow-up: training defense

See [the dummy frontal-guard checkpoint](dummy-guard-test.md) for optional host
`g_meleetestguard 1`. It leaves this accepted unguarded baseline enabled by
default, adds no player damage and does not alter stock attacks or T_Damage.
