# Combat readability and tiny crate inset

## User checkpoint

After PR #30, the user accepts the current player footprint/placeholder-model
contact and explicitly does not want it adjusted again for the slight visual
mesh overlap. Screenshots 187–189 accompany a request for a tiny additional
crate inset, a blade-following swoosh and a brief enemy flash to make hits clear.
This is not a claim that all previous jump/save/remote checks were accepted.

This milestone adds only those requested changes. No damage, reach, attack
sample count, progression, costs, cooldowns, jump/camera/player dimensions,
character art, lighting tuning, ground/sky or other material changes.

## Crate adjustment

The compiled static crate hull has a **0.5-world-unit horizontal inset on each
side**, at every supported scale. Its total width/depth decrease is 1 unit.
The bottom and support-top Z coordinates are unchanged, so crates do not become
shorter or make the player sink into their tops. The visual mesh is unchanged.
This tiny tolerance can reduce corner/edge overhang but cannot eliminate the
appearance of overhang everywhere: the accepted player hull is still a box and
the current visible player remains a placeholder.

The inset applies to **`crate_collision` 1**, the compiled native brush mode.
Mode 0 deliberately retains the old entity-box behavior; its coarse legacy
packing cannot represent this tiny inset accurately. Opt any other crate into
mode 1 if you want the same close contact. Keep source spawnflags 0, yaw-only,
static positions, ordinary point-entity scale and all existing art.

The hull generator version is now **2**. Runtime staging rejects version-1 hull
receipts until recompilation. Updating only the DLL/EXE cannot change a world
hull already in the BSP: **recompile and copy the map**. Never edit the generated
`build-maps` MAP or manually set its reserved spawnflag.

## What the effects mean

- **Pale blue-white blade swoosh:** the held sword/axe is moving during its
  committed visual stroke. It also appears on swings that miss. It is cosmetic,
  **not a hit confirmation or a mesh-driven damage volume**.
- **Short white target pulse:** the server accepted melee damage and the target's
  HP actually decreased. Guarded hits, misses and no-damage contacts do not emit
  this event. A lethal hit already removes the target under the existing rules;
  no lingering ghost model or new death effect is introduced.
- Existing **red sentinel windup** and **blue stagger/parry** cues remain. The
  hit pulse overlays the normal model briefly, then the existing state cue stays.

The server still chooses hits from the accepted allowlisted melee traces. The
client cannot nominate a target, extend reach, deal damage or change HP/XP.
The existing text `HIT`, target HP, block and destruction notices remain too.

### Cosmetic implementation

`g_melee.c` (and the existing unlocked shield-bash path) appends a native
transient event only after `T_Damage` returns with
lower HP on a surviving/in-use target. No saved hit timer, new save field or
persistent shell/render flag is added to the game. `ReadLevel` clears this event
if it was present in a save, so loading does not replay an old flash.

The client records a 150 ms pulse, fades its alpha and overlays a normal native
white shell. It does not force the underlying model fullbright or overwrite
sentinel red/blue state shells. Entity reappearance, model change, teleport and
map clear reset transient client state. The pulse is observed by clients that
receive the target's normal event snapshot; it is not a reliable-event protocol
or packet-loss guarantee.

The swoosh samples the **final hand-attached draw transform**, not independently
interpolated child origins. A read-only renderer query supplies the fixed-slot
alias model's first-frame bounds; the upper +Z blade axis supplies tip/midpoint
samples. This follows the existing resting-axis/grip contract, including the
current imported sword, without opening or modifying its art. It is a short
pair of fading native depth-tested beam arcs, not an imported effect texture,
new model or arbitrary generated asset.

History is limited to six samples, added at most once per 12 ms, with 90 ms
fading, stale/time-reversal/large-jump resets and a per-scene beam budget. Idle,
guard, shield, preview, hidden/first-person owner and rolling/stowed attachment
paths do not generate trails. Missing/invalid bounds skip the cosmetic safely.
Both effects use existing per-player third-person opacity and reserve render
capacity for ordinary models. No new user package or project dependency.

## Complete Windows update

After the PR is merged, save any map edits with **Ctrl+S** and close the game.
Open the usual **x64 Native Tools Command Prompt**. Run each command separately;
stop if any fails.

```bat
cd /d "C:\game projects\heathen"
```

```bat
git pull --ff-only
```

```bat
ninja -C build
```

Keep the current player, camera, crate visuals, textures and runtime configs.
For the tiny inset, keep your existing angled crates at `crate_collision` **1**
and save the source map. Do not straighten them or add manual clip brushes.

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
```

Wait for `Compiled static crate hulls: N (source unchanged)` and **SUCCESS**.
Never copy stale output after a failure.

Copy the rebuilt EXE, DLL and newly compiled BSP with the game closed:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
```

```bat
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
```

```bat
copy /Y "C:\game projects\heathen\build-maps\tpp_sandbox\tpp_sandbox.bsp" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
```

Each copy should report `1 file(s) copied`. These are targeted updates, not a
new snapshot manifest. Keep the accepted ground/client exec, daylight and sky
config. Do not reimport art or replace your whole runtime.

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Use a **fresh map start**, not a save from a previous BSP revision. Both engine
and game DLL are needed for the new cosmetics; host and guest should use matching
builds/BSP whenever co-op is next run. No additional guest launch is needed for
the first local feedback test.

## Local test: crates and combat

1. Approach the same angled crate corners from screenshots 188–189. The extra
   inset is intentionally small. Walk along sides and stand on reachable tops;
   top height should be unchanged. We are not reducing the player box again.
2. In clear floor space, press **LMB** to swing. You should see a short pale
   swoosh follow the moving blade. A swing into empty air must not flash an enemy.
3. For a safe stationary target, open the game console with the key below Escape
   (usually backtick/tilde), enter the following and close it with the same key:

```text
cmd meleetarget
```

Approach the target within the existing melee range, aim at it and press LMB.
A successful damaging hit should briefly flash it white and show the existing
HP notice. A miss should still show only the blade motion. Clean up when done:

```text
cmd meleetarget clear
```

4. For the actual hostile sentinel, use clear floor space and enter:

```text
cmd sentinel start
```

Close the console, approach and use LMB to attack, RMB to guard as before. Red is
its attack warning, not your hit confirmation; a white pulse means your damage
landed. A short flash must not leave it permanently bright or hide its subsequent
state cue. The starter Warrior still has Block; Parry stays skill-locked. Stop
the runtime encounter afterward:

```text
cmd sentinel stop
```

5. Optionally compare the existing axe, then restore the sword. No art reimport:

```text
cmd swordselect axe
```

```text
cmd swordselect sword
```

6. Idle/guard/roll should not leave a floating trail. Make a new save on this BSP
   and load it: old flashes/trails should not replay or persist. Accepted ground,
   sky, character, player contact and camera should remain as before.

The current test host already enables sword equipment, timed melee and sentinels.
If an encounter reports placement blocked, move to clear level floor rather than
changing collision flags or enabling cheats. No new config is needed for effects.

## Verification boundaries

Focused tests execute the production cosmetic helpers with captured native beam/
shell draws, the actual read-only model-bound helper, and production melee plus
actual `T_Damage` integration. They cover transforms, fade, decimation, bounds,
capacity, invalid data, time reset, teleport jumps, guard/idle/shield exclusion,
HP-loss-only event emission, and preservation of AI cues and client-only scope.

Existing native movement/brush traces were updated for the exact 0.5 inset and
continue checking sides/corners, unchanged support height and both player hull
sizes. Receipt tests reject the old generator version. No new real QBSP compile,
Windows visual/feel, FPS or live remote acceptance is claimed by these headless
checks. The optional real-QBSP and Blender tests require their local tools.

Milestone verification: **303 tests run, 301 passed, two optional skips**
(Blender and the real QBSP tool). Sanitizer-enabled harnesses passed. Full Ninja
engine/game builds passed with both original and new game APIs; the local build
was returned to its original API setting. This run did not compile a fresh BSP
with real ericw tools; native generated-plane collision and build/stage receipt
checks passed, with the Windows map compile explicitly required above.

## User acceptance

The user reports the current result is perfect and asks to continue development.
Preserve the .5-unit crate inset, 24x24 extended player footprint, swoosh and hit
pulse tuning. PR #31 was merged following that acceptance. This is acceptance
of the reported local result, not independent confirmation of remote co-op,
performance, packet loss or every save/load case. Return to the exterior-map
priority rather than retuning accepted collision/effects/character/ground/sky.
