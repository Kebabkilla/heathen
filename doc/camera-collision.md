# Camera collision regression checkpoint

PR #4 merged the user-verified translucent camera menu. Windows sliders,
Apply/Cancel, saving and independent non-pausing co-op menu use passed.
This follow-up adds regression tests, not a changed camera algorithm. The user
confirmed the wall/column, extreme-setting and held-W menu checks below all
passed: no sticking or flashes through geometry, and menu entry stops movement.
This is the basic camera/input acceptance result, not proof of every collision
edge case, low-clearance geometry or moving-platform behavior.

## Why this is separate

The camera math harness previously mocked the entire `CL_LerpedTrace` call.
It verified that combined shoulder/height/distance offsets reach that call,
but did not exercise the helper's world/bmodel iteration or hit aggregation.
The new test inserts the actual helper from `src/client/entities.c` and actual
`CM_ClipEntity` from `src/common/cmodel.c` into a temporary C harness using real
client types. Only low-level BSP collision queries are mocked.

Checks include, for both normal and extended collision flags:

- World query receives the original anchor/desired endpoint, +/-4 hull and
  CONTENTS_SOLID mask; fully blocked world sweep short-circuits bmodel queries.
- The nearest world or brush-model hit wins, with its endpoint/entity/plane.
- Brush-model positions and angles are interpolated, including yaw wrap from
  350 to 10 degrees along the short route.
- Non-BSP solids and missing clip models are skipped without dereferencing them.
- Start-solid/all-solid flags are retained across trace aggregation.
- The camera math test additionally covers a fully blocked sweep (collapses to
  the player-origin anchor, alpha 0) and finite steep-pitch/max-offset results.

Run:

```text
python -m unittest discover -s tests -v
```

These tests are **not actual BSP geometry, dynamic door/platform, near-plane,
Windows render or co-op runtime tests**. The test room has no moving solid brush
model or dedicated low-clearance fixture. The C harness skips if compatible
`cc` is unavailable; Windows Ninja builds remain required for C-code changes.
No production C, movement prediction, server state, map source, FGD, Meson or
runtime configuration is changed in this follow-up. No new dependencies.

## Short manual check using the working menu runtime

No pull/rebuild/restaging is needed to perform these checks: behavior is
unchanged from the working menu snapshots. Test one player at a time.

1. At your accepted 80 distance / 16 height / 20 side framing, back toward a
   wall while looking into the room. The camera should move closer instead of
   revealing the outside of the room. Move away again and check recovery.
2. Stand near the column and turn slowly around it. Check both shoulder signs
   using F6. Look for flashes through geometry, sudden unrelated jumps or a
   camera that stays stuck after clearing an obstruction.
3. Use F6 to preview the distance/height/side bounds (40..160, 0..64, -64..64).
   Test while close to a wall, not just open space. Cancel afterward to preserve
   accepted framing; don't Apply extreme values unless you want to save them.
4. Exit the menu and try looking steeply up/down, jumping and crouching near
   the column/wall. Check camera and movement separately from the original
   placeholder art. New snapshots add a crouched pose and small locomotion
   cycles, which are separate from camera collision. This room does not establish low-ceiling correctness.
5. Check held-input release too: hold W, open F6, then release W. The player
   should stop while using the menu. After closing it, a fresh W press must work
   normally without a stuck key. Do this facing away from the wall, not at an edge.

Report visible clipping/sticking with a screenshot and which setting/obstacle
caused it. A completely blocked camera may hide the local figure; that alone
is not proof the player has disappeared from the other client's view.

## Boundaries for the next behavior change

The inherited sweep anchor is still `cl.playerEntityOrigin`, not the current
eye. Hit flags survive aggregation, but camera placement currently consumes
only fraction/endpos; no new start-solid recovery policy is implemented here.
A +/-4 hull does not guarantee near-plane clearance at arbitrary FOV/aspect.
Changing the anchor, adding depenetration/fallback, near-plane-aware hulls or
camera smoothing would each need tests plus Windows regression before merging.
Do not silently change validated framing or server aiming as part of test work.

Actual weapon aim convergence, independent body/legs, original animated poses,
RPG persistence and WAN/latency validation remain later milestones. Camera-only
visibility must never be treated as authoritative permission to hit through a wall.
