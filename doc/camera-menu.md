# Camera menu: first Windows acceptance checkpoint

This is the first original camera-options UI, not a complete shipping menu
system. Existing saved preferences and camera collision math are retained.
The full client/dedicated/game build and mocked C menu/math tests are automated.
The user has now built the Windows client (292 Ninja steps), confirmed the menu
marker in the executable, opened F6, and reported all sliders working. A screenshot
confirms the translucent panel and numeric controls. The user subsequently
confirmed Apply/Cancel semantics, accepted-value saving across relaunch, and
two-client menu isolation/non-pausing. This reaches the menu PR checkpoint.
The user then explicitly confirmed held-W menu entry stops movement, alongside
wall/column/extreme-setting camera checks. The basic camera/input checkpoint
has passed; see `camera-collision.md` for coverage boundaries.

The first failed F6 test used a pre-menu executable staged after Meson
reconfiguration but before compilation. Running `ninja -C build`, then staging
a fresh runtime, resolved `No such menu: camera`. Reconfiguration alone is not
a build, and staging copies existing binaries rather than compiling them.

## Update and build (Meson source list changed)

Quit both games. In the x64 Native Tools Command Prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
meson setup --reconfigure build -Dclient-ui=true
ninja -C build
```

Reconfiguration preserves the existing build's other options. There are no new
libraries/dependencies to install. Ninja normally detects Meson changes itself;
the explicit command also ensures the menu feature isn't disabled locally.
No map recompile is needed unless staging reports a stale receipt.

## Stage fresh host and guest snapshots

```bat
python tools\stage_runtime.py --name build-runtime-menu-host
python tools\stage_runtime.py --name build-runtime-menu-guest
```

If a name exists, use a fresh suffix. Don't overwrite old snapshots or copy
saved configs/assets between runtimes. Fresh snapshots start at the selected
80 distance / 16 height / 20 side defaults with third person on. Old snapshots
have the old engine, empty menu script and old font; a pull alone doesn't update
those snapshots.

Start host, wait for the room, then start guest:

```bat
start "" "C:\game projects\heathen\build-runtime-menu-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-menu-guest\launch-join.cmd"
```

Run those commands separately so the host is ready first. The guest must use
`launch-join.cmd`, not `launch-test.cmd`.

## Controls and semantics

- **Escape > Options > Camera**, or **F6** for direct access.
- Up/down or Tab selects; left/right changes by one unit. Home/End selects the
  current slider's minimum/maximum. Click the track to step; drag the thumb.
  Enter activates action rows. Signed side: negative left, positive right.
- Third person 0/1 is an additional slider so first-person users can preview
  third person without console commands. Set 1 to see framing adjustments.
- **Reset defaults:** previews third person 1, distance 80, height 16, side 20.
  It doesn't change orbit angle, and doesn't commit until Apply/Done.
- **Apply:** accepts current drafts and stays open.
- **Done:** accepts and returns directly to gameplay.
- **Cancel / Escape:** discards edits since entry or last Apply and closes the
  entire menu stack, returning directly to gameplay, even after entry through
  Options. Escape is handled explicitly by the camera menu; no binding needed.
- **Right click:** discards the draft and returns to the parent menu, if any;
  direct F6 entry has no parent, so it returns to gameplay.
- **Resume/Close** also returns to gameplay. The explicit Escape/Cancel change
  has C-harness coverage for direct and nested entry; its Windows input/capture
  acceptance is pending a freshly compiled/staged runtime.
- Accepted settings save through the normal archived-cvar path on normal exit.
  Preview doesn't touch archived cvars: even a config write while previewing
  must not save unaccepted drafts. Apply itself does not force a disk write.

Controls are on a translucent right-hand panel. The existing full in-world
camera/collision path provides preview, not a menu-rendered duplicate figure.
All UI characters and slider artwork come from original generated ASCII/font
assets. Baseline layout targets the existing 640x480-or-larger diagnostic window;
very small windows and shipping-quality UI scaling remain polish work.

## Checks, one at a time

1. **Navigation and presentation:** press Escape, choose Options then Camera.
   Check readable text, a see-through panel, numeric values and no retail-art
   dependency. The world/figure should remain visible. F6 should also work.
2. **Live preview:** move distance/height/side using both keyboard and mouse.
   The camera must change immediately, including on Home/End and dragging.
   Test near a wall/column: collision should still constrain placement.
3. **Cancel:** adjust to a visibly different side, then Cancel/Escape. The
   previous accepted view should return. Reopen and check the previous values.
   Reset followed by Cancel must also return to the previous accepted values.
4. **Apply baseline:** Apply a change, then edit again and Cancel. The applied
   view, not the latest draft, should remain. Done should commit and exit.
5. **Input:** while holding W, press F6. Movement should stop rather than remain
   stuck. Arrows, clicks and drag must not move the player. On returning, a new
   W press should work normally; no stuck movement/keys should remain.
6. **Co-op:** leave one player's Camera open, then move the other player.
   The menu's world should keep updating (subject to background FPS behavior).
   Commands/sliders must change only their owner's camera; the server must
   not pause. Repeat on both host and guest, without cheats.
7. **Saving:** Done, quit normally, relaunch the same runtime; check accepted
   values. Preview a different value then quit via console `quit` without
   Apply/Done; relaunch and check that only the earlier accepted values remain.
8. **Advanced lifecycle (optional):** start a preview, then use console
   `writeconfig camera-preview-check`; the written config should contain the
   accepted cvars, not draft values. This deliberately generated diagnostic
   file is runtime-only, not a new settings format or something to commit.

Send a screenshot of the camera screen and report whether live preview,
Cancel/Apply, dragging and the two-client non-pausing/input checks pass.
This is the next PR checkpoint once the Windows tests pass. No automatic PR or
merge is part of staging; the prior camera/co-op checkpoint was PR #3.

## Automated verification limits

The C menu harness compiles the actual `camera.c` against real UI types with
mocked engine services, plus actual slider input and menu-close functions.
It checks startup before cvar registration, keyboard and drag preview,
committed-vs-draft separation, clamping, Apply/Done/Reset/Cancel, forced closure,
and inactive-menu gating. The actual-camera math harness verifies preview
values reach the same collision trace without changing accepted cvars.
Python checks verify menu entry points, exact staged scripts, original selection
arrow glyph and the no-UI fallback. These do not exercise a real renderer,
Windows mouse capture, disk config roundtrip or two live network clients.
