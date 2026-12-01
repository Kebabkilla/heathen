# Opt-in live remote split-body preview (private Heathen v1)

The two-slot server pose report was accepted on Windows. This milestone sends
that computed leg plan to subscribed observers and draws remote split boxes.
**Windows local/remote preview check accepted by the user.** It is not a production
character protocol, stock Q2PRO compatibility promise or persistent RPG state.

## Safety/negotiation boundary

- Host `g_posebroadcast` defaults to 0 and is not archived.
- An updated observer explicitly runs `posefollow 1`. This connection-local
  command sends `posecap 1`, a capability/version request, not pose inputs.
- Game accepts only version 1 (or 0 to unsubscribe), no extra arguments, and
  requires broadcasting enabled. Only subscribers receive the private service.
- **Do not manually issue `cmd posecap 1` from an old/unmodified client.** It cannot
  decode the new service. Use updated executables/game DLL on the test pair.
- No automatic handshake is sent to arbitrary servers; no normal protocol minor
  or stock capability claims are changed. Old servers may treat the unknown
  request as chat; they won't supply this feature. This is a controlled test.
- No subscription is saved. Disconnect, new level, load and client state clear
  invalidate it. Ordinary respawn preserves an existing subscription. Reissue
  `posefollow 1` after reconnect/map/load. Renderer refresh clears cached model
  handles, not the active live network subscription.

No ordinary entity angles/frames, skins, effects, configstrings or prediction
fields are repurposed. The torso still gets interpolated aim-facing entity yaw.
The server-owned planner runs if either g_posecheck or g_posebroadcast is enabled;
reporting remains independently guarded by g_posecheck. Clients cannot submit
an aim, leg yaw, gait bank, health or damage value through the capability command.

## Explicit side-channel format

A private service opcode **27** (`svc_heathen_pose`) is appended after all
players' end-frame plans are computed. This is an independent unreliable message,
not an atomic extension of the entity snapshot. It never blocks snapshot receipt
and no reliable backlog of per-tick poses is created.

Payload v1 (all integers little-endian):

| Field | Bytes |
| --- | ---: |
| Version = 1 | 1 |
| Positive server planning tick | 4 |
| Count, 0..8 | 1 |
| Each record: entity number | 2 |
| Each record: lower yaw, full turn / 65536 | 2 |
| Each record: respawn-frame generation modulo 65536 | 2 |
| Each record: flags | 1 |

Flags: bits 0..1 = forward/back/left/right bank; bit 2 = moving; bit 3 = grounded;
bit 4 = crouched. Other bits and moving-without-ground are rejected. Duplicate
entity numbers, invalid version/count/number/tick, wrong size or truncated input
are rejected before live cache changes. Standard parser underflow policy drops
malformed streams rather than continuing at an unknown message boundary.

Maximum **63 bytes including opcode per recipient per tick** (up to ~630 bytes/s
at 10 Hz before normal network overhead). Each full replacement batch contains
up to eight other valid current players in the viewer's PVS, omitting self,
SVF_NOCLIENT, disconnected/inactive/stale plans. No positions are added. Regular
entity visibility remains required to draw; a pose never creates an entity.
This small-co-op limit is intentional; larger matches need a different budget/
fairness design (higher slots beyond the first eight eligible entries fall back).

Client validates then ignores reordered/duplicate ticks. Omitted slots invalidate
immediately on the next complete batch. Spawn-generation changes, teleport events
and expired samples reset smoothing. A 16-bit generation is a lightweight visual
reset marker, not a globally unique identity or gameplay authority.

## Rendering and fallback

- `posefollow 1` enables only **other players'** split draws. It doesn't enable
  or require the three local preview toggles. Own view/movement is unchanged.
- `bodypreview 1` enables the three local switches together; `bodypreview 0`
  disables all three. `bodypreview` alone reports their individual values, so
  mixed diagnostic settings remain visible. This convenience command is local
  only, works without a server, and never requests a remote subscription. The
  original individual cvars remain available; defaults and archival flags are
  unchanged. Neither command substitutes for host `g_posebroadcast 1`.
- Smooth lower yaw on the shortest arc from the previously displayed sample
  toward the new sample over 100 ms. No movement extrapolation. Pose arrival and
  entity interpolation have separate clocks; this prototype isn't tick-perfect
  torso/leg synchronization under jitter.
- Upper yaw uses existing interpolated entity aim. Both parts remain yaw-only,
  with pitch/roll zero. Use the existing directional lower banks, frames/backlerp,
  skin, origin/oldorigin, scale and alpha, without drawing another full body.
- Require a fresh sample <=500 ms old. Missing/stale data, local player, demo,
  unsupported model/effect/flags/frame, teleport event or missing split assets
  fall back to the existing full entity. Death ranges >=173 are excluded.
  Host disabling broadcast falls back after the freshness window.
- Uses reserved generated male placeholder identity, not geometry inspection.
  **Do not use with custom art replacing `players/male/tris.md2`.** Final rigs,
  attachment sockets, foot planting and blended transitions remain future work.
- The tiny linked compatibility weapon and special-effects code paths retain
  their existing behavior. No remote combat alignment or damage behavior added.
- Standard client demos/GTV do not copy this private message; server MVD recording
  omits it. Playback therefore keeps normal full models. This is intentionally
  live-only; it is not compatible remote-pose demo recording support.

`posefollow` with no arguments prints requested state, last received tick and
fresh entry count. Requested=1 alone is not proof the host accepted or supplied
poses. `posefollow 0` clears the client cache immediately and unsubscribes.

## Windows host/guest visual check

Close both games and rebuild **both engine and game** in the usual prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfiguration or map edit is needed. Stage fresh host and guest:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-remotepose-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-remotepose-guest
```

Stop on failure. Recompile the saved map only if staging reports a map/BSP
receipt mismatch; stage after SUCCESS. Use fresh suffixes if names already exist.
Launch only after each respective snapshot stages successfully, host first:

```bat
start "" "C:\game projects\heathen\build-runtime-remotepose-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-remotepose-guest\launch-join.cmd"
```

In the **host console**:

```text
set g_posebroadcast 1
```

In the **observer's console** (host or guest):

```text
posefollow 1
```

Expect `Heathen pose v1 subscription accepted.` Close console briefly, then
`posefollow` alone should show an advancing/nonzero tick and a fresh entry when
the other player is eligible/in the same room. Host g_posecheck is not required.

1. Observe the other player while they turn slightly standing still: shoulders/
   head follow aim while legs can hold direction. Turn farther: legs catch up.
2. Observe forward/back/left/right/diagonal movement and crouch. The remote lower
   should use corresponding gait while torso aims. Movement/camera must not change.
3. First observer `posefollow 0`: remote goes back to full-model rendering. Enable
   again. Another observer's preference must not be changed by this action.
4. Enable `posefollow 1` in the other window too and repeat in the reverse direction.
5. Death/respawn/teleport should not keep a stale twisted split body. Dead/effected
   players can deliberately use the normal full fallback. No final death poses claimed.
6. Host `set g_posebroadcast 0`: after at most the freshness window observers
   fall back. No client disconnect/crash. Turn on again if continuing the test.
7. Optional reconnect/map change/vid_restart checks: reconnect/new level requires
   manual resubscription; renderer restart should refresh model handles safely.

Two windows share one keyboard: for an actual continuous movement observation,
use a helper/second PC or a brief clip as available. Don't hold stuck movement
bindings just to capture a screenshot. A turning-pose screenshot plus confirmation
of both observer directions is sufficient for the first check.

## Accepted Windows checkpoint

The user's two-client check showed remote rotation with `posefollow` and a live
status of `requested=1`, nonzero tick, `fresh entries=1` (screenshots 87/88).
They correctly noted that it affects the other player, not the locally controlled
character. After explaining the separate local preview switches, the user
confirmed "everything is fine" and approved continued work. This accepts the
basic local/remote behavior, not unreported packet-loss, save/load, demo or
renderer-restart tests. No need to repeat the accepted turning check.

## Verification and scope

104 automated tests pass, including actual extracted publisher/capability and
client receiver/draw code with real structures and mocked network/renderer calls.
Coverage includes exact codec bytes/bounds/malformed inputs, no messages without
host gate/subscription, unreliable PVS filtering and clear batches, sequence/
generation/teleport/TTL handling, remote-only transforms, frame mapping/upper
isolation, alpha/scale preservation, missing-asset/effects/death fallbacks and
source-checked demo/MVD/lifecycle guards. The local convenience command is also
compiled/run with mocked command arguments/cvars to check mixed-state status,
strict arguments and all-three enable/disable without network dependencies.
Existing aim/prediction and preview regressions still pass. Normal and UI-disabled/variable-FPS builds compile.

### Deterministic transport-fault regression

After PR #8, the receiver harness also exercises scripted arrival faults using
actual extracted parser/draw functions and the engine's byte-reader contract
(`MSG_ReadByte` returns -1 on underflow). The parser explicitly checks each read
before converting it to a byte. Every truncated prefix is rejected without
committing live cache changes; malformed second records cannot partly update a
first record.

The scripted sequence covers dropped updates, duplicates with changed payloads,
reordered empty/nonempty batches, recovery after expiry, overlapping yaw blends,
the exact 500 ms freshness boundary, omission of a previously present slot and
unsigned client receipt-clock rollover. Duplicates/reordered batches must not
refresh the TTL or resurrect a cleared pose. Expired draws return false to retain
the existing full-model fallback; arrival faults never overwrite entity aim or
transforms. No wire-format, subscription, physics or rendering-policy change.

This simulation does not emulate socket queues, the engine netchan, actual
latency or packet loss on Windows. In particular a newly delivered but heavily
delayed higher-tick batch still begins its freshness window at local receipt;
there is no synchronized server/client timestamp in v1. That limitation is
unchanged and must not be described as latency compensation.

These checks are not live two-client packet-loss, save/load, renderer restart or
production multiplayer acceptance. No compiled binaries, generated art, retail
assets, external packages or user's sandbox source are committed. FGD gains only
a comment identifying command-based opt-in, not new entity definitions.
