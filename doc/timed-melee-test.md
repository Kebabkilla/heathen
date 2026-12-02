# Timed dummy-only melee (opt-in mode 2)

PR #9 merged the accepted camera-first/dummy-only baseline. `g_meleetest 1`
retains that instantaneous nine-sample test unchanged. This follow-up adds a
**server-tick timed variant**, selected explicitly with host `g_meleetest 2`.
The client still issues `meleetest` with bounded applied camera preferences.
No new client hit/target claims, attack binds, network fields or gameplay assets.

## Timing contract (temporary training rules)

The game DLL uses the existing fixed 10-Hz server clock, not render FPS or client
command arrival frequency. Let F be the request's current game tick:

| Phase | Server time relative to F | Behavior |
| --- | --- | --- |
| Windup | 0..0.2 s | No attack collision/damage |
| Active | 0.2..0.5 s | Three consecutive groups of three rays, at F+2/+3/+4 |
| Recovery | 0.5..0.8 s | No attack collision/damage |
| Ready | F+8 onward after end-frame update | Pending attack cleared |

Groups progress yaw offsets -45/-33.75/-22.5, then -11.25/0/+11.25, then
+22.5/+33.75/+45 degrees. Existing +/-2 hull, 60-unit centerline and 25 damage
rules are retained. This is **sampled collision over time**, not a continuous
swept sword mesh. Small targets or thin motion paths can fall between samples.

Camera convergence is computed once at request time. The attack direction is
committed through recovery: looking elsewhere during windup doesn't drag the
arc after a new target. No server aim/entity angles are overwritten. Attack
origins use the **current** authoritative eye on each active tick, so ordinary
movement carries the attack instead of leaving damaging collision behind at an
old location. No movement lock, lunge, speed change or prediction modification.
This is a reversible mode-2 test choice, not final steering/weapon balance.

Per-client deduplication spans all nine samples across all three active ticks.
A dummy slot is eligible at most once per swing, even if its first damage was
absorbed by protection. The hit set stores entity numbers, not live pointers;
a killed/replaced dummy reusing an already-hit slot is conservatively skipped
until the next swing. Separate players have separate hit sets and timers.
Within each group, all collisions are collected before applying damage. Across
different active ticks the world may legitimately change: a newly unobstructed,
previously unhit slot may be struck later in the swing.

World/player blockers and dummy-only damage eligibility retain their baseline
meaning. Every group traces from the character with its own range; the camera
endpoint never becomes a damage claim or an extended hit range. Once a timed
attack is pending, new swings and fixture placement/clear commands are ignored
through recovery. The existing per-player 0.6-second request throttle also stays
in place, including rejected camera requests; successful mode 2 additionally
stays busy for its 0.8-second total window. No request buffering or held-attack
repeat is added.

## Cancellation/lifecycle

End-frame updates run after `ClientEndServerFrame` and before pose publication,
once per eligible player. Duplicate same-tick calls do not retrace or advance.
A skipped/rewound game tick cancels rather than replaying missed active groups.
Other cancellation conditions: host leaves mode 2, death/inactive/disconnected/
spectator/frozen/intermission state, nonfinite server origin/angles, spawn change,
teleport event/time flag, or >128-unit origin jump between consecutive updates.

Disconnect explicitly clears the pending state; normal respawn's client reset,
new map, game load and level load clear it too. Pending attacks/hit sets are not
added to save-field tables. No delayed attacks resume after loading/reconnecting.
No attack thinker callbacks or new save-pointer registrations are introduced.

The server prints a start message with phase durations and a completion message
with unique dummy-hit count. Cancellation clears silently (no stale completion).
HP/spark feedback happens only on an active tick. As with mode 1, a "hit" counts
a unique eligible contact/damage attempt, not guaranteed HP loss through godmode.

## Verification and remaining scope

115 tests pass. The actual mode-1 sampler and its real damage/death-path tests
remain enabled. New compiled tests exercise windup/active/recovery boundaries,
left-to-right sample groups, once-per-swing contacts, duplicate update suppression,
new-swing reset, entity-slot reuse, current-eye origins with committed direction,
two-player isolation and cancellation across 17 invalid/discontinuous cases.
Source checks cover update ordering, disconnect/spawn/map/load resets and keeping
pending attacks out of save tables. Commands are tested to reject repeat swings
and placement while pending. Normal and UI-disabled/variable-FPS builds compile.

This is not animation/weapon-socket alignment, combat against players/enemies,
parry/block/stamina/XP, latency compensation or continuous collision. Windows
basic Windows mode-2 timing/arc-visualization acceptance passed (see record
below); accepted mode-1 damage tests need not be repeated.

## Optional sample-line visualization

Host `set g_meleearcdebug 1` enables debug lines for either test mode. Default 0,
unarchived, not forced by configs. It sends an existing standard temp-entity
beam (`TE_BFG_LASER`) per nonembedded sample to the origin's PVS, using unreliable
multicast. This reuses a built-in **100 ms, asset-free** beam renderer, not a BFG
weapon/model/sound or a new protocol message. No hit claims or phase state are
sent back from clients. New retail assets and client renderer changes: none.

Lines show each collision box's **centerline**, ending at the trace endpoint
when blocked, or at the short range endpoint on a miss. They do not display the
whole box volume and are not hit confirmations. Blocked/ineligible contacts can
also have lines; embedded traces do not. They can be seen by nearby observers,
not just the requester, and use the current palette's beam color.

Mode 2 emits three lines on each active tick, at most nine per completed swing;
windup/recovery/cancelled/missed ticks create no lines. Mode 1 emits at most nine
at once. Extra payload is two opcode bytes and two positions per line, with
normal protocol coordinate encoding/network overhead. The normal/default-off
path emits no debug messages. Effects can be lost with unreliable traffic or
suppressed by finite client beam capacity; they are never authoritative combat
state. Turning debug on cannot alter trace count, eligibility or damage.

The writer harness verifies opcode/order, two positions, PVS/unreliable choice,
clipped/miss/embedded endpoints, default-off silence, no duplicate/out-of-window
beams, nine-line whole-swing limit and unchanged once-per-target damage. It does
not prove the actual effect's in-game visibility. The engine renderer uses a
100 ms effect rather than the long-lived particle debug trail, avoiding a
multi-second buildup under repeated tests.

## Windows checkpoint (only the new timing/visualization)

Close games, update and build in the usual prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-meleetime-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-meleetime-guest
```

Stop on failure; no map edits or manual Meson reconfiguration. If staging reports
a map source/BSP receipt mismatch, use the usual saved-map compile before
staging. Use new suffixes if names exist. Launch successful snapshots host first:

```bat
start "" "C:\game projects\heathen\build-runtime-meleetime-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-meleetime-guest\launch-join.cmd"
```

Host console:

```text
set g_meleetest 2
set g_meleearcdebug 1
```

Attacking window, on open static floor:

```text
set cl_cameraaimdebug 1
cmd meleetarget
bind F10 "meleetest"
```

Use F10 only if you can temporarily replace its binding. Wait a second after
placing the dummy; approach/aim as in the accepted test. Close the console,
press F10 **once**, let the swing finish, then inspect the console.

Expect a start line `MELEE timed: windup ...`, no immediate damage during the
brief windup, then short sample lines progressing across the arc. A stationary
in-range dummy should still show exactly **one HP update to 75**, even if several
samples touch it, followed by `MELEE timed complete: dummy hits=1`.

Pressing again during the attack/recovery must not queue a second strike or
reset the active window. Looking away after the press does not redirect this
committed swing; moving normally carries its origin with the character. Don't
hold a stuck movement bind or try to screenshot the 100 ms line effect. A console
capture showing 75 and one completed hit, plus a short confirmation that you saw
the brief arc, is enough. No need to repeat four-hit destruction or prior camera/
pose acceptance. If lines are not visible, report that rather than treating the
console message as visual acceptance. A nearby guest can observe the same lines.

For a comparison, host `set g_meleetest 1` returns to the accepted instantaneous
baseline. Turn `g_meleearcdebug 0` off when finished; it does not change damage.
Clear runtime fixtures after the attack finishes, restore the temporary F10
binding, and set `g_meleetest 0` when no longer testing. No final weapon or swing
animation is included by these collision lines.

## Accepted Windows checkpoint (screenshots 95–98)

The user confirmed the short swing lines were visible. The initial attempt
printed `Dummy placement blocked; use an open floor area.`, so those completed
swings had no fixture to hit. Retrying placement in open space succeeded;
screenshot 97 shows the 100-HP placement message, and screenshot 98 shows a timed
start, one dummy HP update to **75**, and `MELEE timed complete: dummy hits=1`.
The user confirmed "everything is cool" and approved continued development.

This accepts basic visible sample lines and one hit across the timed active
window. Placement refusal was a reported clearance rejection followed by a
successful retry, not evidence that placement always fails. No repeat captures
are requested for this baseline. Live teleport/gap cancellation, rapid-input
recovery behavior, two-player simultaneous swings and every debug endpoint are
not individually established by the screenshots; their automated regressions
remain separate from visual acceptance.

## Follow-up: opt-in dummy guard

The [directional guard test](dummy-guard-test.md) adds a separate default-off host
option and a whole-swing blocked-contact count. Completion now includes
`blocked=...` separately from unblocked `dummy hits`. Existing mode-2 behavior is
unchanged when guard is off; a guarded contact cannot damage the same slot on a
later active tick. This isn't player defensive input or a parry window.

## Further default-off combat foundations

- [Grounded shove](dummy-push-test.md): `g_meleetestpush 1` moves surviving,
  actually damaged dummies with bounded momentum, full-box obstruction and
  walkable support checks. Stock knockback remains disabled.
- [Alternating sweeps](alternating-melee-test.md): `g_meleetestalternate 1`
  commits successive completed attacks to forward then exact reverse sample
  order, without changing windows, contact dedup or camera-first intent.

Both are automated-tested opt-ins, not yet separate Windows acceptance. Their
optional visual checks don't block ongoing development or invalidate accepted
baseline behavior. Neither equips/animates the static sword art preview.
