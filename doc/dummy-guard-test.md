# Training-dummy frontal guard: first defense foundation

This adds an optional **server-owned frontal guard** to the existing dummy-only
melee tests. It is not player blocking, a shield item, enemy AI or parrying.
The accepted unguarded melee modes remain the default.

## Host option and temporary rules

```text
set g_meleetestguard 1
```

Default 0, unarchived, never forced by launch configs. It applies to existing and
new `misc_heathen_dummy` contacts in mode 1 or mode 2; no map recompile or extra
model needed. Existing placement faces a new runtime dummy toward the requester
at placement time. Dummies **do not track you** when you walk around them.
Map-authored dummy facing continues to use its existing `angle` field; FGD gets
an explanatory comment, not a new key or entity class.

- The dummy guards a horizontal **120-degree front cone**, +/-60 degrees from
  its authoritative `s.angles[YAW]`, inclusive at the boundaries.
- Incoming bearing is the planar vector **from the dummy origin to the current
  attacker eye**, not camera position, chosen endpoint, attacker leg yaw or the
  particular fan sample that touched first. Vertical height is ignored by the
  guard calculation; the actual swing collision still uses pitch and 3D reach.
- A valid frontal contact logs `MELEE dummy=... guard blocked hp=100`. It does
  **not call T_Damage**, so no damage, damage sparks, knockback or death can be
  produced by that blocked contact. There is no dedicated block animation/sound
  or shield effect yet.
- Side/rear contacts outside the cone follow the existing 25-damage path. Only
  collision-eligible training dummies reach this decision; players and world
  geometry remain blockers but never become training attack damage targets.
- Nonfinite facing/origin-derived distance or a near-zero planar bearing has
  no usable guard direction and therefore does not block. This isn't protection
  against malformed assets, and it doesn't bypass normal collision eligibility.

## One decision per target per swing

Guarded contacts enter the same deduplication set as damage contacts. In timed
mode, turning/moving around a dummy or disabling guard **after it has already
blocked** cannot damage that same slot later in the active window. Start a new
swing after recovery to get a new contact decision. Different unhit dummies may
still be contacted later in the active window, using their own position/facing.

The guard decision is computed during collision collection, before damage for
that sample group is applied. It doesn't modify attack direction, pose, movement
or ordinary network angles. Global guard settings are read at contact time;
there is no client block/target/damage claim.

The timed completion line now separates damage attempts from blocks:

```text
MELEE timed complete: dummy hits=0 blocked=1 (players untouched).
```

`dummy hits` counts unique unblocked damage attempts, not guaranteed HP loss if
another existing protection such as godmode absorbs damage. `blocked` counts
unique guard rejections. No contact gives 0/0. With the default guard off, the
accepted timed damage arithmetic remains unchanged and `blocked=0` is appended.
Mode 1 reports zero dummy hits if its only contact was guarded; the preceding
block line explains why. Sample lines remain geometry-only, with unchanged color:
a clipped line touching a target is **not** proof of damage.

This is groundwork for a future defensive resolver, not final combat rules:
no stamina/guard break, timed parry window, player input, item ownership,
reflection, attack interruption or shield animation. No blanket invulnerability
or T_Damage-wide modification is added. Stock attacks against a damageable dummy
are outside this test path and do not consult this guard.

## Windows checkpoint: front block vs rear vulnerability

Close old games. Update and rebuild using your normal prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-guard-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-guard-guest
```

Stop on failure. No manual Meson setup or map editing is needed. If staging
reports a map/BSP receipt mismatch, recompile the saved map in the usual way
first. Use new runtime suffixes if these names already exist. Launch successful
snapshots host first:

```bat
start "" "C:\game projects\heathen\build-runtime-guard-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-guard-guest\launch-join.cmd"
```

Host console:

```text
set g_meleetest 2
set g_meleetestguard 1
set g_meleearcdebug 1
```

Attacking window, standing on a clear floor and facing open space:

```text
set cl_cameraaimdebug 1
cmd meleetarget
bind F10 "meleetest"
```

Only use F10 if you can temporarily replace its binding. Confirm `Melee dummy
placed: 100 HP...`; if placement reports blocked, use an open area as in the
accepted placement test. Wait a second, close the console and approach within
reach. This **new** dummy faces the position where you placed it from.

1. Aim at the dummy's upper body from the placement side and press F10 **once**.
   Wait for recovery, then open the console. Expect `guard blocked hp=100`,
   followed by `dummy hits=0 blocked=1`. No HP decrease/damage sparks from that
   blocked contact. The geometry lines may still appear.
2. Close the console. Walk around the dummy to its opposite side (don't place a
   replacement), turn to face it and approach within reach. Its facing is fixed.
3. Press F10 once and let the swing finish. Expect `hp=75` and a completion line
   with `dummy hits=1 blocked=0`, showing a rear hit rather than invulnerability.
4. Optional comparison: host `set g_meleetestguard 0` restores the accepted
   unguarded behavior without replacing the dummy. Wait for a **new** swing;
   disabling guard halfway through one doesn't clear that swing's contact set.

Please provide a front block result and rear-hit result for this new rule. No
need to repeat prior camera, four-hit destruction, line-visibility or pose tests.
If you get `dummy hits=0 blocked=0`, there was **no contact**, not a confirmed
block; approach/aim again rather than interpreting that as successful defense.

Cleanup: `cmd meleetarget clear` after recovery, restore your temporary F10 bind,
and turn host `g_meleetestguard`, `g_meleearcdebug` and `g_meleetest` back to 0.
The marker can be disabled with `set cl_cameraaimdebug 0`.

## Automated verification and limits

117 tests pass. New compiled tests exercise actual guard and sampler code with
mocked collision/damage imports: default-off behavior, front/side/rear, cone
boundaries, yaw wrap, vertical independence, invalid bearings, mixed blocked/
unblocked dummies, one block across nine samples/three active ticks, new-swing
reset, debug independence and ineligible player contacts. A real T_Damage/Killed
harness confirms blocked contacts skip damage/effects and disabling guard on a
new mode-1 attempt restores normal 25-damage behavior. Existing unguarded,
placement/cleanup, camera and pose regressions remain enabled.

Normal and UI-disabled/variable-FPS builds compile. No movement prediction,
stock weapon code, save format, network service, game assets or dependency added.
Blocked counts are transient attack state, cleared by existing lifecycle resets.
**Basic Windows directional-guard behavior is accepted.** Screenshots 99–100
show unblocked damage to HP 75 then 50, with `dummy hits=1 blocked=0`.
Screenshot 101 shows `guard blocked hp=50` and `dummy hits=0 blocked=1`:
the blocked contact preserves the already-damaged dummy's HP. The user confirmed
that attacking from the front produced a block and that the behavior was working
already. No code correction or repeat front/rear checkpoint is required.

The earlier host/guest-setting explanation was only a troubleshooting hypothesis,
not an established cause. This acceptance covers basic visible directional
behavior, not separate live verification of cone boundaries, simultaneous players,
packet loss, save/load or switching settings mid-swing. Player/enemy defense and
parrying remain future work.
