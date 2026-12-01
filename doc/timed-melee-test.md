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

114 tests pass. The actual mode-1 sampler and its real damage/death-path tests
remain enabled. New compiled tests exercise windup/active/recovery boundaries,
left-to-right sample groups, once-per-swing contacts, duplicate update suppression,
new-swing reset, entity-slot reuse, current-eye origins with committed direction,
two-player isolation and cancellation across 17 invalid/discontinuous cases.
Source checks cover update ordering, disconnect/spawn/map/load resets and keeping
pending attacks out of save tables. Commands are tested to reject repeat swings
and placement while pending. Normal and UI-disabled/variable-FPS builds compile.

This is not animation/weapon-socket alignment, combat against players/enemies,
parry/block/stamina/XP, latency compensation or continuous collision. Windows
mode-2 timing acceptance is pending; accepted mode-1 damage tests need not be
repeated solely to validate this backend milestone.
