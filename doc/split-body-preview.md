# Local yaw-only split-body prototype

## Why build this before final character art?

The reusable work is separating eye aim, torso facing and lower-body facing,
turn rates/limits, animation choices and eventually authoritative multiplayer
pose state. Box art makes those rules cheap to test before investing in a rig.
The boxes themselves are disposable, as is this prototype's MD2-specific draw
adapter. It is not a mandate to cut every future character into two MD2 files.

A final character needs a compatible authoring/runtime setup: usually a skeleton
with pelvis/spine/head bones and animation blending or a deliberate modular mesh
system. A normal one-piece MD2 cannot bend its torso independently merely by
setting an entity angle. Custom assets will still need correct scale, axes,
root/pivots, normals, animation mapping and attachment validation. Compatible
characters can share turn rules; their art/rig setup is model-specific. We have
not implemented a general rig importer or upper/lower skeletal blend mask yet.
Don't make final animation/export decisions based only on these box files.

## This milestone

Requires both unsaved, default-off toggles:

```text
cl_bodyturnpreview 1
cl_splitbodypreview 1
```

`cl_bodyturnpreview` supplies the accepted lower-body turn state. With the second
toggle on, the default local third-person placeholder draw is replaced with:

- `players/heathen_preview/lower.md2`: two legs, yaw = body-turn state.
- `players/heathen_preview/upper.md2`: torso/head/arms, yaw = pre-camera client aim.

Both use the same original skin, player-root coordinates, 198-frame mapping,
standing/crouched poses and locomotion timing as the full placeholder. At equal
yaw their decoded position/normal multisets exactly reconstruct the full figure.
They retain the corrected hard face normals. Each upper/lower pair uses the
current entity's frame, oldframe, backlerp, origin/oldorigin, alpha/fade and scale.
Both parts have pitch/roll zero to avoid opening a pitch seam at the waist. This
is **independent yaw only**, not free torso pitch, head tracking or skeletal skinning.

While standing, torso follows small aim changes and legs can stay still. Outside
the soft 45-degree lower-body cone the legs catch up. While moving, legs turn
back toward aim faster, as in the prior experiment. Strafing/backpedaling do not
yet point legs along the velocity; they still animate the same forward cycle.
Debug DRAW BODY / BODY-AIM describes the lower-body yaw, not the torso. CLIENT
AIM describes torso yaw here. The HUD is not a server pose report.

## Safety/scope

Only local third-person normal/default-body draws are replaced. Any nonzero
entity effects (including shells), beam/disguise flags, missing split models,
out-of-range frame numbers or nonmatching base model fall back to the existing
full-model draw. Existing first-person/death/demo/spectator invalidation in the
body-turn controller applies. Missing registrations are attempted once per
refresh, not every frame. Level clear/renderer preparation invalidates handles.

Assets are recognized by the reserved `players/male/tris.md2` registration, **not
by inspecting geometry**. Only use this toggle with our bundled generated box
placeholder. If you overwrite that path with custom art, turn this preview off;
it is not an automatic replacement system for arbitrary characters/skins.
Skin overrides are not proof that the mesh is compatible.

No extra full-body copy is drawn when split succeeds. Linked models/effects keep
their existing code path; no independent weapon socket/aim alignment is provided.
The tiny embedded compatibility weapon is still nonfunctional. Remote players
keep their full model and existing server-facing orientation. No networked pose,
server aim, hitbox, collision, prediction, input, damage or game entity changes.
No C entities were added/modified; FGD is unchanged.

This is not a final waist seam: rigid boxes can expose corners or intersections
when yaw differs. Rapid aim changes can temporarily exceed the soft cone. With
current differing bounds, upper and lower can sample slightly different light.
Foot planting, directional strides, articulated knees and attached combat art
remain future work. Bright-light saturation is unchanged. The one-shot lighting
report matches the full default body only; turn split off to use that report.

## Windows check (local preview accepted)

Close the game; update and compile the new client in the usual build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfiguration/map edit is needed. Stage a new snapshot; staging
regenerates the split assets as well as the full fallback model:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-splitbody-host
```

Stop on failure. If the map/BSP receipt differs, recompile the saved map first
with the existing build_test_map.py command, wait for SUCCESS, then stage. Use
a fresh name/suffix if it exists; don't modify old snapshots.

Only after successful staging:

```bat
start "" "C:\game projects\heathen\build-runtime-splitbody-host\launch-test.cmd"
```

Enter separately in the game console:

```text
cl_orientdebug 1
cl_bodyturnpreview 1
cl_splitbodypreview 1
```

1. Look level, stand in moderate light and make small horizontal aim changes:
   shoulders/head turn while feet initially keep their heading. BODY-AIM varies.
2. Turn farther: legs gradually follow. No full duplicate figure should remain.
3. Walk/strafe/backpedal: leg yaw catches up to aim. Movement/camera should feel
   identical. Sideways/backward-specific animation is not expected yet.
4. Crouch and walk: upper/lower remain at the same player root, both change to
   crouched frame ranges. Inspect for gross vertical separation or missing parts;
   rigid box corners at an angled waist are a known limitation, not final art.
5. Try F6 camera fade near a wall and stepped poses 0/1: both pieces should fade
   and use consistent animation timing. Keep global lighting unchanged.
6. `cl_splitbodypreview 0` restores the full figure while preserving the previous
   whole-body-turn preview. `cl_bodyturnpreview 0` also disables the split effect.
7. Reenable both after a level reload or renderer restart: no stale model handles.

The user subsequently supplied bright/shadow screenshots with both preview
toggles enabled and confirmed "it's all good" in response to the local test.
This accepts the local split-body prototype. The still images alone do not
establish every animation transition, renderer restart or co-op result; no
separate detailed fade/restart report was supplied. No further repeat captures
are requested for this baseline. Remote synchronized split pose is not claimed.

## Verification

92 automated tests pass. New asset tests compare every one of the 198 upper/lower
poses against the full model, including normals, indices and waist-plane alignment.
Actual extracted C helper tests mock registration/draw submission and verify
local-only guards, exact transform/alpha/scale/frame copies, two draws on success,
caller immutability, cached registration, missing-model/frame/special-effect fallback
and default-off registration. Source checks confirm refresh reset and replacement
only after existing camera-alpha processing. Local Windows acceptance is recorded
above; detailed renderer-restart/fade and remote co-op checks are not inferred
from still images or automated tests.

## Follow-up: directional lower-body planning

The separate [leg-motion preview](leg-motion-preview.md) adds a third default-off
toggle, four directional lower pose banks and grounded snapshot-based planning.
With that toggle off, this accepted two-toggle behavior remains unchanged.
It is still a local box-art adapter, not the final character rig/animation format.
