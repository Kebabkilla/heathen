# Eye-ray diagnostic: first aiming foundation (no combat)

PR #5 merged the tested pose/collision/frame-style work. This next client-only
milestone makes the distinction between player aim and shoulder-camera framing
visible before introducing weapon damage or independent body/legs.

## Source audit: current authority boundary

- `ClientThink` in `src/game/p_client.c` runs authoritative pmove from usercmds
  and stores its view angles in `client->v_angle` / `ps.viewangles`.
- `ClientEndServerFrame` in `src/game/p_view.c` currently ties entity yaw to
  `v_angle[YAW]`. Body/leg independence is not implemented yet.
- Weapon routines in `src/game/p_weapon.c` use view direction and projected
  weapon offsets. The existing optional `aimfix` in `P_ProjectSource` traces
  from the server eye and can adjust muzzle direction toward that result.
  It does not know the local shoulder camera or its menu drafts.
- `CL_CalcViewValues` builds a predicted/interpolated player eye/view direction.
  `CL_FinishViewValues` then builds the rendered first/third-person camera.
  The shoulder path changes rendered origin/pitch/orbit, not command angles.

This milestone does NOT change any of those server rules. It does not claim
that client eye rays equal server weapon impacts: prediction, view bob/offsets,
snapshot timing, actors, weapon muzzle offset, spread and projectiles differ.

## Opt-in diagnostic

```text
cl_aimdebug 1
```

Default is 0. It is not archived or sent to the server. A yellow dot marks the
client eye ray's first **world or solid brush-model** hit, projected into the
actual rendered camera/FOV. A label says:

```text
EYE RAY DEBUG - WORLD ONLY / NO DAMAGE
```

This is not a center-screen crosshair or an authoritative hit/target marker.
It does not perform attacks, modify health, or select targets on other players.
Attack bindings remain absent in the diagnostic config. Do not enable combat
merely because the dot is visible.

Implementation:

1. After `CL_CalcViewValues`, before shoulder offsets, trace 8192 units from the
   current eye along its forward direction. Use a point trace against SOLID /
   WINDOW contents via the existing interpolated world/bmodel helper. Player
   and other alias-model bounding boxes are intentionally not included.
2. Reject start-solid/all-solid/no-hit results. Move the displayed point 0.25
   units off the hit surface along its normal to avoid endpoint self-occlusion.
3. After camera placement, test visibility from that camera to the display point.
   Reject blocked/embedded results instead of drawing through foreground geometry.
4. After `V_RenderView`, project with final refdef origin, angles, viewport and
   both FOVs. Reject points behind, off-screen or too near the viewport edge.
   Draw a small yellow/black dot and the diagnostic label without enabling the
   stock HUD. It works even when `scr_draw2d 0` / `crosshair 0` are in the test cfg.

At fixed player eye/angles, camera sliders change projection/visibility, not the
chosen eye ray. In first person, the dot is approximately centered (apart from
camera kicks/nudges and surface offset). In shoulder view it can move away from
screen center, especially near walls. That parallax is why simply centering a
crosshair is not an aiming implementation.

No marker can mean no world hit, blocked line of sight from the camera, an
invalid/embedded trace, dead/spectator/frozen state, or an off-screen point.
The label alone does not imply an error. The camera visibility check also ignores
alias actors, so this is not a general renderer visibility or target-occlusion
system. Brush geometry is interpolated; server collision timing can differ.

Turn off with:

```text
cl_aimdebug 0
```

No changed server/game, prediction, protocol, FGD/entities, map or Meson sources.
Only client main/state, entities, screen, tests and docs change. No new assets,
dependencies, weapon visuals, sounds or settings format.

## Windows build and live check

Quit both games. In the x64 Native Tools Command Prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --name build-runtime-aim-host
python tools\stage_runtime.py --name build-runtime-aim-guest
```

Compilation is required. No Meson reconfiguration or map rebuild is needed.
Stop on build errors. Existing snapshots keep their old executable; fresh
snapshots start at the usual camera defaults and preserve old runtime folders.

Launch host, wait for the room, then guest:

```bat
start "" "C:\game projects\heathen\build-runtime-aim-host\launch-test.cmd"
```

```bat
start "" "C:\game projects\heathen\build-runtime-aim-guest\launch-join.cmd"
```

1. On the host, enable `cl_aimdebug 1`, close the console, and look at a nearby
   wall. Expect the label and a small yellow point. Aim up/down/left/right.
2. Without moving/turning the player, open F6 and adjust distance/height/side.
   The eye-ray point should remain on the same world spot, but shift on screen
   as camera framing changes; geometry can hide it. Cancel to restore framing.
3. Compare first person with `cl_thirdperson 0`, then restore 1. The marker should
   be approximately centered in first person, offset in third person near walls.
4. Move near the column/wall and look toward it. The ray must stop at the first
   blocking world surface, not select the far wall through it. If another
   obstacle blocks the camera's line to the selected point, the dot should hide.
5. Crouch/jump: the eye ray should follow the eye rather than stay at standing
   height. Note any clipping/flicker with a screenshot and position/settings.
6. Enabling/debugging on the host must not enable it for the guest or pause the
   world. The guest can enable its own display. Other players are not ray targets.
7. Turn off with 0; movement, animation, camera menu and normal HUD defaults
   should be unchanged. Normal fresh launch starts with the diagnostic off.

The user reported good world response and perspective changes on Windows and
supplied screenshots of the marker with different camera framing/menu views.
That confirms the basic visual/parallax check. Detailed foreground-obstruction
and per-client enable/disable checks remain distinct acceptance items; no
server-hit accuracy is inferred from these screenshots. The next PR checkpoint
can include those checks and the separate selectable-map tooling. See
`sandbox-map.md` for authoring geometry to exercise corners and low clearance.

## Tests and next authority work

The actual capture/visibility/projection functions are compiled in a C harness
with real client/render types and controlled collision results. Checks cover
pre-camera eye origin/direction, post-camera visibility, disabled/stale/invalid
states, embedded/no-hit/occluded results, FOV/viewport/yaw projection and behind/
off-screen/invalid rejection. Source checks verify call order, default-off flags,
HUD independence and no attack binding. The full existing suite remains enabled.
These are not real BSP, visual, network or server weapon tests.

The next [non-firing server aim check](server-aim-check.md) now reports server-eye
intent and fixed sample-origin clearance on demand. It is separately host-gated,
includes shot-blocking actors, and still does not implement a weapon/damage path.

Before an actual aiming/combat change: choose whether the reticle represents
player-eye intent (as this diagnostic does) or a camera-center target. Server
code must validate the accepted eye/weapon origin and trace muzzle clearance;
never trust a client-provided hit, target point or damage value. A camera-visible
position behind cover is not permission to shoot through it. Independent body/
leg yaw must not silently redirect authoritative aim or break pmove prediction.

## Subsequent targeting decision

The user has now selected **camera-first targeting**, not eye-direction targeting.
See [the camera-first checkpoint](camera-first-targeting.md) for the bounded
preference request, server camera reconstruction, independent character-path
obstruction check and optional cyan center marker. This older eye diagnostic
retains its original meaning; it is not silently converted into a camera reticle
or an authoritative attack validator.
