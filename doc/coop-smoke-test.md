# Heathen's Fate: two-client co-op smoke test on one Windows PC

The user verified camera framing (range 80 / side 20 / height 16), operation
without cheats, and settings saved across normal quit/relaunch. The user then
reported successful Windows two-client operation: movement is visible between
players and camera commands affect only the player using them. This reaches the
basic co-op/camera PR checkpoint (merged as PR #3). The user subsequently
confirmed guest reconnect with independent saved settings and the same-map
`gamemap tpp_test` transition. This does not establish different-map RPG-state
persistence or WAN behavior. Slightly choppy motion in the other window is now
tracked in [performance diagnostics](performance-diagnostics.md); its cause
has not yet been measured.

The same test exposed a sideways original placeholder figure. The generator
had paired limbs separated along X (engine forward) instead of Y (lateral).
The corrected figure uses +X forward, Y width and +Z up, with visual bounds
(-7,-15,-24) to (7,15,32). No entity yaw, prediction or collision bounds change.
The user staged corrected runtimes and confirmed the visual fix with a
screenshot of both figures. This completes the placeholder-axis visual check.
Existing snapshots keep their old generated models; stage fresh copies when
repeating this check.

The original host/join test needed no C, prediction, protocol, FGD, map source
or Meson changes. The later [Camera menu milestone](camera-menu.md) adds a
client UI source and requires reconfiguration before building current code. No router configuration or Internet-facing server
is involved. Both clients use the same original generated assets, but separate
runtime/config directories.

## How the launch setup is separated

- `heathen-client-test.cfg`: common client controls, rendering and original skin.
  Does not start a map, connect, set server rules or force camera values.
- `heathen-test.cfg`: executes the common setup, sets name `FateHost`, co-op on,
  deathmatch off, four slots, cheats off, public listing off, and loads `tpp_test`.
- `heathen-join-test.cfg`: executes the common setup, sets name `FateGuest`, then
  connects to `127.0.0.1:27910`. It must not start another local server/map.
- `launch-test.cmd`: host/standalone launcher, as before.
- `launch-join.cmd`: new join-only launcher.

Both launchers select their own directory as basedir/libdir, empty homedir,
IPv4 bound to 127.0.0.1, and IPv6 disabled. The host server port is fixed to
27910, and each client gets an ephemeral client source port (`net_clientport -1`).
Separate runtime folders prevent one client's config/log writes from overwriting
the other's. These are local development test profiles, not a finished shipping
profile/installer system. No settings from an older snapshot are auto-imported.

## 1. Quit old instances and update

Quit all old test games first so another server isn't occupying port 27910.
In the x64 Native Tools Command Prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

This update changes launch/config/test tooling only; no engine reconfiguration
or map rebuild is expected. If staging later reports a stale map receipt,
save the map and rerun `build_test_map.py` before staging again.

## 2. Stage TWO fresh copies

```bat
python tools\stage_runtime.py --name build-runtime-coop-host
python tools\stage_runtime.py --name build-runtime-coop-guest
```

Wait for each staging operation to succeed. If a name exists, choose a new name
(e.g. `build-runtime-coop-host-02`) and adjust the launch paths accordingly.
Existing runtimes are never overwritten. Do not run both players from a single
runtime directory, and do not add retail PAKs or manually share config files.

## 3. Start the host first

From the same repository-root command prompt:

```bat
start "" "C:\game projects\heathen\build-runtime-coop-host\launch-test.cmd"
```

The empty quotes after `start` are the required window-title argument; keep them.
Alternatively, open that folder in File Explorer and double-click `launch-test.cmd`.
Wait until the room loads. The player name is `FateHost`.

## 4. Start the guest

Keep the host running. Then:

```bat
start "" "C:\game projects\heathen\build-runtime-coop-guest\launch-join.cmd"
```

Alternatively, double-click **launch-join.cmd** in the guest folder. Do **not**
use `launch-test.cmd` for the guest: that would try to start a second server.

The guest should connect to the host and spawn at a co-op marker in the same
room. Use Alt+Tab to switch windows. Move the host away from the spawn area if
needed; the original rigid figures are development placeholders, not animated
characters. Both games run windowed; allow a few seconds for background updates.

## 5. Confirm it is actually one server with two players

In the **host's** tilde/backtick console, enter:

```text
status
```

Expect two connected players, `FateHost` and `FateGuest`, on `tpp_test`. The guest
uses a 127.0.0.1 network address; the host's own client may show `loopback`.
Seeing the same-looking room in two windows alone does not prove co-op.

Move in each window in turn and verify that the other window sees that player's
figure move. A rigid/non-walking pose is expected from the placeholder model.
Do not enable cheats on either client. On the host, query `cheats` and expect 0.
On the guest, `cl_thirdperson` should remain usable despite having no local
running server (the prior cheat-protected implementation did not allow that).

## 6. Prove camera settings are independent

Leave the host at side 20, height 16, range 80. On the **guest**, enter:

```text
cl_thirdperson_side -20
cl_thirdperson_range 100
```

Confirm only the guest view changes. Query the host's cvars to verify its values
remain 20 / 80. Toggle the guest to first person and back if desired:

```text
cl_thirdperson 0
cl_thirdperson 1
```

Again, no cheats or map restart should be required. Test the guest's movement,
jumping/crouching and camera near the walls/column, not only the host view.

Quit the guest normally with F10, keep the host running, and launch the same
guest `launch-join.cmd` again. It should reconnect with side -20 / range 100;
the host should retain its own settings. Each runtime stores its own
`mygame\config.cfg` and `mygame\logs\console.log`.

## Acceptance and next checks

- [ ] Host `status` lists both named players in one server.
- [ ] Each window sees movement of the other player.
- [ ] Both clients can move/collide and use third person with cheats 0.
- [ ] Changing/toggling the guest camera does not change the host camera.
- [ ] Guest quit/reconnect retains its settings without overwriting the host's.
- [ ] No fatal error, dropped map, invisible remote player, or sustained obvious
  prediction corrections occur during the basic local test.

Send a screenshot of the host `status` output and, if possible, both game views.
This is a PR checkpoint after the real Windows checks pass, not merely after
unit tests. The camera-settings work already reached its own verified checkpoint;
no PR is opened or merged automatically by these scripts.

After basic join/movement passes, separately test map transitions (host uses
`gamemap tpp_test` for a same-map transition), camera values across the transition,
and simulated latency in a later controlled step. A same-PC test does not prove
WAN/latency correctness, LAN reachability, combat replication or persistent RPG
state. Classes, XP, skills and inventory persistence are not implemented yet.

## If connecting fails

- Close other Q2PRO instances, start the host first, and use the guest's **join**
  launcher. Repeated `Connecting...` is not a success.
- If the host log says `Couldn't open server UDP port`, another process may be
  using port 27910. Stop and report the error rather than opening random ports.
- Do not add router port forwarding or change the bind address to `0.0.0.0` for
  this local-only test. Do not disable Windows Firewall globally. If Windows
  shows a permission prompt or connection still fails, send its exact message.
- Report both runtime logs and which launcher was used. Each log should show
  its own isolated search paths. A successful room compile is not proof that
  the guest connected.

## Automated checks

The stdlib suite checks staged launch arguments, all three required config
copies, a join-only config execution plan, host-only rules/map startup, distinct
names, no camera overrides, fail-fast missing-input behavior and config-file
isolation between two staged directories. The config-plan parser and PE/BSP
fixtures are test aids; they do not run the Windows engine or real sockets.
