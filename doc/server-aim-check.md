# Non-firing server eye / sample-muzzle check

This is the next authority-side diagnostic after the client-only eye marker.
It does **not** implement attacks, melee, hits, damage or independent body/legs.
Existing upstream weapon code and `aimfix` behavior are unchanged.

## Controls and authority

The host enables the diagnostic in its game console:

```text
set g_aimcheck 1
```

Then either player issues in their own console:

```text
cmd aimcheck
```

Use the explicit `cmd` prefix to send the command to the game DLL. `g_aimcheck`
is a server-owned game cvar, default 0, not archived/networked as a preference,
and not set by our configs. Changing it on a guest's local client does not enable
the remote host. It does not enable cheats or attack bindings. It is a manual
local-test tool, not an automatically sampled HUD or a production/public-server
telemetry feature. At most three point traces and four text messages are produced
per accepted command; do not bind it to a held key or continuously spam it.
Disable on the host after the test:

```text
set g_aimcheck 0
```

The command accepts **no arguments**. It uses the requesting entity's server
`s.origin`, `viewheight` and `client->v_angle`, never
a client target/origin claim or shoulder-camera cvar. Disabled, dead, non-active,
spectator and intermission cases do not perform traces. Responses go only to the
requesting player, not broadcast; either player can request their own result
when the host has enabled the tool.

1. Eye intent: server eye forward 8192 units, `MASK_SHOT`, ignoring the requester.
2. Sample-origin clearance: server eye to a fixed offset of **24 forward, 8 right,
   8 below the eye**, also `MASK_SHOT`. This offset is a diagnostic fixture, not
   any equipped weapon's actual origin, handedness preference or melee reach.
3. If the eye is not embedded and sample clearance is clear, trace from that
   sample origin toward the eye ray's endpoint, again ignoring the requester.

All-solid/start-solid results stop the relevant path. Blocked clearance prevents
tracing onward from an unreachable origin. No client inputs beyond the usual
server-processed movement/view commands influence these vectors. The command
does not modify those commands or player state.

## Reading the output

The header is `AIMCHECK SERVER - NO FIRE / NO DAMAGE`. Lines report the server eye,
its result/endpoint, the sample origin/clearance and the sample path/endpoint.

- `hit=world`: the eye ray hit world geometry.
- `hit=entity`: an entity blocked it, including solid brush models, players or
  other `MASK_SHOT` blockers. It is not necessarily a damageable target.
- `hit=range`: no collision before the 8192-unit endpoint, not a confirmed target.
- `hit=embedded`: eye trace started/all-solid; no sample-origin/path check follows.
- `clearance=clear`: the **point segment** to the sample origin was unobstructed.
- `clearance=blocked` / `embedded`: no onward sample-path trace is performed.
- `sample path=world/entity/range`: raw collision result from the sample origin
  toward the eye endpoint. At exactly the endpoint the trace may report no earlier
  collision (`range`) even if the eye hit a surface. This is not a damage decision.
- `eye-end gap`: geometric distance from the sample trace's end to the eye trace's
  end, not an accuracy score. A gap can reveal intervening geometry; zero alone
  does not prove the same entity/surface or a legal weapon attack. Embedded sample
  paths report no usable endpoint/gap.

Unlike `cl_aimdebug`, these traces include players/shot-blocking entities and use
server positions at command-processing time. The client dot is still world/brush
only and uses a predicted/interpolated eye with visual offsets. Do **not** expect
identical coordinates during movement, against players, or with eye bob/kicks.
Server output is not projected onto the client screen and doesn't turn the yellow
dot into an authoritative reticle.

## Windows build / staging

Close old games. Save your sandbox if edited. Update and rebuild:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfiguration or map recompile for this code-only milestone. Recompile
the map first only if its source changed since the last successful build. Use
the same map basename as your existing sandbox:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-serveraim-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-serveraim-guest
```

Substitute another basename if yours differs; use `-02` for both new names if
needed. Launch these exact snapshots, not older sandbox/texture copies:

```bat
start "" "C:\game projects\heathen\build-runtime-serveraim-host\launch-test.cmd"
```

Wait for the host room, then:

```bat
start "" "C:\game projects\heathen\build-runtime-serveraim-guest\launch-join.cmd"
```

## Live acceptance checklist

The user supplied Windows console output confirming the initial wall test
(`hit=world`, `clearance=clear`, zero endpoint gap) and the near-wall test
(`clearance=blocked`, no onward path line). This accepts those basic cases only;
camera-only invariance, crouch, guest isolation and disabling remain separate
checks. No weapon-hit accuracy or lighting fix is inferred from that screenshot.

1. Before enabling the host switch, `cmd aimcheck` reports disabled.
2. Host `set g_aimcheck 1`. Stand still facing an open wall, run `cmd aimcheck`:
   expect `hit=world` and normally `clearance=clear`. Screenshot the full output.
3. Face a wall from very close range: when the 24-unit forward/8-unit side sample
   crosses it, expect blocked/embedded clearance and no sample-path line.
4. At fixed position/view angles, change camera distance/height/side, Apply/close,
   then repeat: server eye/endpoint should not change merely from camera framing.
   Do not move the mouse/player while comparing. Client-dot projection can change.
5. Crouch and repeat; server eye Z follows authoritative crouched `viewheight`.
   Repeat standing, looking up/down. Use safe space, not a spawn embedded in a brush.
6. Guest runs `cmd aimcheck`: its response appears only on the guest and uses its
   own location. Looking at another player may report `entity`; HP stays unchanged.
7. Host disables the switch. Both players should get disabled reports, while
   camera, movement and co-op continue unchanged.

## Scope and verification

`src/game/g_cmds.c` contains the command/trace classification;
`g_main.c` registers the off-by-default cvar; `g_local.h` declares it. Tests extract
actual functions and use real game types, actual AngleVectors/G_ProjectSource,
and mocked engine collision/printing imports. They cover guards, standing/crouch,
yaw/pitch, requester-relative origin, trace masks/ignored entity, point-origin
clearance, embedded/no-hit/world/entity paths, response recipient and byte-for-byte
preservation of player/client/level state. All 52 tests and normal plus
no-UI/variable-FPS builds pass. This is not a live BSP/network/weapon validation.

No new entities/FGD properties, entity spawns, allocations, saved fields, protocol,
client rendering, prediction/pmove, maps, weapons, attack binds or Meson changes.
`game.fgd` stays unchanged because no entity definition or editable key changes.
Before combat, choose the actual eye-vs-camera aim contract, weapon/melee origin,
hull/arc, range, actor validity and server obstruction rules; these point traces
are not a reusable damage validator yet.

## Subsequent targeting decision

The user has now selected **camera-first targeting**, not eye-direction targeting.
See [the camera-first checkpoint](camera-first-targeting.md) for the bounded
preference request, server camera reconstruction, independent character-path
obstruction check and optional cyan center marker. This older eye diagnostic
retains its original meaning; it is not silently converted into a camera reticle
or an authoritative attack validator.
