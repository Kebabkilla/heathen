# Stepped player mesh poses, smooth network movement

The user verified the original standing/crouched locomotion cycles on Windows,
including local/remote visibility and the hidden linked-placeholder correction.
This client-only milestone supplies the intended snappy frame style without
using `cl_nolerp` or changing movement prediction/network tick rates.

## Behavior and scope

`cl_player_stepframes` is a local archived cvar, default **1**:

- **1:** player mesh poses advance discretely. The client passes the current
  model-frame index as both `frame` and `oldframe` to the renderer, selecting
  its existing static-pose path instead of blending different vertex poses.
- **0:** retain inherited player pose blending. Useful for comparison.

The setting applies to all player characters viewed by this client, local and
remote. It is not an instruction to another player's client. It has no cheat,
userinfo or serverinfo flag; normal clean-exit config saving applies. Diagnostic
startup configs do not force it. The Camera menu does not edit this preference.

Only the previous mesh-frame index changes in the temporary render entity.
`origin`, `oldorigin`, angles, `backlerp`, alpha, flags, scale, prediction and
server entity/frame state are untouched. Keeping the blend factor intact avoids
repurposing a field also used in rendering/interpolation paths. The engine still
selects authoritative frame numbers/cadence; this change does not create an
independent animation clock or speed-matched gait.

The hook is inside the player-model skin branch of `CL_AddPacketEntities`, after
normal frame/interpolation setup. Non-player models/beams/effects do not call it.
The player's duplicated shell and linked model copies inherit the same selected
pose frame, as they already share the temporary player render entity. First-person
view-weapon animation is separate and unchanged. No global renderer switch,
`cl_nolerp`, rate or camera setting is modified.

Files: `src/client/main.c`, `client.h`, `entities.c`, tests and docs. No server/game,
pmove/prediction, protocol, FGD/entity, map or Meson source-list changes; no new
dependencies. The renderer itself is unchanged. This should work with either UI
build setting and with or without variable-FPS code, since the hook runs after
that optional setup. Existing limitations of the simple block-model gait remain.

## Build and stage on Windows

Close both games. Use the x64 Native Tools Command Prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

**Compilation is required:** this is no longer an asset-only update. No Meson
reconfiguration or map recompile is needed for this milestone. Stop on errors.
Stage fresh snapshots so they contain the new executable:

```bat
python tools\stage_runtime.py --name build-runtime-step-host
python tools\stage_runtime.py --name build-runtime-step-guest
```

Start host, wait for the room, then start guest:

```bat
start "" "C:\game projects\heathen\build-runtime-step-host\launch-test.cmd"
```

```bat
start "" "C:\game projects\heathen\build-runtime-step-guest\launch-join.cmd"
```

Existing runtimes remain unchanged and fresh ones start default preferences.
Choose a new suffix if a name already exists; never overwrite old snapshots.

## Acceptance checks

1. Move and crouch/move on both clients. The limbs should step through defined
   poses rather than morphing between them. Crouch/stand transitions are also
   discrete now. This is intentional for the snappy style, not a networking fix.
2. Observe from the other visible window. The figure's overall translation and
   turning should retain their previous smoothing; only limb/body pose shape
   changes discretely. Existing focused/background FPS differences still apply.
3. In the guest console, compare:

   ```text
   cl_player_stepframes 0
   cl_player_stepframes 1
   ```

   Only that client's view of player animations should change. The host should
   retain its own choice. No cheats or map restart is needed. Keep `cl_nolerp 0`
   and `cl_predict 1`; do not try to implement pose stepping by disabling them.
4. Check turning, jump/landing, idle, crouch return, camera-wall collision and
   F6 menu operation. Placeholder jump/attack/death art is still not implemented.
5. Quit the guest normally after setting 0, relaunch the SAME guest runtime and
   query the cvar to verify it saved. Restore 1, quit normally to save baseline.

The user completed the Windows 0/1 visual comparison: 0 looks smooth, 1 looks
jittery, while player speed is unaffected and motion is identical. This confirms
the intended mesh-pose versus travel distinction, not approval of final animation
quality. The simple six-frame block-model cycle makes the stepped cadence obvious.
No preference/default change was requested. Per-viewer setting isolation and
save/relaunch of this particular cvar remain separate acceptance checks; do not
infer those from the visual comparison.

The tested pose/collision/frame-style work was merged as PR #5 with the
remaining checks and final-art limitations documented. The next
[eye-ray diagnostic](aim-debug.md) is a separate non-firing client milestone.

## Automated verification

Tests compile the actual helper against real render-entity types. Across idle,
walk, crouch and end-of-model frame indices and multiple blend fractions, the
helper must leave every render-entity byte unchanged except `oldframe` when
stepping is enabled; disabled mode must leave everything unchanged. Source-level
checks cover the player-only call site after optional animation setup, archive-
only default registration, and no launch-config override. Existing camera math,
collision aggregation, menu lifecycle and asset tests remain in the full suite.
Linux client/dedicated/game builds pass with UI enabled (default fixed-FPS
configuration), and with UI disabled plus variable-FPS enabled. Those are
compile/link checks, not rendering validation. These tests do not replace real
drawing, packet-loss, latency or Windows save/reload tests.
