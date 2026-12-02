# Optional grounded dummy knockback

Host `set g_meleetestpush 1` enables a conservative training-dummy shove after
an unblocked training contact actually reduces HP. Default 0, unarchived; launch
configs never enable it. Both instantaneous mode 1 and timed mode 2 support it.
No player knockback, stock weapon change or sword-model collision is implied.

## Rules

- A surviving damaged dummy receives a horizontal velocity of 120 units/second,
  away from the current server attacker eye to its center. Camera position, leg
  yaw and client-provided endpoints cannot determine displacement. Near-zero or
  nonfinite planar directions produce no impulse.
- This training impulse replaces existing momentum rather than adding to it.
  Multiple simultaneous hits cannot stack into an uncontrolled launch. Timed
  attack dedup means the same swing cannot renew momentum on later samples.
- The frame loop updates dummies once after all clients' timed samples and before
  pose messages. With no blocker on a level floor, linear damping of 240 units/
  second squared gives movements 12, 9.6, 7.2, 4.8, 2.4: **36 units total** over
  five 10Hz ticks. It does not replay skipped ticks.
- Each moving step first traces the entire dummy box using MASK_PLAYERSOLID,
  ignoring only that dummy. World/brush geometry, players and other solid boxes
  block it. Embedded or partial sweeps cancel the whole step and clear momentum;
  the dummy is not teleported to a partial trace endpoint or slid around corners.
- A second full-box trace checks walkable world/brush support within 8 units
  below the candidate. Void, steep/nonwalkable support, an embedded trace or a
  player's head cancels movement. A gentle downhill step is supported. This is
  a conservative grounded shove, **not** stairs, jumping, gravity, full-footprint
  ledge balance or a general-purpose dynamic rigid body. Upward slopes/steps can
  stop the horizontal sweep. Moving a supporting platform away does not make
  the original static dummy fall.
- No retail water-impact sounds, touch/think callbacks or new save fields are
  introduced. Dummies remain MOVETYPE_NONE and retain FL_NO_KNOCKBACK so stock
  T_Damage knockback stays disabled. The training resolver alone requests this
  motion after HP loss; T_Damage itself is unchanged.
- Guarded contacts, a godmode/protected contact with no HP loss, dead/freed
  targets and non-dummies receive no new impulse. A block doesn't cancel momentum
  from an earlier successful hit. Killing a dummy never launches a freed edict.
- Disabling push or melee mode, intermission, invalid/nonfinite momentum,
  vertical velocity, >120-unit speed or an invalid target movement/solid type
  clears momentum at the next update without tracing/moving. Resting dummies
  use no movement traces. Players, sword previews and unrelated props are ignored.

Momentum uses the existing edict velocity field; no new serialized field or
callback. If a save is restored with push and melee still enabled, a valid saved
velocity may finish its remaining bounded shove. Dedicated live save/load
acceptance is not claimed. Clear, disconnect and map reset retain existing dummy
cleanup behavior. Normal replicated entity positions carry the movement.

## Optional in-game exercise (not a development blocker)

Update/build/stage fresh host and guest snapshots using the existing documented
workflow. No map edit, model import or art completion is needed. Host console:

```text
set g_meleetest 2
set g_meleetestguard 0
set g_meleetestpush 1
```

Place a dummy on clear level floor (`cmd meleetarget`), approach within reach and
use the existing melee-test binding once. Expect normal 25 damage and a short
backward slide that comes to rest. A further press is a new attack after recovery.
Near a wall the shove may stop early or not move at all; it must not pass through
it. Near an unsupported edge it should refuse that step rather than launching.
Re-enable the accepted front guard to compare: a blocked contact gives no new
shove. Side/rear damage can still shove. Disable with `set g_meleetestpush 0`.

No repeat of accepted basic guard/camera/pose tests is requested. Live Windows
movement/edge behavior is not yet accepted; this is a default-off follow-up.

## Automated coverage

Compiled actual-C sampler/update regressions cover default off, exact decay and
36-unit bound, no resting traces, box/mask/pass entity, partial/embedded blockers,
void/steep/player/nonexistent support, world and brush support, gentle downward
steps, gates/intermission/death/corruption, guard rejection, kill/free safety,
nonstacking impulses, player/other-prop isolation and timed dedup while moving.
The actual T_Damage harness also checks that godmode causes no shove and a
surviving 25-damage hit produces the bounded impulse without changing stock
knockback flags. Mock collision tests aren't live BSP/network acceptance.

Verification: 128 tests run (127 pass, one optional Blender test skipped), normal
and UI-disabled/variable-FPS builds pass. Push, actual damage/free, guard and
timed-state C harnesses pass ASan+UBSan. Windows shove acceptance remains pending.
