# Original placeholder: standing/crouched poses and locomotion

The camera/input baseline passed on Windows: wall/column and extreme framing
checks show no reported sticking or flashes, and entering the menu releases
held movement. This next milestone addresses the earlier standing-looking
figure while crouching, without changing movement or camera behavior.

## What changes

`tools/generate_runtime.py` still creates original six-cuboid MD2 geometry with
198 frames and shared vertex/triangle topology. It now supports per-frame box
poses. All model coordinates/poses remain generated originals; only the existing
frame-number contract is followed, not any retail animation geometry.

- Standing idle placeholder: frames 0..134 and 178..197, except the locomotion
  range below. Idle bounds **(-7,-15,-24) to (7,15,32)**.
- Compact crouch placeholder: frames 135..177, except its locomotion range below.
  Idle bounds **(-7,-15,-24) to (7,15,4)**. Z is halved about the feet at -24.
- Standing locomotion: frames **40..45**, six poses with opposed leg/arm movement.
  Full cycle bounds **(-11,-15,-24) to (11,15,32)**.
- Crouched locomotion: frames **154..159**, shorter strides and foot lift.
  Full cycle bounds **(-9,-15,-24) to (9,15,4)**.
- These are visual extents, not new collision bounds. At least one foot stays
  at -24 in each frame, the other never goes below the floor; head/torso remain
  unchanged. There is no root-motion displacement or torso bob.
- Both keep +X forward, Y lateral, +Z up, the same six ordered boxes and the
  same triangle winding. Idle feet retain the same floor level; steps only lift
  one foot slightly, never push it below the floor.
- Original textures/font, camera preferences and protocol paths stay unchanged.
- After the first Windows test revealed a small pole above the crouched head,
  the required linked `weapon.md2` compatibility box moved from z 0..8 to
  **(-2,-3,-9) .. (2,3,-5)**, strictly inside both torso poses. The engine still
  draws the default linked model with `cl_vwep 0`; that setting controls weapon
  variants, not blanket attachment visibility. This is not a functional weapon
  or an aiming change. The user verified the corrected attachment is no longer
  protruding in the fresh pose snapshots.

The existing `G_SetClientFrame` in `src/game/p_view.c` already selects crouched
idle (135..153) and walk (154..159) frames based on the authoritative duck flag.
Crouched attack/pain/death slots (160..177) use the same compact pose for now.
The standing run range is 40..45. The first pose milestone repeated one shape
through each state. The locomotion follow-up now supplies six-frame cycles in
both movement ranges; the neutral shape repeats halfway through each cycle.
Only X/Z limb offsets change. This is **not** a final run/walk system, attack,
death or skeletal animation system. The compact figure is deliberately simple/
squashed diagnostic art, not an anatomically final crouching character.

The unchanged server selects one cycle for any grounded horizontal movement,
including strafing/backpedaling. Directional clips, independent torso/legs,
speed-matched foot planting and movement-driven animation timing remain future
work. These small fixed box shifts are diagnostic steps, not final anatomy.

No C, server state, pmove/prediction, FGD/entity, map, Meson, dependency or runtime
launch-config changes. `PM_CheckDuck` keeps the existing crouched bounds and
viewheight. Visual correspondence does not prove low-ceiling collision; that
requires a dedicated fixture later. The pose-generator milestones did not
change renderer interpolation. The later `cl_player_stepframes` preference
steps player mesh poses only; see `player-animation.md` and rebuild instructions.
Never disable remote network smoothing merely to make art look snappy.

## Update and test on Windows

Close both old test games. From the checkout root:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
python tools\stage_runtime.py --name build-runtime-walk-host
python tools\stage_runtime.py --name build-runtime-walk-guest
```

If your build already includes the working Camera menu, **no engine rebuild,
Meson reconfiguration or map compile is needed** for this asset-only change.
Otherwise follow `camera-menu.md` first. Fresh runtimes deliberately do not
import old saved camera settings; defaults remain 80 range / 16 height / 20 side.
Older runtimes retain the models they were staged with, without the new cycles.

Start the host, wait for the room, then start the guest:

```bat
start "" "C:\game projects\heathen\build-runtime-walk-host\launch-test.cmd"
```

```bat
start "" "C:\game projects\heathen\build-runtime-walk-guest\launch-join.cmd"
```

Test on the ground (the existing game uses jump frame ranges in the air):

1. Hold Ctrl: your figure should become visibly shorter, with feet still on the
   floor. The eye/camera already lowered before this update; now the art changes.
2. Release Ctrl in open space: it should regain its standing pose and height.
3. Walk forward while standing: legs should alternate short forward/back steps,
   with opposite arm movement. Stop in open space and check that idle returns.
4. Hold Ctrl and move: it should stay compact while using the shorter step cycle.
   Release movement but keep Ctrl held: it should return to compact idle.
5. Repeat for the guest. Each player should see the other's corresponding pose
   and cycle. Keep both windows visible to judge the remote model while steering
   one player. The earlier background-FPS differences may still affect appearance.
6. Check jump/landing, turning, strafing/backpedaling and third-person/F6. Jump
   still uses standing placeholder frames. Strafing/backpedaling reuses the
   forward cycle; directional animation is not yet implemented. No cheats.
7. Confirm there is no pole above the crouched head and no foot goes below the
   floor in the authored step. Do not change server collision to fix visual art.

For a screenshot, use F12 while continuing to hold Ctrl. Menu entry and focus
changes release held input, so opening F6 or switching focus can end the crouch.
Keep both windows visible to observe the remote figure while holding Ctrl.

The user confirmed local/remote standing/crouched pose changes, corrected
linked-placeholder containment and the standing/crouched locomotion cycles.
These asset milestones reached their PR checkpoint; there is no automatic merge.
The follow-up [stepped-animation client preference](player-animation.md) now
separates discrete mesh poses from smooth network transforms. The user confirmed
the Windows 0/1 comparison changes pose smoothness but not player speed/motion;
per-viewer setting isolation and saving of that cvar are separate follow-up checks.
No engine rebuild or map compile was needed for the asset-only changes; the
new frame-style C change does require compiling and staging the new executable.

## Automated checks

The stdlib suite decodes all 198 packed frames: distinct standing/crouch payloads,
correct frame boundaries against `m_player.h`, same feet/bounds/topology, MD2
indices/offsets/strip commands, preserved lateral limb placement and valid
normal-index range. Locomotion checks cover distinct steps in both ranges,
fixed head/torso, opposite limb offsets, feet at/above the floor, unchanged Y
placement and range boundaries returning to idle. The linked compatibility
model stays strictly inside every torso frame. These checks do not establish
visual quality or foot planting while the entity translates.
It rejects missing/mismatched poses and degenerate boxes.
No generated binary assets or build directories are committed. Ninja must still
pass for every commit, even though this milestone doesn't change C sources.
