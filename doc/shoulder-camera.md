# Heathen's Fate: shoulder-camera diagnostic

These small client-only changes add `cl_thirdperson_side`, a signed lateral
camera offset, and `cl_thirdperson_height`, a world-up lift from the current eye
position. Both use world units. They do not add combat aiming, change player
bounds, modify movement prediction, or implement character turning/animation.

## Why a crouching camera can accompany a standing-looking model

Our original MD2 generator intentionally writes **198 identical rigid frames**.
The unchanged game selects stock animation frame numbers, but they all look the
same in this placeholder. The movement code separately handles crouching:
`PM_CheckDuck` in `src/common/pmove/template.c` sets player bounds and viewheight
based on the duck flag. The camera moving down does not itself prove collision
is correct; a low-clearance gameplay test is still needed. Do not modify
prediction or server bounds just to make the placeholder look crouched.

## New setting

```text
cl_thirdperson_side 24
```

- Default `0`: preserves the existing centered camera behavior.
- Positive: moves the camera to its right, placing the player toward screen left
  when `cl_thirdperson_angle` is zero.
- Negative: moves it left, placing the player toward screen right.
- Values are clamped to `-64 .. 64` whenever the third-person view is built.
- The offset is applied before the existing 4-unit-half-size box trace, so
  world/brush-model collision constrains the complete desired camera position.
- The offset does not change the existing orbit-angle/yaw logic. Keep
  `cl_thirdperson_angle 0` while evaluating a conventional shoulder view.

### Height and closer framing

`cl_thirdperson_height` replaces the previously fixed 8-unit world-up lift.
Its default remains `8`, preserving prior framing, and values clamp to `0..64`.
It raises the desired camera from the current eye position before the existing
box trace. It is not an absolute height above the floor and does not change
crouch/player bounds. The existing focus/pitch calculation is retained.

The user verified that side `16` feels good. For a slightly higher, closer view,
try this starting preset (not new global defaults):

```text
cl_thirdperson_angle 0
cl_thirdperson_side 16
cl_thirdperson_range 90
cl_thirdperson_height 16
```

Range was `100` in the earlier diagnostic; lowering it to `90` brings the camera
closer. Height was fixed at `8`; `16` raises it by another 8 units. Try height
`12` or range `95` for a subtler change. At a wall, collision may shorten or
lower the requested offset. This framing still needs visual Windows validation.

Only `src/client/main.c`, `src/client/client.h`, and
`src/client/entities.c` change in the engine. The new cvars are registered like
their neighboring camera controls and are not automatically archived. No C files
were added to Meson. No server/game, protocol, map, or FGD changes are needed.
The existing `cl_thirdperson` toggle is still cheat-protected at this milestone.

**Aiming boundary:** this is presentation only. It neither moves the server's
weapon origin nor reconciles a camera-centered crosshair with a server trace.
The test config still has no attacks. Do not treat an unobstructed camera view
as permission for a future weapon to fire through a wall. Aim reconciliation
needs a separate authoritative design/test step.

## Update and test on Windows

Quit the running test before rebuilding. From an x64 Native Tools Command
Prompt for VS:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfiguration or extra Windows dependencies are needed. Stage a new
snapshot so the verified first-launch runtime is untouched:

```bat
python tools\stage_runtime.py --name build-runtime-framing
build-runtime-framing\launch-test.cmd
```

If that name already exists, use a new name such as `build-runtime-framing-02`
and launch from that folder. Do not delete/overwrite the existing runtime. If
staging reports a missing/stale map receipt, save the map, rerun the compiler
script, then stage again:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools"
```

No map recompile is otherwise required by the camera C change. Updating the
engine build does not update an already-staged copy: launch the new snapshot.

In the new game's tilde/backtick console, enter:

```text
cheats 1
map tpp_test
```

After the room finishes reloading, enter:

```text
cl_thirdperson_range 90
cl_thirdperson_angle 0
cl_thirdperson_side 16
cl_thirdperson_height 16
cl_thirdperson 1
```

Close the console. Walk away from the spawn wall and compare:

```text
cl_thirdperson_height 8
cl_thirdperson_height 12
cl_thirdperson_height 16
```

These are alternative values to try one at a time, not a startup sequence.
Keep side 16 for the preferred shoulder. Use height 8, side 0 and range 100 to
compare with the original centered diagnostic. Don't use orbit angle as a
substitute for shoulder offset. Return to first person with `cl_thirdperson 0`.

## Manual acceptance checklist

- [ ] Windows client/game build has no errors.
- [ ] Side 0 behaves like the earlier centered view.
- [ ] Side +24 and -24 place the figure on opposite sides of the screen.
- [ ] Movement and mouse look remain unchanged in both camera modes.
- [ ] Backing against walls and turning around the column constrain the offset
  camera; test both shoulder signs, not only open space.
- [ ] Jump/crouch and looking up/down do not introduce new camera clipping.
- [ ] Out-of-range side values such as 999 clamp to 64 while third person is active.
- [ ] Height 8 preserves the prior lift; 12/16 visibly raise the view, and range
  90 brings it closer without new wall, column or ceiling clipping.
- [ ] Height values outside 0..64 clamp to that interval during third-person view.

Send a screenshot and describe any clipping or abrupt shifts. Start-solid
handling, eye-based tracing, screen-near-plane clearance, independent body/leg
turning, aim convergence and co-op verification remain separate work. This
change deliberately retains the existing trace anchor at player origin.

## Automated checks and limitations

- Linux/GCC: successfully compiled and linked **client, dedicated server and
  game module** (181 Ninja steps), using a temporary SDL2 build for compilation.
  Optional libraries including zlib were disabled in that sandbox configuration.
  The height follow-up also rebuilt and linked the client successfully (22
  incremental Ninja steps). SDL2 had only a dummy video backend; no OpenGL
  runtime test was possible.
  No test-tool dependencies or sandbox setup changes are added to the project.
- `python -m unittest discover -s tests -v`: 18 tests passed in the agent sandbox.
- The new C harness inserts the actual camera function and actual `AngleVectors`
  implementation from source, then tests zero/sign/bounds, yaw-relative offset,
  orbit compatibility, default/custom/clamped height, lower-eye tracking, and
  tracing of the combined side/height/range endpoint with a mocked result.
  It does not simulate a BSP or prove in-game clipping behavior.
- The camera harness test skips when a GCC/Clang-compatible `cc` command isn't
  available (usual on MSVC-only Windows installations). It does not replace the
  full Windows Ninja build or the manual checks above.

The next PR checkpoint is **after** Windows shoulder-view and wall/column tests,
not merely after the automated math tests. No PR has been created for this step.
