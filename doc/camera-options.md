# Heathen's Fate: player camera preferences and options menu

## Recorded player decision

The user tested the shoulder camera on Windows and selected:

| Setting | Client cvar | Starting default | Current bounds |
| --- | --- | --- | --- |
| Third person | `cl_thirdperson` | `1` (on) | Toggle |
| Distance | `cl_thirdperson_range` | `80` | `40 .. 160` |
| Shoulder offset | `cl_thirdperson_side` | `20` | `-64 .. 64` |
| Height above current eye | `cl_thirdperson_height` | `16` | `0 .. 64` |
| Orbit angle (advanced) | `cl_thirdperson_angle` | `0` | Existing behavior |

Height is a world-up offset, not a floor height. Positive side moves the camera
right and the figure toward screen left when orbit angle is zero. Geometry can
constrain the desired position. Range, side, and height clamp while the
third-person view is calculated, before collision tracing.

These values are a starting setup, **not a forced server configuration**.
Different players must be able to choose different framing without affecting
anyone else's camera. All five cvars now use `CVAR_ARCHIVE`, with no
`CVAR_USERINFO`, `CVAR_SERVERINFO`, or `CVAR_CHEAT` flag. Third person is enabled
by default and no longer requires `cheats 1`, including when connecting as a
remote co-op client. This is an intentional standalone-game change, not a
competitive upstream Quake II client policy.

The unchanged engine config system saves archived cvars during clean shutdown
(and filesystem changes) and loads them at startup. In the isolated Windows
staging setup, settings are in `<runtime>\mygame\config.cfg`. The test launch
configuration must not force any camera values after that config is loaded.
Quit normally with F10 or `quit`; killing the process may lose unsaved changes.

A fresh staged snapshot starts with defaults and intentionally does **not** copy
old config files. Persistence across launches of the **same** runtime is the
current supported case. Separate staged runtimes/profiles have separate saved
settings. Two clients run from the same writable directory would share a config
file and could overwrite each other's saved preferences on exit; use separate
runtime copies as in the verified two-client test. A stable per-user/profile
location for the shipping game is a later packaging task.

## UI requirements and first implementation

The first **Options > Camera** implementation is now in source. The user has
confirmed Windows display, working sliders, Apply/Cancel, accepted-value saving,
and two-client menu isolation/non-pausing. Held-input release and basic
wall/column/extreme-setting checks were subsequently confirmed too. See the
[menu test guide](camera-menu.md) for build/reconfigure and fresh-runtime steps.
The agreed requirements remain:

- Sliders for distance, height, and signed shoulder offset. Display the numeric
  values, with a clear indication of left versus right shoulder.
- A translucent/see-through overlay so the player can see the character and
  environment while tuning the view. Do not obscure the center with an opaque
  full-screen panel.
- Immediate visual preview as sliders move, using the same client camera and
  collision path as normal play, not a separate UI-only camera calculation.
- Sensible consistent bounds matching the camera cvars. Validate values both at
  the UI and at the camera boundary; sliders alone are not input validation.
- Reset to defaults (`80 / 20 / 16`), Apply/Done, and Cancel/Revert. Capture the
  values on entry and restore the snapshot on Cancel, including other menu-exit
  routes. Handle config writes during preview explicitly so canceled changes
  aren't accidentally treated as accepted saved preferences.
- Mouse and keyboard operation, readable labels/numbers, and a way to return to
  game controls without needing a console command.
- Local per-player storage. Never store these in server RPG state, edicts,
  inventory, map entities, or co-op save data, and never broadcast them as
  authoritative aiming or movement values.
- Co-op-safe behavior: opening the screen must not pause the server or other
  clients. Cursor/menu input must not leak through to attacks or player movement.
  The preview should remain visible as the world continues to update.

The original text-only `mygame/q2pro.menu` now provides Escape > Options >
Camera; F6 opens Camera directly. The built-in camera screen has four numeric
sliders (third person 0/1, distance, height and signed side) and Reset, Apply,
Done and Cancel actions. It uses a translucent panel on the right, leaving the
shoulder-framed figure visible on the left. Orbit angle remains an advanced
console setting and is not changed by this screen or Reset.

Preview drafts live in menu controls, not in archived cvars. The existing camera
reads those drafts before its normal collision trace. Config writes during
preview therefore see the last accepted values. Apply commits and stays open;
Done commits and closes all menus. Reset only changes drafts until accepted.
Cancel, Escape, right click and forced closure discard unapplied drafts. After
Apply, Cancel discards only edits made since Apply. Shutdown/reinitialization
uses the same discard hook. Accepted values use existing normal-exit saving;
Apply is not a new immediate disk-save operation.

Mouse dragging/clicking and arrow keys/Home/End use existing UI input handling.
Held gameplay bindings are released on initial menu entry. No camera draft is
sent to the server. Co-op must continue while either player adjusts the menu;
that and visual/input behavior still need the Windows checks, not just mocks.

## Current implementation files

- `src/client/main.c`: defaults and client-only archive flags.
- `src/client/entities.c`: bounds and collision-traced camera placement, reading
  accepted values or menu-local preview through `UI_CameraValue`.
- `src/client/ui/camera.c`: built-in local draft controls and acceptance lifecycle.
- `src/client/ui/menu.c`, `ui.h`, `ui.c`: numeric ASCII sliders, registration and
  held-key release when entering menus.
- `inc/client/ui.h`: client-only preview interface, with normal-camera fallback
  for builds with the menu UI disabled.
- `mygame/q2pro.menu`: original translucent text-only navigation; staging copies
  it into both base and mod search paths.
- `meson.build`: registers the one new UI source file (reconfigure required).
- `mygame/heathen-test.cfg`: host setup, keeping cheats disabled.
- `mygame/heathen-client-test.cfg` and `heathen-join-test.cfg`: shared client
  controls and join-only guest setup; neither overrides camera preferences.
- Existing config read/write paths: `FS_AddConfigFiles` in
  `src/common/files.c`, `CL_WriteConfig` in `src/client/main.c`, and
  `Cvar_WriteVariables` in `src/common/cvar.c` (unchanged).

No server/game, protocol, movement prediction or entity definitions change.
No new dependencies or settings file format are introduced. Camera weapon-aim
reconciliation, model animation, independent body/leg turning and
start-solid/near-plane hardening remain separate milestones.

## Windows acceptance test for normal-player settings

The user confirmed normal-player operation and successful saved values on
Windows. Keep this as a regression test. The next live test is
[two-client co-op with separate profiles](coop-smoke-test.md).

Quit the old game, update and build in the x64 VS command prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --name build-runtime-preferences
build-runtime-preferences\launch-test.cmd
```

For the original cvar-only checkpoint no Meson change was needed. The new UI
adds a source file: first run `meson setup --reconfigure build -Dclient-ui=true`
as described in the menu guide. No map recompile is needed unless staging
reports a stale map receipt. If the output name exists, choose a fresh name and launch
from that new folder; old snapshots are never overwritten.

1. The new runtime should enter the room directly in third person at distance
   80, side 20, height 16, **without** enabling cheats or restarting the map.
2. In the tilde/backtick console, query `cheats` and each camera cvar. Expect
   cheats 0 and the defaults above in a fresh runtime.
3. Temporarily enter `cl_thirdperson_side 12` and `cl_thirdperson_range 85`.
   Check the view changes normally with cheats still disabled.
4. Quit normally (F10) and launch the **same** `launch-test.cmd` again. Expect
   side 12 and range 85 to survive. Check `<runtime>\mygame\config.cfg` for
   their `seta` entries if they don't.
5. Restore `cl_thirdperson_side 20` and `cl_thirdperson_range 80`, then quit
   normally again. Height 16 remains the selected baseline.
6. Check the local settings survive a `map tpp_test` reload as well. Later,
   verify two separate clients can hold different camera values with cheats 0.

Automated checks cover actual camera math with a mocked trace and source-level
regressions for defaults/flags and test-config overrides. They do not replace
this startup/save/relaunch test or a real two-client network test. No GUI or
Windows persistence success is claimed until manually confirmed.
