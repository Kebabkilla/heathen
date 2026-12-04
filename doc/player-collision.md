# Tighter player collision milestone

## Scope

The user confirms diagonal crate collision is better but requests tighter player
contact (screenshots 183–186). The screenshots do not establish exact remaining
clearance, save/load or remote prediction acceptance. The user explicitly approves
adjusting the player collision box and authorizes merging this next verified
milestone without another approval question, followed by local testing.

The extended Heathen runtime now uses **24 × 24 units** in XY (half-width 12),
instead of 32 × 32 (half-width 16). That brings the collision boundary inward by
four units on each side. The same choice applies to both game APIs, including
the existing original-API game DLL with extended protocol v1. It is not dependent
on extended coordinate precision or a new map property.

Unchanged:

- Standing Z -24..32, viewheight 22; crouching Z -24..4, viewheight -2.
- Gib Z 0..16 and viewheight 8; existing dead-player height rules.
- Step/jump/gravity, camera offsets/range, roll/attack timing, resource costs,
  class progression, visuals, character meshes/poses and lighting behavior.
- Crate dimensions, artwork and compiled hulls; accepted ground .75/.12 and sky.
- Monster and training-dummy bounds; their editor markers stay unchanged.

This is still a **world-aligned square player footprint**, not a capsule or a
rotating mesh collider. It will not eliminate every angle-dependent clearance.
Some visual accessories/arms may extend outside the tighter footprint; assess
contact in motion rather than assuming the whole visible model is a collider.
The player entity's horizontal box also participates in entity contacts and
incoming native collision traces: this is not solely a camera/visual adjustment.

Nonextended sessions retain the original 32 × 32 footprint. There is no new cvar,
userinfo setting, save field, packet field or per-player override. The normal
isolated host already enables `g_protocol_extensions 1` before game startup.

## Implementation

- `PM_PlayerHalfWidth()` in `inc/shared/shared.h` is the shared size policy.
- `pmoveParams_t.extended` tracks protocol extensions independently of coordinate
  precision and game ABI. Server initialization copies the active protocol mode;
  client server-data parsing sets the same mode from the existing extensions
  flag. `PmoveInit` clears it on reset and `PmoveEnableExt` also sets it for v2.
- Both `PmoveOld` and `PmoveNew` use this policy in their common `PM_CheckDuck`.
  All native movement/standing-fit traces therefore use the same XY hull.
- `PutClientInServer` initializes the corresponding bounds before its spawn
  trace, KillBox and link. Subsequent movement retains normal bounds propagation.
- `ReadLevel` normalizes only player-slot solid-box XY bounds **before relinking**
  and network solid packing. Saved vertical bounds, health, equipment and schema
  remain unchanged. World/monster/prop/body-queue entities are not migrated.
- Client-only character-preview placement uses the same active footprint.
- `game.fgd` player-start markers reflect the extended footprint; no new map key.

Both EXE and game DLL must be rebuilt/copied. **Do not mix old and new engines
or DLLs for this milestone**, including between host and guest: the old binaries
predict the previous footprint. There is no new protocol capability handshake
that repairs mixed-version prediction. Existing native solid packing represents
half-width 12 exactly in the extended protocol; nonextended modes remain at 16.

## Full Windows update commands

Use the usual **x64 Native Tools Command Prompt**. Close the game first. Run
commands **one at a time** and stop on any error. No new package installation,
Meson reconfiguration or game-API migration is required.

```bat
cd /d "C:\game projects\heathen"
```

```bat
git pull --ff-only
```

```bat
ninja -C build
```

Keep existing angled crates at their current yaw/scale/origin. They still need
`crate_collision` **1** for the matching compiled static hull; unchanged mode-0
crates retain their legacy entity box. Do not set spawnflags or add manual proxy
brushes. Save any map edits with **Ctrl+S** in TrenchBroom before compiling.

The player footprint itself does not require a map rebuild, but use this full
compile to include any saved crate opt-ins or changes:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
```

For opted-in crates, expect `Compiled static crate hulls: N (source unchanged)`.
Wait for **SUCCESS**. Never copy stale map output after any compiler failure.

Copy the **EXE, DLL and successful BSP**, stopping if any copy fails:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
```

```bat
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
```

```bat
copy /Y "C:\game projects\heathen\build-maps\tpp_sandbox\tpp_sandbox.bsp" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
```

Each should report `1 file(s) copied`. Keep the existing controls, host/client
configuration, ground exec, sky assets and art. The targeted update leaves the
runtime's original snapshot manifest stale; it is not a newly staged snapshot.

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Use a **fresh start of the rebuilt map**, not a save made against a different
BSP revision. No console tuning is needed for the footprint. Existing runtime
configs keep protocol extensions enabled. Changing that cvar mid-game is not an
A/B switch for this milestone.

## Combined local test checklist

This milestone combines the existing compiled crate hull with tighter player
bounds; it does not add unrelated progression, art or gameplay features.

1. **Diagonal crate contact:** approach each side/corner of a mode-1 45-degree
   crate. Compare with screenshots 184–185. Contact should be closer, without
   walking through the visible wood. Strafe both ways along the sides.
2. **Straight crate/wall contact:** approach axis-aligned crates and ordinary
   walls. The smaller footprint applies throughout the world, not just crates.
3. **Top support:** jump from reachable geometry onto the smaller crate, then
   any reachable larger crate. No floating/sinking, fall-through or new jump
   height. A tall crate may still be unreachable from the floor.
4. **Corners and gaps:** walk through a couple of tight routes and around the
   existing platform supports. Watch for snagging or excessive body clipping.
   A gap narrower than the new 24-unit footprint still cannot be traversed.
5. **Crouch/jump:** crouch, walk, stand and jump; use an existing low overhang if
   present. Low ceilings should still block uncrouching. No map construction is
   required just to complete this first test.
6. **Existing combat:** swing and guard near the crates/dummy. Your current
   Warrior still starts with Block; Parry remains skill-locked. No new skill,
   stat, damage, cooldown or resource rule was introduced.
7. **Save/load:** make a new save after starting this BSP, move away, then load
   it. Check the same crate contact and top support. This tests the same map
   revision; it is not permission to reuse an old save after changing world hulls.
8. **Preservation:** accepted exterior dirt/anti-repetition, sky, camera and
   character appearance should be unchanged. Do not retune/reimport them.

Report whether contact now feels right, too loose or too tight, plus any sticking
or visible overlap. No separate guest launch is required at this local checkpoint.
Whenever co-op is next run, update **both EXE and DLL on every installation** and
use the same compiled BSP. Live remote behavior is not inferred from local images.

## Automated verification

`tests/test_player_collision.py` compiles the actual shared movement and native
`CM_BoxTrace` implementations. It checks:

- Legacy and extended v1/v2 paths, original/new game APIs, default/reset policy.
- A 26-unit corridor that passes the new footprint but blocks the old one;
  ordinary wall stops, jumping/landing and authoritative snapshot-command replay.
- Original-API authoritative movement against the new-API client predictor with
  extended v1 parameters, including normal, attack and roll states and replay.
- Real swept hull traces against the generated 45-degree crate planes: closer
  side contact, newly clear corner, unchanged point-shot plane and top support.
- Standing, ducked, attack, roll, dead/gib sizes and blocked uncrouching under a
  native solid ceiling, with unchanged vertical bounds/viewheights.
- Production co-op respawn bounds before link; production save-field roundtrips
  and player XY normalization; exact extended remote-solid pack/unpack.
- Client/server mode wiring and pre-link save migration scope, preview fit policy
  and editor marker consistency. Existing character-preview lifecycle tests also
  assert both legacy and extended footprint selection.

The broader suite also retains the optional real ericw QBSP/native trace test
from the crate milestone. This is headless verification, not Windows visual,
feel, FPS or live remote-session acceptance.

Verification result for this milestone: **297 tests, 296 passed, one optional
Blender skip**, with ASan/UBSan-enabled harnesses and real QBSP enabled. Full
Ninja engine/game builds passed with both original and new game APIs; the local
build configuration was returned to its original API setting afterward.

## Subsequent local feedback

The user accepts the player contact/model at this stage, including tolerable
slight placeholder-mesh overlap (screenshots 187–189). Do not reduce player XY
again. The next requested slice is only a tiny crate-hull inset plus blade swoosh
and server-confirmed enemy flash. See [combat readability update](melee-feedback.md)
for the latest complete commands; the player footprint remains 24x24.
