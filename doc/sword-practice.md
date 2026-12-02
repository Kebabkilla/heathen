# Combined update: stable sword grip and repeatable practice

**Latest development batch:** [hostile co-op encounter + block/parry](sentinel-combat.md)
includes default mouse controls and the look-pitch fix, in one combined update.

This is **one update/checkpoint** for the movement-jitter fix and the following
practice-loop milestone. Screenshots 102–103 already confirmed that the custom
sword appears and the second player sees it. No remodeling, re-export or repeat
of the accepted basic camera/guard checks is requested.

## 1. Update both players together

Close both game windows. In your normal Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

Stop if that fails. No new external dependency, bind change or manual Meson
configuration is needed; Ninja picks up the added game source automatically.
This update changes both the engine renderer and game DLL, so do not reuse an
old staged executable with only a new DLL.

## 2. Stage two fresh snapshots, keeping your imported sword

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-practice-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-practice-guest
```

Both outputs must say **`Sword asset: registered custom pilot`**. Your registered
import is copied, not replaced in the source registry. If they say `generated
fallback`, stop and keep your existing art/runtime safe; see
[the existing registration instructions](blender-sword-to-game.md). This update
does not require re-exporting an already registered pilot.

If a staging folder already exists, use a fresh suffix in **both** the stage
and launch paths. If staging reports a stale map build receipt, rebuild your
saved map with the usual workflow, then stage again; no map edit is required.

```bat
start "" "C:\game projects\heathen\build-runtime-practice-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-practice-guest\launch-join.cmd"
```

The first starts the co-op host; the second joins, using a separate runtime.
The standalone launch remains `game mygame`, deathmatch off, co-op on.

## 3. Host settings, once per server launch

On the **host** console:

```text
set g_swordequip 1
set g_meleetest 2
```

These remain opt-in, default-off server settings. A guest menu cannot change
them. If either is missing, starting practice shows the required settings on
screen instead of silently creating nothing.

For the simplest four-hit practice loop, leave the optional dummy guard off.
If you previously enabled it in this server session, use:

```text
set g_meleetestguard 0
```

This is not a change to the already accepted frontal-guard rules. With guard
on, front attacks should still be blocked and side/rear attacks can damage.
Shove and alternating sweeps retain their existing optional server controls;
practice does not silently change any of them.

## 4. Each player uses their own Equipment menu

1. Face an open, reasonably level floor, away from walls and the other player.
2. **Escape → Equipment → Select sword**.
3. Choose **Start/reset sword practice**, then **Resume**.
4. The target appears 96 units ahead. Walk closer before swinging: damage reach
   is still the server's short character-origin sweep, not the camera distance.
5. Aim at the target and **press primary attack once per swing**. Existing binds
   are unchanged; this is not a hold-to-autofire weapon.

Feedback now appears on screen:

- **HIT — target 75 / 50 / 25 HP** after successive unblocked hits.
- **TARGET DESTROYED** on the fourth hit.
- **BLOCKED** with unchanged HP if the optional frontal guard catches the hit.
- **MISS** after a complete swing without a dummy contact.

The target returns at its recorded practice spot with **100 HP**, approximately
two seconds after destruction. It does not respawn inside either player or
through a new obstacle. If the spot is occupied or unsupported, a message says
it is waiting; the server retries once per second, without repeating the notice
every tick. Move away from the old target spot and it should return.

**Start/reset** replaces your fixture with a fresh placement ahead of you. Wait
for swing recovery first. **Stop sword practice** clears only your practice
fixture/session. Each player can have a separate fixture; both remain ordinary
training dummies, so either player can strike one. There is no friendly fire.
Console equivalents, if useful:

```text
cmd swordpractice start
cmd swordpractice reset
cmd swordpractice stop
```

Legacy `cmd meleetarget` / `cmd meleetarget clear` still work as one-shot
fixtures, but explicitly end your repeatable session. Practice needs the sword
selected; it explains that on screen if you are using Stock or Unarmed.

## One combined live check

Please check these together, rather than rebuilding between them:

1. **Grip stability:** walk, strafe, turn and crouch with the sword selected.
   It should stay with the rendered right hand, locally and in the second
   player's view. The deliberate stepped body animation can still step; the
   sword should not independently jump relative to that hand. Existing smooth
   and stepped settings retain their movement behavior.
2. **Discoverable target and feedback:** use the Equipment menu to start
   practice; approach, land four unblocked hits, and see the HP messages.
3. **Repeatable loop:** after destruction, step clear of the old target spot
   and see it return at 100 HP without another console command.
4. **Player isolation:** if both start practice, stopping one player's practice
   should leave the other player's target/session alone.

A screenshot or short description is enough if anything differs; especially
note whether any remaining jitter is local, observer-only, or both. The optional
waiting/cleanup cases below are documented behavior, not a request for another
full acceptance checklist.

## Implementation boundaries

- Client attachment uses the **same per-pass cached render entity** as the
  upper body, including local prediction, remote interpolation, torso yaw,
  right-arm walking-frame offset, crouch and chosen frame stepping. There is no
  separately interpolated child-origin correction. Active blade rotation
  retains the committed server stroke. This is a placeholder grip, not a bone
  socket or a general importer for animated player hands.
- The authoritative camera-first melee query, current server character origin,
  reach, sample collection, timing, 25 damage, once-per-swing contact list,
  guard, shove and optional alternating direction remain in the game DLL.
  Neither the model nor the render cache can claim hits.
- Respawn checks use a full dummy hull and walkable BSP support, including both
  players as blockers. Respawns run **after all players' attack updates**, never
  midway through another player's sample groups. No damage/think callback is
  added, and target deletion cannot leave a dangling session pointer.
- Death, spectator/disconnect, equipment changes, disabled gates, intermission,
  respawn/teleport, or moving over 512 units from the anchor end practice. Map
  changes and loading clear the transient session; saved practice fixtures are
  removed, including orphaned marked fixtures. Map-authored dummies are not
  marked or automatically respawned. Practice must be started again afterward.
- No persistent inventory, XP, enemy AI, parry input, player damage or movement
  prediction/pmove change is part of this milestone. No copyrighted assets or
  generated binaries are committed, and existing custom art is untouched.

## Verification

- Full Python/C regression suite: **136 run, 135 passed, one optional Blender
  integration skip**. Actual C practice and melee helpers are exercised with
  mocked collision/damage imports: gates, command arguments, placement failures,
  four timed hits/HP feedback, blocked/missed swings, delayed respawn, occupied
  and unsupported spots, retry throttling, edict reuse, independent players,
  and session cleanup. Existing separate actual `T_Damage` tests still pass.
- Standard build and UI-disabled/variable-FPS build pass without new warnings.
- Five extracted actual-C harnesses pass **ASan + UBSan**: server equipment,
  equipped attack validation, client input/attachment, camera snapshot, and
  repeatable practice.
- These are automated checks, **not** proof of live Windows movement smoothness,
  BSP collision, packet-loss behavior, or a save/load round trip. The combined
  live check above is pending; the earlier sword-visibility confirmation stands.
