# Heathen's Fate: shoulder-camera diagnostic

The client camera supports a signed lateral offset and world-up lift from the
current eye position, included in the existing collision sweep. It does not
change player bounds, movement prediction, weapon aiming, or animation.

## Current defaults and saving

The user tested framing and selected **range 80, side 20, height 16**. These are
now the client defaults, with third person on and orbit angle zero. The camera
cvars are archived per client and no longer require cheats. The diagnostic
launch config does not override them.

See [Player camera preferences and future options menu](camera-options.md) for
the saved-settings behavior, fresh-runtime/relaunch instructions, and the
per-player sliders in a translucent live-preview menu. The first implementation
is now ready for the [Windows menu checks](camera-menu.md).

Earlier development snapshots required `cheats 1` followed by a map restart.
**Do not use that sequence for the current build.** Test normal play with
`cheats 0`. New camera defaults don't overwrite an existing player's saved
config; use a fresh staged snapshot to test defaults.

## Camera controls

| Cvar | Default | Purpose / bounds |
| --- | --- | --- |
| `cl_thirdperson` | 1 | Camera on/off |
| `cl_thirdperson_range` | 80 | Chase distance, clamps to 40..160 |
| `cl_thirdperson_side` | 20 | Right/left offset, clamps to -64..64 |
| `cl_thirdperson_height` | 16 | World-up offset from current eye, clamps to 0..64 |
| `cl_thirdperson_angle` | 0 | Existing orbit control; leave at zero for shoulder framing |

At orbit angle zero, positive side moves the camera right, placing the figure
toward screen left. Negative side switches shoulders. Side 0 centers the camera.
Height replaces the earlier fixed 8-unit lift. It is not a floor height and
still follows the current eye position during crouching/jumping. The old 8-unit
lift can be selected explicitly for comparison.

Range, side, and height clamp when the third-person view is built. The complete
desired position is traced with the existing 4-unit-half-size box against world
and interpolated solid brush models. Collision may shorten or lower a requested
offset. This is not a guarantee of screen-near-plane clearance at all FOVs.

Example console adjustments (try one at a time):

```text
cl_thirdperson_side -20
cl_thirdperson_side 0
cl_thirdperson_side 20
cl_thirdperson_height 12
cl_thirdperson_height 16
cl_thirdperson_range 85
cl_thirdperson_range 80
```

Return to first person with `cl_thirdperson 0`, then back with
`cl_thirdperson 1`. Neither requires cheats. Normal exit saves the choice.

## Why a crouching camera can accompany a standing-looking model

Earlier placeholder snapshots contained **198 identical rigid frames**. New
snapshots add an [original compact crouch pose](player-poses.md) for frames
135..177. Newer snapshots also add small locomotion cycles at 40..45 and
154..159; other frames repeat the standing/crouched diagnostic poses. The unchanged game
selects the frame numbers. Movement separately handles crouching: `PM_CheckDuck` in
`src/common/pmove/template.c` sets bounds and viewheight based on the duck flag.
The camera moving down does not itself prove collision is correct; a
low-clearance gameplay test is still needed. Do not change prediction or server
bounds merely to make a placeholder look crouched.

## Architecture boundaries

- Client registration/preferences: `src/client/main.c` and `client.h`.
- Camera placement/collision: `src/client/entities.c`.
- No server/game, protocol or map/FGD changes. The later menu milestone adds
  `src/client/ui/camera.c` to Meson and needs reconfiguration.
- No new dependencies. Existing game module and movement code are unchanged.

**Aiming boundary:** this is presentation only. It neither moves the server's
weapon origin nor reconciles camera-centered crosshairs with server traces.
An unobstructed shoulder view must not allow a future weapon to fire through
a wall. The diagnostic config still has no attack bindings.

## Acceptance checks

The user reported successful Windows shoulder/height testing and selected the
current framing. After the preference update, recheck:

- [ ] Windows client builds without errors, default third person works with cheats 0.
- [ ] Normal exit/relaunch preserves custom settings in the same runtime.
- [ ] Map reload does not reset preferences.
- [ ] Different clients can use different values (two-client test still pending).
- [ ] Movement, jumps/crouches, wall/column obstruction and looking up/down still
  behave normally; test both shoulder signs, not only open space.

Start-solid handling, eye-based trace anchoring, near-plane clearance,
independent body/leg turning and aim convergence remain separate work. This
milestone retains the inherited player-origin trace anchor.

## Automated verification scope

The client, dedicated server, and game module previously built on Linux/GCC
using a temporary SDL2 build (181 initial Ninja steps; the height change then
rebuilt the client). That test SDL has a dummy video backend; there is no agent
OpenGL runtime validation. Optional libraries including zlib were disabled in
that sandbox configuration; no sandbox tool setup changes are added to Git.

`python -m unittest discover -s tests -v` includes a C harness that inserts the
actual camera function and actual `AngleVectors` from source. It checks side
sign/bounds, orbit compatibility, default/custom/clamped height, range limits,
lower-eye tracking, and the combined offset passed to a mocked collision trace.
Source-level checks cover archived/non-networked/non-cheat cvar registration and
absence of launch-config overrides. These are not actual BSP collision, config
reload, co-op, or GUI tests. The C harness skips if a GCC/Clang-compatible `cc`
command is unavailable; always run the real Windows Ninja build too.

PR checkpoint: confirm the Windows normal-player/save/relaunch checks before
requesting a camera-settings PR. No options-menu implementation is claimed.
