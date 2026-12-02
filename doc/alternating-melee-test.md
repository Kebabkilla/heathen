# Optional alternating timed sweeps

Host `set g_meleetestalternate 1` opts timed mode 2 into forward/return collision
ordering. Default 0, unarchived; launch configs and ordinary bindings unchanged.
This is groundwork for swing animation/combos, **not** an animated equipped sword,
a combo damage bonus, queued attack, auto-repeat or new player-damage mode.

## Server contract

- First timed attack: the accepted sample order 0,1,2 / 3,4,5 / 6,7,8.
- Next completed timed attack: exactly those same endpoints in reverse order
  8,7,6 / 5,4,3 / 2,1,0. The next returns to the original order.
- Both use the unchanged ages: no samples F/F+1, three samples each F+2/F+3/F+4,
  recovery F+5..F+7, completion F+8. Direction and whether this is an alternating/
  return sweep are committed when the server accepts the request.
- No new reach/width, pitch change, fan-angle change, damage amount or cooldown.
  Each sample still begins at the current character eye, with camera-first
  intent validated by the existing server query. Leg yaw never redirects it.
- A whole-swing contact set is still shared across all three sample groups,
  including blocks. Reverse order cannot hit/renew the shove on one target
  repeatedly. The optional guard and grounded shove remain independent options.
- A sequence advances **only on normal completion**, regardless of whether that
  completed attack hit, missed or was blocked. A rejected/busy/invalid request
  cannot consume the pending side. There is no combo timeout or damage reward.
- Cancellation clears attack and pending side. Death, spectator/inactive state,
  disconnect, respawn, map/load resets and the existing active teleport/tick-gap
  cancellation therefore cannot carry an interrupted return into a new attack.
- Idle updates clear the pending side when timed mode/alternation is disabled or
  the player is not active. Mode-1 strikes clear it too, and remain instantaneous
  forward fans. No pending attack/side is serialized or networked as client aim.
- Disabling alternation during an active return does **not** reverse that already
  committed return. Normal completion while disabled clears the next side.
  Enabling alternation halfway through a baseline swing doesn't retroactively
  mark it alternating or advance a chain. A subsequent enabled attack starts
  forward. Momentary option changes between server observations aren't events
  and don't imply a forced reset.
- Each client has independent transient state. Repeated calls on the completion
  frame cannot toggle the side twice. Nothing automatically starts a next attack.

When enabled at attack start, the server adds a diagnostic line:

```text
MELEE alternating sweep: forward.
```

or `return.`. Existing timing, HP/block and completion reports remain. These
labels describe sample order, not left/right world coordinates or final animation.

## Optional visual exercise, not a development blocker

Use a freshly updated/built/staged runtime pair and the existing melee-test
binding. No map/model change or Blender work is required. Host console:

```text
set g_meleetest 2
set g_meleetestalternate 1
set g_meleearcdebug 1
```

On clear floor, face open space and perform one attack, wait for recovery, then
another. Expect forward then return diagnostics; short-lived sample lines should
progress in opposite orders. A third attack is forward again. Keeping each
attack in the same direction makes the comparison easiest, but steering during
an active swing still must not redirect its committed damage direction.

Optional combinations: `g_meleetestguard 1` retains the accepted dummy front
block/rear damage rule; `g_meleetestpush 1` adds the separately documented grounded
shove only after actual HP loss. Both default off. This feature does not need a
new binding and doesn't change the saved ordinary controls.

Disable with `set g_meleetestalternate 0`. No repeat of accepted unguarded melee,
guard or pose baselines is requested. Live Windows alternating-order acceptance
is not claimed or required to continue unrelated implementation.

## Automated verification

129 tests run: **128 passed, one optional Blender test skipped**. Normal and
UI-disabled/variable-FPS builds compile. Extracted actual-C regressions verify:

- Exact endpoint equality between forward and reversed return samples, same
  range/tick windows and third-attack return to baseline order.
- Default off, invalid/busy requests, repeated completion calls, cancellation/
  missed ticks, separate players, idle gate/life resets and mode-1 sequence reset.
- Option snapshot behavior when enabled/disabled during an active attack.
- One blocked contact, damage dedup and optional impulse on a reverse sweep.
- Explicit map/load resets and absence from save fields.

Existing actual damage, guard, shove, lifecycle, camera and prediction regression
suites stay enabled. Automated mocked traces don't establish live packet-loss,
BSP collision, save/load or rendering acceptance. No new save callback, network
service, asset, dependency or client prediction/stock weapon code is added.

Alternating-state, grounded-shove, actual command/camera-convergence and actual
disconnect C harnesses also pass AddressSanitizer + UndefinedBehaviorSanitizer.
