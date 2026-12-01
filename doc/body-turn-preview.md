# Local body-turn preview (opt-in, not split-body animation)

The user confirmed orientation values change as expected during movement after
Windows stationary screenshots showed matching client aim/body yaw. That accepts
the diagnostic baseline, not a completed turning or shading system.

## What this milestone does

`cl_bodyturnpreview 1` enables a default-off, unsaved local third-person mesh-yaw
experiment. `cl_bodyturnpreview 0` immediately restores the existing aim-facing
render transform on the next view. No restart or saved preference required.

- Standing: aim can vary within a soft +/-45-degree cone without turning the
  mesh. Outside it, the mesh catches up toward the edge at up to 180 degrees/sec.
  This is a soft threshold, not a hard angular clamp: rapid aim changes can
  temporarily exceed 45 degrees while the mesh catches up.
- Moving: horizontal snapshot speed >=5 units/sec makes the mesh turn toward
  aim at up to 360 degrees/sec. Strafing/backpedaling still face toward aim, not
  sideways/backward along velocity. This deliberately isn't directional legs yet.
- Yaw takes the shortest path across 0/360; exactly 180 chooses the negative arc.
- Only the local player render entity's yaw is overridden. Eye aim, shoulder
  camera, predicted player angles/origin, server aim, hitboxes and physics are
  never written. Existing pitch/roll and stepped animation preference are intact.
- The orientation overlay captures this final mesh yaw, so BODY-AIM now exposes
  the preview's visual lag instead of always being zero.

The placeholder is a single MD2 mesh. **The whole figure and its attached model
turn together**; the head/torso do not counter-rotate to keep looking along aim.
There is no foot planting, leg-specific yaw, turn animation, new skeleton,
networked body pose or attack alignment. This preview tests turn math/state only;
it must stay opt-in until real split-body pose and combat alignment work exists.
Remote players retain the existing server-facing model. This is not synchronized
co-op body orientation and doesn't alter another client's camera preference.

## Lifecycle and limits

Uses client view time, not per-call or wall-clock increments; repeated/paused
views do not advance the mesh turn. Each update uses at most 100 ms. Invalid/dead/
spectator/first-person/demo views disable transient state. Enabling/reentering
starts at aim; rewind, >250 ms view gaps, POV changes, >128-unit origin jumps,
invalid old snapshots or changed player teleport flags reset to aim rather than
sweeping from stale state. Smaller event-only teleports without a changed flag
are not specifically detected in this visual experiment. Normal level changes
clear the enclosing client state. There are no allocations, traces, input edits,
network messages or per-frame console output.

Snapshot speed can lag predicted movement, just as SNAP MOVE is explicitly
labeled in the diagnostic. This can briefly delay switching between moving and
idle turn rates. Animation frame selection is not changed. Player overbright
shading, the unknown map key `'1'`, and sky seams/lighting are separate open issues.

## Windows test

Close the game, then in the existing Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfigure or map edit is required for this client-only change. Stage
with a fresh name using the last successfully compiled map:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-bodyturn-host
```

If it reports a map/BSP receipt mismatch, stop and recompile the saved map first:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
```

Only after SUCCESS, retry staging. Don't edit/save between compile and stage.
Only launch after successful staging (use a new suffix if the runtime name exists):

```bat
start "" "C:\game projects\heathen\build-runtime-bodyturn-host\launch-test.cmd"
```

In console, enter separately:

```text
cl_orientdebug 1
cl_bodyturnpreview 1
```

1. Look level so the full figure is visible. Stand still, then turn aim a little:
   CLIENT AIM changes while DRAW BODY can stay still; BODY-AIM becomes nonzero.
2. Turn farther: body follows gradually. After settling, idle lag should be at
   most approximately 45 degrees. Fast turns may briefly exceed that threshold.
3. Walk, strafe and backpedal: once SNAP MOVE reports movement, body catches aim
   faster, settling near BODY-AIM zero. Movement/camera must feel unchanged.
4. Turn across 359/0: the mesh must take the short route, not spin a full circle.
5. Disable `cl_bodyturnpreview 0`: body immediately matches aim again.
6. Reenable, die/respawn or switch first/third person: no stale long rotation.
7. Host/guest toggles remain independent; no claim remote models show this pose.

Send one standing offset and one moving screenshot or a short clip. This
milestone's Windows local visual acceptance is complete: the user confirmed all
listed local turn behaviors and changing debug values worked as described, with
a follow-up screenshot. Remote pose synchronization remains out of scope.
Disable anytime to return to
old rendering. Next work can build on confirmed turn behavior; no automatic
promotion of this preview to the default is intended.

## Automated verification

85 tests pass including actual extracted C turn/update code with real client
structs: idle cone, bounded speed, shortest wrapping, split time steps, unchanged
aim, zero-dt repeated views, movement velocity, rewind/gaps/POV/origin/flag resets,
disable/re-enable, death, spectator, demos, invalid frames and nonfinite aim.
Source checks cover local player/model gating, diagnostic capture after override,
view-update order and unsaved default-off registration. These are not a substitute
for live animation/camera/co-op checks.

No game DLL/entity/map behavior changes; `game.fgd` is unchanged in this milestone.

## Follow-up: optional split draw adapter

The [split-body prototype](split-body-preview.md) reuses this controller for
lower-body yaw and submits separate generated upper/lower meshes. It requires
both preview toggles. It does not replace this whole-body fallback or implement
a general skeletal rig system, directional leg animation or synchronized remote
poses. Final models need a compatible rig/animation pipeline, not these box files.
