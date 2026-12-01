# Local four-way leg-motion prototype

Builds on the user-accepted yaw-only split preview. This is opt-in visual work,
not a change to movement, hitboxes, combat, server aim or remote player poses.
No entities/C game code/FGD/protocol changes. Previous two-toggle preview is
unchanged when `cl_legmotionpreview` is off (default, unsaved).

## Behavior

Requires all three toggles:

```text
cl_bodyturnpreview 1
cl_splitbodypreview 1
cl_legmotionpreview 1
```

- Torso follows pre-camera client aim as before.
- With horizontal snapshot speed >=5 units/sec **and PMF_ON_GROUND**, select a
  forward/backward/left/right bank relative to aim. This uses observed velocity,
  not keys or a claim of predicted movement. Knockback/external motion can affect it.
- Retain a bank until motion is over 55 degrees from that bank's center. On
  switching, choose the nearest cardinal sector (nominal boundaries 45/135
  degrees). This 10-degree hysteresis prevents chatter at diagonal boundaries.
- Lower-body target yaw is movement yaw minus the chosen gait's direction,
  limited to +/-45 degrees from aim. Existing moving turn rate (360 degrees/sec)
  catches up gradually. Cardinal strafing therefore sidesteps rather than turning
  the legs 90 degrees away; diagonals can angle the lower body while torso aims.
- At rest, retain the accepted soft idle turn cone. Clear movement-bank planning
  on idle/air/invalid/reset paths. In the air no directional walk plan is active.
- Lower locomotion frames use the selected bank. If a stale walking frame arrives
  while idle/in air, replace it with standing/crouched neutral (0/135). This is
  not a new jumping/falling animation. Non-locomotion frame slots are not remapped.

The orientation overlay (`cl_orientdebug 1`) adds **LEG PLAN** with the bank name
or IDLE/AIR. It is the controller plan, not confirmation a compatible split mesh
was rendered or a server-approved action. BODY-AIM still describes lower-body yaw.
Because velocity is a snapshot, expect a short delay versus predicted input.

## Assets and animation

The generator adds original `players/heathen_preview/legs4.md2` with four banks
of the existing 198-slot contract, in order forward/backward/left/right (792
frames total, below the engine's 1024-frame MD2 limit). Only walk slots 40..45
and crouch-walk slots 154..159 have directional foot translations. Other slots
repeat their existing poses. No new game animation numbers are transmitted.

- Forward keeps original X step. Backward reverses its X travel with the same
  lifts. Left/right use +/-Y steps instead of X. Box sizes, normals, standing/
  crouched heights and lifts remain unchanged.
- Side swing is limited to one unit because these wide box legs have only a
  two-unit gap; opposing phases must not cross. The result is deliberately subtle
  and not production foot planting or a fully articulated stride.
- Remap current and old lower frames into the **same bank**. Entering a walk range
  from another animation uses the current pose rather than morphing from an
  unrelated slot. Upper frames never receive bank offsets.
- Preserve backlerp and the stepped-pose preference. Direction changes can still
  pop, and lower turning can temporarily lag the selected gait; there is no
  cross-bank animation blending or stride-speed scaling in this prototype.
- Upper arm swing retains its previous animation; it doesn't yet mirror every
  lower bank. Knee bending, planted feet, weapon sockets and final rigs remain
  future authoring/runtime work, not promises of these boxes.

The directional model is lazily registered once when requested. Missing asset
falls back to the accepted nondirectional split lower model; unsupported/full-body
cases keep the existing split-preview fallback rules. Level/renderer preparation
clears the cached handle. Turn this prototype off for custom art replacing the
reserved male placeholder path; it does not inspect arbitrary models for support.
No automatic default promotion. No global brightness or skin-color changes.

## Windows test (local behavior accepted)

Close the game, then update/build in the Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfigure or map edit needed. Stage a fresh snapshot (regenerates the
new lower model); stop on error and don't launch an old snapshot accidentally:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-legmotion-host
```

If the map/BSP receipt differs, recompile the saved map using build_test_map.py,
wait for SUCCESS, then stage. If the runtime name exists, use a fresh suffix in
both stage and launch commands. After successful staging:

```bat
start "" "C:\game projects\heathen\build-runtime-legmotion-host\launch-test.cmd"
```

Enter separately in the game console:

```text
cl_orientdebug 1
cl_bodyturnpreview 1
cl_splitbodypreview 1
cl_legmotionpreview 1
```

Close console and look level in moderate light:

1. Forward: LEG PLAN FORWARD; existing stride.
2. Backpedal: BACKWARD; feet travel along X in the opposite direction, torso
   continues aiming forward. No whole-figure 180-degree flip.
3. Strafe left/right: LEFT/RIGHT; subtle lateral foot swing rather than forward
   stride. Legs/torso remain roughly aim-facing for exact cardinal strafing.
4. Diagonal movement: lower body can angle relative to torso, then settle. Slowly
   changing direction near a boundary should not make the bank flicker rapidly.
5. Stop: IDLE/AIR, no leftover directional step. Jump: no directional walk plan
   while snapshot says airborne; landing resumes a bank when moving.
6. Repeat forward/back/side checks while crouched. Check gross pose alignment;
   rigid waist corners remain known split-box limitations.
7. Compare `cl_player_stepframes 0` and `1` briefly; restore your chosen setting
   (default 1). Travel should remain identical and only pose cadence changes.
8. `cl_legmotionpreview 0` restores the previously accepted split behavior.
   Existing split/body toggles also retain their disabling behavior.

The user confirmed "everything is correct" in response to the requested
forward/backward/strafe/diagonal/crouched behavior checks. This accepts the local
four-way leg-motion milestone on Windows. No repeat capture is required for this
baseline. This is user-reported acceptance, not a separately measured animation
quality or network test. Remote synchronized directional poses are not implemented.

## Automated verification

95 tests pass. Actual extracted planning math checks cardinal modes, diagonal
hysteresis, wrap, and bounded target yaw. Actual update tests verify all-toggle,
ground and speed gating without writing aim; existing turn lifecycle tests remain.
Actual render-helper tests verify directional lower frame mapping and fallback,
upper frame isolation, alpha/backlerp preservation and no duplicate full body.
Decoded assets verify all 792 frames, MD2 limits/indices, sign/direction of travel,
no lateral box crossing, and unchanged lifts/normals. Frame-remap tests cover
walk/crouch/idle/non-locomotion ranges and stepped interpolation.
Normal and UI-disabled/variable-FPS builds compile. Local Windows behavior is
user-accepted as recorded above; automated checks and local acceptance are not
proof of final animation or multiplayer quality. All preview defaults remain off.

## Next co-op foundation

The [server pose baseline](server-pose-baseline.md) reuses the accepted pure math
in the game DLL with server-owned inputs. This private state/report is not yet
snapshot transport or remote split rendering. All local preview defaults and
existing aim-facing network fields retain their previous meaning.
