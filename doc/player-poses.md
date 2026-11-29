# Original placeholder: standing and crouched poses

The camera/input baseline passed on Windows: wall/column and extreme framing
checks show no reported sticking or flashes, and entering the menu releases
held movement. This next milestone addresses the earlier standing-looking
figure while crouching, without changing movement or camera behavior.

## What changes

`tools/generate_runtime.py` still creates original six-cuboid MD2 geometry with
198 frames and shared vertex/triangle topology. It now supports per-frame box
poses. All model coordinates/poses remain generated originals; only the existing
frame-number contract is followed, not any retail animation geometry.

- Standing pose: frames 0..134 and 178..197, unchanged bounds
  **(-7,-15,-24) to (7,15,32)**.
- Compact crouch pose: frames 135..177, bounds
  **(-7,-15,-24) to (7,15,4)**. Z is halved about the feet at -24.
- Both keep +X forward, Y lateral, +Z up, the same six ordered boxes and the
  same triangle winding. Feet do not move below or above their standing level.
- Original textures/font, camera preferences and protocol paths stay unchanged.
- After the first Windows test revealed a small pole above the crouched head,
  the required linked `weapon.md2` compatibility box moved from z 0..8 to
  **(-2,-3,-9) .. (2,3,-5)**, strictly inside both torso poses. The engine still
  draws the default linked model with `cl_vwep 0`; that setting controls weapon
  variants, not blanket attachment visibility. This is not a functional weapon
  or an aiming change. Its corrected containment needs the fresh-snapshot
  visual check below.

The existing `G_SetClientFrame` in `src/game/p_view.c` already selects crouched
idle (135..153) and walk (154..159) frames based on the authoritative duck flag.
Crouched attack/pain/death slots (160..177) use the same compact pose for now.
Standing and crouched ranges each repeat their one pose: this is **not** a walk,
attack, death or skeletal animation system. The compact figure is deliberately
simple/squashed diagnostic art, not an anatomically final crouching character.

No C, server state, pmove/prediction, FGD/entity, map, Meson, dependency or runtime
launch-config changes. `PM_CheckDuck` keeps the existing crouched bounds and
viewheight. Visual correspondence does not prove low-ceiling collision; that
requires a dedicated fixture later. Standing/ducked interpolation remains the
existing renderer behavior. Do not disable remote network smoothing to make
art look snappy; final stepped animation policy is a separate milestone.

## Update and test on Windows

Close both old test games. From the checkout root:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
python tools\stage_runtime.py --name build-runtime-pose-host
python tools\stage_runtime.py --name build-runtime-pose-guest
```

If your build already includes the working Camera menu, **no engine rebuild,
Meson reconfiguration or map compile is needed** for this asset-only change.
Otherwise follow `camera-menu.md` first. Fresh runtimes deliberately do not
import old saved camera settings; defaults remain 80 range / 16 height / 20 side.
Older runtimes retain their original identical-frame models.

Start the host, wait for the room, then start the guest:

```bat
start "" "C:\game projects\heathen\build-runtime-pose-host\launch-test.cmd"
```

```bat
start "" "C:\game projects\heathen\build-runtime-pose-guest\launch-join.cmd"
```

Test on the ground (the existing game uses jump frame ranges in the air):

1. Hold Ctrl: your figure should become visibly shorter, with feet still on the
   floor. The eye/camera already lowered before this update; now the art changes.
2. Release Ctrl in open space: it should regain its standing pose and height.
3. Hold Ctrl and move: it should stay compact. No leg-stepping cycle is expected.
4. Repeat for the guest. Each player should see the other's corresponding pose.
   A brief network/interpolation transition is not a new model animation bug.
5. Check third-person framing and F6 still work without cheats. Do not use
   server collision changes to compensate for placeholder artwork.

For a screenshot, use F12 while continuing to hold Ctrl. Menu entry and focus
changes release held input, so opening F6 or switching focus can end the crouch.
Keep both windows visible to observe the remote figure while holding Ctrl.

The user confirmed local/remote pose changes work and supplied a crouched
screenshot. The initial linked-placeholder protrusion is addressed in source;
check fresh host/guest snapshots to confirm the pole is gone in both views.
Use new names such as `build-runtime-pose-host-02` and
`build-runtime-pose-guest-02` so old snapshots are preserved. No engine rebuild
or map compile is needed. The next PR checkpoint can include the already-passed
camera collision tests plus this asset change after the protrusion correction's
visual acceptance. No automatic merge.

## Automated checks

The stdlib suite decodes all 198 packed frames: distinct standing/crouch payloads,
correct frame boundaries against `m_player.h`, same feet/bounds/topology, MD2
indices/offsets/strip commands, preserved lateral limb placement and valid
normal-index range. It rejects missing/mismatched poses and degenerate boxes.
No generated binary assets or build directories are committed. Ninja must still
pass for every commit, even though this milestone doesn't change C sources.
