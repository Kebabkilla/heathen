# Camera-first targeting: non-firing authority checkpoint

## Selected gameplay contract

The user chose **camera-first targeting**, replacing the earlier character-aim
recommendation. The point beneath the camera-center marker is the intended
point. Character aim/attack direction will converge toward that point, not toward
leg facing. Camera position must never extend melee reach or authorize an attack
through cover. Damage, actor eligibility and attack collision stay in the game
DLL. Clients will not submit authoritative hit, target or damage claims.

This checkpoint implements **only a non-firing targeting diagnostic**, not a
playable melee attack. Existing upstream weapons, `aimfix`, inputs, aim-facing
entity angles, body/leg planning and prediction are unchanged. The old eye-ray
checks remain available but no longer describe the chosen gameplay aim contract.

## What is implemented

- Host `g_cameraaimcheck` defaults to 0, unarchived, with no config forcing it.
- Client `cameraaimcheck` takes no arguments and requires an active live
  connection (not a demo). It snapshots the **applied** local camera preferences:
  third-person on/off, range, height, side and orbit. It sends a normal one-shot
  game command. Nothing is sent automatically on connection, slider movement or
  every frame; no stock protocol fields or new service opcode are involved.
- Settings are finite-checked, range/height/side bounded to the existing menu
  limits (40..160 / 0..64 / -64..64), and orbit normalized to -180..180. Snapshot
  clamping does not write the player's archived cvars. F6 uncommitted drafts are
  deliberately excluded: Apply/Done, then return to gameplay before testing.
- Game validates every argument independently, including finite/bounded numeric
  settings and strict mode 0/1. It never accepts an origin, target, entity ID,
  screen coordinate, hit result or damage. Settings are diagnostic preferences,
  **not proof of what a modified client rendered** and not persisted state.
- Game requires a living connected normal player and rejects spectator,
  intermission and nonfinite server state. Valid requests are limited to once
  per requester per second, including server tick zero; clock rewinds do not
  leave the requester locked out. Cooldown fields reset on spawn/new level/load
  and are not added to save-field tables.

## Server trace sequence

All origins/angles start from current server `s.origin`, `viewheight`, `v_angle`.
Lower-body yaw never participates.

1. For third person, reconstruct the existing client's camera geometry: 512-unit
   eye-forward focus, world-up lift, half-pitch retreat, orbit and shoulder offset.
   Sweep a +/-4-unit camera box from the player origin to the desired camera using
   `CONTENTS_SOLID`, ignoring self. Use the clipped endpoint and existing focus
   pitch/orbit yaw for the final camera ray. Embedded sweep => no target.
2. Trace from that camera along its center direction for up to 8192 units with
   `MASK_SHOT`, ignoring self. This includes shot-blocking actors/windows, unlike
   the camera positioning sweep. Embedded intent => no character-path trace.
3. Reject endpoints behind/within one forward-projected unit of the server eye:
   a pulled-in camera hitting a wall behind the player must not turn an attack
   backwards. Otherwise trace **from the character's eye to the camera endpoint**
   with `MASK_SHOT`, again ignoring self. Report blockers separately.

In first person there is no shoulder sweep: the server eye is the camera origin,
with server aim angles. There are at most three traces and three requester-only
text messages per accepted command. No spawned entities, effects, sounds, asset
loads, network broadcasts or damage calls are introduced.

### Reading the output

```text
CAMERAAIM SERVER - NO FIRE / NO DAMAGE
camera=(...) hit=entity
camera target=(...) eye-distance=...
character path=world target-gap=... (not an attack/reach check)
```

- Camera `hit=entity` means an actor/brush/entity blocked the intent ray; it does
  not mean a hostile or damageable target was selected.
- Camera `hit=world` / `range` means world geometry / no collision before range.
- Character `path=world` or `entity` reports the first obstruction from the eye,
  not necessarily the camera's target. Positive target-gap indicates the path
  stopped short. `range` normally means the endpoint was reached without an
  earlier collision; it does not bypass reach/weapon-hull validation.
- `embedded` or `behind/too close` means no usable onward path. Reported distance
  is eye-to-intent distance, **not legal melee reach**.

## Optional center marker

```text
set cl_cameraaimdebug 1
```

Draws an asset-free cyan cross at the center of the final rendered view rectangle,
plus `CAMERA CENTER INTENT - NOT A HIT / NO DAMAGE`. It works with `scr_draw2d 0`
and `crosshair 0`; defaults off and is not archived. It does not trace, send any
network data or show a server-validated hit. It hides for invalid/dead/non-normal
views and tiny view rectangles. Existing yellow `cl_aimdebug` is still an
**eye-ray** diagnostic; disable it during this check to avoid confusing the two.

## Known differences before attack integration

The server reconstructs a current-state camera; it does not receive a rendered
camera position. The real client camera uses prediction/interpolation, smoothed
view offsets, menu drafts and interpolated brushes. First-person kicks can also
differ. Static parity is tested, not frame-perfect agreement during movement.
There is no latency rewind, target lock, aim assist or animation/socket alignment.

The point path from the eye is only an obstruction diagnostic. Final attacks
still require an actual weapon/hand origin, clearance to it, bounded reach,
attack hull/arc/time window, per-swing hit deduplication and actor/friendly-fire
rules. None of those can be inferred from this report. There is no `+attack`
binding added to the asset-independent runtime and no retail combat assets are
introduced. Existing stock weapons have **not** been converted to camera-first.

## Windows check (new targeting only)

Close both games. In the normal build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-cameraaim-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-cameraaim-guest
```

Stop on failure. No Meson reconfiguration or map edit is needed. If staging
reports a source/BSP receipt mismatch, recompile the saved map through the usual
map build first. Use new suffixes if these runtime names already exist. After
both snapshots stage successfully, launch host then guest:

```bat
start "" "C:\game projects\heathen\build-runtime-cameraaim-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-cameraaim-guest\launch-join.cmd"
```

In the **host console**:

```text
set g_cameraaimcheck 1
```

In the observer/client you will aim from:

```text
set cl_aimdebug 0
set cl_cameraaimdebug 1
bind F9 "cameraaimcheck"
```

1. Close the console. Center the cyan cross on the stationary other player in
   the open. Press F9 once, then open the console to read the report. Expect an
   entity intent when the center ray intersects that player and no substantial
   character-path target gap in an unobstructed view. Substantial standing-still
   mismatch should be investigated, not accepted as expected latency.
2. Try a wall/column/doorway edge where the shoulder camera sees farther around
   the corner than the character. Press F9 while aiming. The character path
   should report the obstruction (or reject an unusable close/behind target),
   not silently treat camera visibility as permission to attack.
3. Optional: Apply a left-shoulder setting through F6 and repeat; first-person
   mode should omit the camera positioning sweep. Don't repeat accepted pose tests.

A console screenshot from the open case and, if practical, the corner case is
enough for the first Windows checkpoint. This does not ask you to test damage
or hold movement while switching windows. The guest may request its own check;
its local `g_cameraaimcheck` cannot enable the host's gate.

Clean up temporary diagnostic controls when done:

```text
unbind F9
set cl_cameraaimdebug 0
```

Only unbind F9 if you assigned it for this check; restore your prior binding if
it had one. Host `set g_cameraaimcheck 0` disables further trace requests. Use
only an updated Heathen test host; old servers may echo unknown commands as chat.

## Automated verification

108 tests pass. New compiled-C harnesses exercise actual client command, server
parsing/trace functions, accepted client camera function and center-marker draw.
Coverage includes bounded applied preferences, finite/malformed/extra arguments,
no automatic requests, host/living-player guards, cooldown, camera hull/masks/self
ignore, embedded/behind/occluded results, first person, and preservation of player
state except the diagnostic cooldown. Server/client camera geometry is compared
across 32 shoulder/orbit/crouch/pitch/pull-in combinations. Marker tests check
viewport-center coordinates, active-player guards and independence from hidden
HUD/crosshair toggles. Existing eye diagnostics and pose tests remain enabled.

Normal and UI-disabled/variable-FPS builds pass. **Basic Windows camera-first targeting
and corner-obstruction acceptance passed.** Mocked traces do not prove live BSP collision, server/
client timing or weapon correctness. FGD gains a command-only comment, no new
entities or map keys. No generated binaries or assets are committed.

## Accepted Windows checkpoint (screenshots 89/90)

The user aimed at the stationary other player up close: camera `hit=entity`,
`eye-distance=108.2`, character `path=range`, `target-gap=0.00`.
Then from behind a pillar: camera `hit=entity`, `eye-distance=293.6`, character
`path=world`, `target-gap=275.36`. This confirms camera intent and character
obstruction remain separate in those static cases. Camera visibility did not
remove the pillar from the character path. These checks do not establish attack
reach, damage, moving/latency behavior, target locking or every camera setting.
No repeat of this accepted baseline is required for later melee-only testing.

## Follow-up: dummy-only melee

The [melee test](melee-test.md) now reuses the camera-intent query for bounded,
character-origin collision samples and real damage against training fixtures
only. `cameraaimcheck` stays non-firing and retains its accepted report. The new
attack has its own host gate/cooldown and does not convert stock weapons or infer
melee acceptance from these camera screenshots.
