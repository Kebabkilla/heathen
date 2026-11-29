# Two-window performance: measure before changing networking

The user reported successful two-client movement, independent camera settings,
guest quit/rejoin with saved preferences, and a same-map `gamemap tpp_test`
transition. They also noticed slightly choppy motion in the other window while
controlling one player. They measured focused render/client FPS 144/144,
ping 17 ms, drop 0.00%; unfocused FPS 45/45, ping 39 ms, drop 0.00%.
This supports a background rendering/scheduling contribution, not a proven
network fault or a complete diagnosis. No timing/netcode change is made on
this evidence; the user chose to proceed to the Camera menu milestone.

## What the current source actually does

`CL_UpdateFrameTimes` / `CL_Frame` in `src/client/main.c` distinguish:

- Focused gameplay: client physics and rendering normally run separately
  (`cl_async 1`); defaults include client-loop cap `cl_maxfps 62` and render cap
  `r_maxfps 0` (no user-specified cap, still subject to engine limits/sync).
- Visible but unfocused window (`ACT_RESTORED`): capped to roughly 60 client
  frames/second. This is a target, not a guarantee under load.
- Minimized: client loop limited to roughly 10 Hz and refresh skipped entirely.

See `Win_Activate` in `src/windows/client.c` for Windows activation handling.
Two game instances compete for CPU/GPU time, and driver/OS background policies
can impose additional limits. A change on focus swap suggests a scheduling or
rendering contribution, but isn't proof of the whole cause.

The default `sv_fps` registration is 10 in `src/server/main.c`. Remote entities
arrive in server snapshots; the local player's movement is predicted.
`entity_update_old` and entity rendering in `src/client/entities.c` normally
interpolate remote states. Snapshot cadence, entity turns, loss, stalled frames
or disabled interpolation can affect the appearance of remote movement even
when rendering FPS is high. Do not assume all choppiness is network latency.

**Keep network position/angle smoothing separate from model animation style.**
The desired snappy 1998-style animation does not require disabling remote-player
movement interpolation. Earlier MD2 snapshots used identical rigid frames. New snapshots add original
standing/crouched poses and small locomotion cycles; see `player-poses.md` for
which assets are in each checkpoint. Background-FPS differences should not be
confused with the new asset's animation cadence.

## Optional display (does not change timing)

Fresh runtimes now include `heathen-perf-on.cfg` and `heathen-perf-off.cfg`.
These do not change FPS limits, interpolation, prediction, server rate, camera
settings, connection or bindings. They are never executed by normal launch.

In either client's console:

```text
exec heathen-perf-on.cfg
```

Close the console to see four numeric rows at top left, in this order:

1. `r_fps`: rendered frames/second.
2. `cl_fps`: client-loop frames/second (not necessarily rendered frames).
3. `cl_ping`: measured ping in milliseconds.
4. `cl_lag`: accumulated netchannel dropped-packet percentage, not a direct
   measure of jitter or a guarantee that the connection is healthy when zero.

A ping-history graph also appears. On loopback, the host's local connection
statistics are not representative of the guest's socket traffic. Wait a few
seconds after toggling/focus changes before reading the counters. A minimized
window has no fresh rendered display, so don't interpret its last visible FPS
as a current measurement.

The existing renderer provides these macros and graph; no retail artwork is
needed for the four counters. `scr_draw2d 1` enables the overlay without enabling
the stock status bar (which requires a value greater than 1).

To turn it off:

```text
exec heathen-perf-off.cfg
```

Off removes only these four draw objects and returns `scr_draw2d` and
`scr_lag_draw` to the smoke-test defaults of 0. It is **not** a snapshot/restore
of a custom HUD or pre-existing draw positions. Don't use it as a general
shipping options toggle. Restart also resets the diagnostic launch HUD default.

## Updating an existing test WITHOUT replacing its saved profile

No C or generated model changed in this milestone. No rebuild, Meson
reconfiguration or map recompile is required. Keep the working `-02` runtimes
and their settings. After `git pull --ff-only`, copy ONLY the two new diagnostic
configs:

```bat
copy /-Y mygame\heathen-perf-on.cfg build-runtime-coop-host-02\mygame\heathen-perf-on.cfg
copy /-Y mygame\heathen-perf-off.cfg build-runtime-coop-host-02\mygame\heathen-perf-off.cfg
copy /-Y mygame\heathen-perf-on.cfg build-runtime-coop-guest-02\mygame\heathen-perf-on.cfg
copy /-Y mygame\heathen-perf-off.cfg build-runtime-coop-guest-02\mygame\heathen-perf-off.cfg
```

Run from the checkout root, with both games closed while copying. These are
explicit optional diagnostic additions, not restaging/overwriting a runtime.
If Windows asks to overwrite a file, answer **N** and stop to check why it
already exists. Never copy `config.cfg`, old assets or the whole source directory.
New snapshots can instead be staged normally and include both configs in their
manifest; manually added files are not retroactively covered by an old manifest.

## Comparison checklist

Keep both windows visible side by side, not minimized. On both, enable the
display. Do not change rates, prediction or smoothing yet.

1. Guest focused: move guest, observe it in the host window. Record both FPS
   counters and guest ping/drop percentage.
2. Host focused: move host, observe it in the guest window. Record the same.
3. In each focused window, rotate the camera to compare overall scene
   smoothness with the remote figure's movement observed in steps 1 and 2.
   Separate a low-FPS whole scene from a smoothly rendered scene in which only
   the remote figure steps/turns. A single keyboard cannot independently steer
   both windows at once; don't treat this as a controlled latency benchmark.
4. Query `cl_nolerp` on both clients; expected value is 0. Query `cl_predict`;
   expected value is 1. Query `sv_fps` on the host; report its actual value.
   Do not set these to new values as part of measurement.
5. As a separate, optional load comparison, note the current `r_maxfps`, try
   `r_maxfps 60` on both clients, then restore each original value afterward.
   This caps focused rendering and may reduce resource competition; it does
   not remove the unfocused cap or prove a network fix. No restart is needed.

Report render/client FPS for focused and unfocused windows, which window looks
choppy, and whether the whole scene or only the remote figure is affected.
Small loopback ping alone cannot distinguish all of these cases. No blanket
server tick-rate increase or removal of background throttling is justified yet.
A dedicated server or separate PCs is a useful later isolation test, not an
installation requirement for this checkpoint.

## Scope and automated verification

Only configs, staging, tests and documentation change. Source-level checks
verify that overlay names exist in the engine, scripts modify only HUD controls,
the off script removes the same named objects, normal startup is unchanged,
and staging copies exact config bytes. These are not visual/FPS/network tests.

The follow-up [Camera menu milestone](camera-menu.md) now implements the first
original translucent options UI with per-player live-preview drafts. Its
Windows drawing/input and co-op non-pausing checks are still pending. Unlike
the earlier diagnostic-only update, that menu adds C code and a Meson source;
follow its guide when updating an engine build.
