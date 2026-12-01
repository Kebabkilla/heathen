# Server-owned pose baseline (not remote split rendering yet)

PR #7 merged the accepted lighting/normal and local split/directional previews.
This is the next small co-op foundation: compute a per-player lower-body plan
in the game DLL from server-owned inputs, before designing snapshot transport.

## Why a separate baseline?

The existing networked `s.angles` remains aim-facing. Changing it to leg facing
would remove the separate aim direction needed by observers. Packing leg data
into unused-looking skin/effect/frame fields would silently couple this feature
to unrelated protocol behavior. Neither workaround is used here.

This milestone does **not** synchronize or render a remote split pose. It gives
us server-owned state and a controlled way to inspect it from either connected
client. Dedicated pose transport, interpolation and remote draw integration are
future work, not implied by a console report.

## Implementation

- `inc/shared/player_pose.h` contains the accepted pure turn/sector math.
  Client wrappers preserve previous local behavior and tests. Game and client
  modules compile the same rules; this isn't movement prediction code.
- Host-controlled `g_posecheck` defaults to 0, unarchived. When enabled,
  `G_UpdatePlayerPose` runs once per eligible player's server end-frame, after
  world effects and before animation frame selection.
- Each `gclient_t` has private transient pose state: normalized aim yaw, lower yaw,
  gait bank, grounded movement, crouch, speed, tick and reset history.
- Input is server `v_angle`, actual `ent->velocity`, `ent->groundentity` and
  server pmove crouch state. No caller-supplied pose, position or target is accepted.
- Grounded speed >=5 selects four-way motion using the shared hysteresis and
  bounded target rules. Idle uses the accepted soft 45-degree cone. Lower turn
  uses fixed server FRAMETIME (0.1 seconds); client preview uses render time.
- No claim that raw server values exactly equal an interpolated client preview:
  clocks, snapshot latency and sampling differ, even though math is shared.
- Duplicate same-tick updates don't advance turn twice. Invalid/inactive/dead/
  spectator/non-player/intermission views invalidate the state. Tick gaps,
  rewinds, respawn changes, large origin jumps and teleport event/time state
  reset rather than rotating from stale state. Nonfinite aim/speed invalidates.
- Ordinary spawn already clears the client struct. Save/load explicitly clears
  pose/report fields. They aren't added to save-field tables and don't require
  a new save format. They aren't authoritative persistent RPG data.

No network fields/messages, `s.angles`, player frame numbers, input, movement,
collision, aim, damage, inventory or animations are overwritten. New FGD comment
clarifies there are no map entities/keys for this diagnostic. Existing snapshot
and server aim semantics are unchanged. No extra assets or dependencies.

## Report

From a client connected to the test host:

```text
cmd posecheck
```

Requires host `g_posecheck 1`. It accepts **no arguments**. The command prints a
header followed by each connected in-use player's slot/tick and computed fields:

```text
SERVER POSE CHECK tick=... - PLAN ONLY / NO REMOTE SPLIT DRAW
slot=... tick=... aim=... legs=... bank=... moving=... ground=... crouch=... speed=...
```

Bank mapping: 0 forward, 1 backward, 2 left, 3 right. When not moving, bank is 0
as a neutral default, not evidence of a walking animation. Stale/inactive states
are marked unavailable. Slot numbering is entity numbering (1-based), not a
chosen network target. No player name strings are injected in this report.

Response uses `gi.cprintf` only to the requester, never broadcasts. Requests are
limited to once per requester per second; faster repeated requests are silent.
It prints no automatic per-frame spam and doesn't force an extra planner update.
A reported pose may be from the previous completed server tick. Wait a tick after
enabling, spawning or loading before expecting a valid state. Disabling the host
toggle stops planning and reports; existing client-local preview toggles are
independent and still default off.

## Windows host/guest check (report baseline accepted)

Close games and rebuild (the game DLL and client headers changed):

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfigure/map edit required. Stage separate fresh snapshots:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-serverpose-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-serverpose-guest
```

Stop on any failure. Recompile the saved map only if staging reports a map/BSP
receipt mismatch, then stage after SUCCESS. Use fresh suffixes for existing names.
Launch only successfully staged snapshots, host first:

```bat
start "" "C:\game projects\heathen\build-runtime-serverpose-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-serverpose-guest\launch-join.cmd"
```

In the **host** console:

```text
set g_posecheck 1
```

Close console briefly, then in either player's console:

```text
cmd posecheck
```

1. Expect two slot lines, with each player's own yaw and state. Changing a guest's
   local preview toggles must not configure the host or another player's state.
2. Have one player stand still and rotate a little, then farther: aim changes;
   lower yaw can lag inside the idle cone and catches up outside it.
3. Move that player forward/backward/left/right, then diagonally. Sample reports
   while moving (a helper/second window can request): bank reflects server motion
   and lower yaw plans accordingly. One player's motion must not overwrite the
   other's state. Keep at least a second between requests.
4. Crouch/jump/stop: crouch/ground/moving fields respond to server state; no
   directional movement plan while airborne. Movement/camera remain unchanged.
5. Optionally toggle the existing local body/split/leg previews for comparison,
   but **do not expect the other player's split mesh yet**.
6. `set g_posecheck 0` on the host disables the diagnostic. No saved preference.

Windows screenshots first showed two valid stationary slots from host and guest.
A subsequent live moving report shows tick 2506 with slot 1 MOVING=1, bank=3,
and tick 2546 with slot 1 MOVING=1, bank=2. Slot 2 remains MOVING=0 at speed 0
in both samples. This accepts the report/independent per-player motion baseline;
no repeat screenshot is required for this check. A nonzero aim/leg yaw difference
for a stationary slot is permitted by the idle cone, including across 0/360.

These console reports establish server planning, not remote split rendering,
transport reliability, all lifecycle cases or final animation quality.

## Verification

97 automated tests pass. Actual extracted game update/report runs with real game
structures and mocked console imports: separate players, server inputs, cardinal
banks, idle/diagonal turning, fixed tick/duplicate guard, invalidation/reset cases,
read-only entity/player state, default-off/argument guard, requester-only output,
throttle and stale-state handling. Existing client direction/wrap/hysteresis tests
now execute the shared math. Save reset/scope/dispatch ordering are source-checked.
Normal and UI-disabled/variable-FPS builds compile. The Windows co-op report
baseline is accepted as recorded above. Save/load smoke and future pose transport/
remote visuals remain separate checks.

## Follow-up: opt-in transport/observer prototype

The [remote pose preview](remote-pose-preview.md) now adds a separate host gate,
explicit updated-client capability and versioned private side-channel. This
baseline's report/aim fields retain their meaning; the new work isn't silently
enabled by g_posecheck and is not an atomic entity-snapshot extension. Remote
rendering still requires its own live Windows acceptance.
