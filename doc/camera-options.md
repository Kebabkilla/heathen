# Heathen's Fate: player camera preferences and future options menu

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
runtime copies for the upcoming two-client test. A stable per-user/profile
location for the shipping game is a later packaging task.

## Future UI requirement — recorded, NOT implemented yet

The game must offer an **Options > Camera** screen with:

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

The placeholder `q2pro.menu` is still deliberately empty. There are no sliders
or translucent menus in this milestone. This document preserves the feature
requirement for later UI work; it does not imply that work has shipped.

## Current implementation files

- `src/client/main.c`: defaults and client-only archive flags.
- `src/client/entities.c`: bounds and collision-traced camera placement.
- `mygame/heathen-test.cfg`: host setup, keeping cheats disabled.
- `mygame/heathen-client-test.cfg` and `heathen-join-test.cfg`: shared client
  controls and join-only guest setup; neither overrides camera preferences.
- Existing config read/write paths: `FS_AddConfigFiles` in
  `src/common/files.c`, `CL_WriteConfig` in `src/client/main.c`, and
  `Cvar_WriteVariables` in `src/common/cvar.c` (unchanged).

No server/game, protocol, movement prediction, entity definitions, or Meson
source lists change. No new dependencies or settings file format are introduced.
Camera weapon-aim reconciliation, model animation, independent body/leg turning,
start-solid/near-plane hardening, and the actual UI remain separate milestones.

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

No Meson reconfiguration or map recompile is needed unless staging reports a
stale map receipt. If the output name exists, choose a fresh name and launch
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
