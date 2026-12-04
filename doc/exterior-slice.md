# Exterior traversal and combat slice

## Purpose and scope

After the user reports that the current crate/player contact and melee feedback
are perfect, preserve their settings and return to the standing exterior-map
priority. PR #31 is merged following that acceptance. This next milestone is an
**independent, original playable blockout**, not final environment art or a
campaign/quest implementation.

Source map:

```text
C:\game projects\heathen\mygame\maps\tpp_exterior.map
```

It does not overwrite, regenerate or change `tpp_sandbox.map`, `tpp_test.map`,
your normal launcher, art exports, sky/ground presets or gameplay code. No new
entity class, FGD key, stat, skill, resource, damage or enemy behavior is added.

## Layout

The enclosed outdoor test area is approximately 2048 by 3072 units, with a
visible low rock perimeter, sky above it and a continuous safe landing floor.
Cloud heights stay at the existing accepted settings; all playable elevations
remain well below the 2048 lower cloud plane.

```text
                         NORTH
             rock backdrop / safe perimeter
          +--------------------------------+
          | optional overlook, top Z 192   |
          |                                |
          |  crates    COMBAT     crates   |
          |          CLEARING              |
          |          top Z 128             |
          +---stairs-------------stairs----+
              |                      |
          west trail             east return
           top Z 64              to lower floor
              |    central rock     |
              |       ridge         |
           stairs                   |
              +----- arrival -------+
                     4 spawns
                         SOUTH
```

- Arrival has one standalone/host start plus three separated cooperative starts.
- The western route climbs four 16-unit risers to a broad trail at Z 64, then
  another four to the upper clearing at Z 128.
- The eastern route provides eight 16-unit risers between the lower floor and
  upper clearing, creating a walkable loop. No mandatory jump or narrow co-op
  squeeze is needed to finish it.
- An optional four-step overlook reaches Z 192; landing below remains safe.
- Five static crate fixtures, including a small stack and angled crates, use
  compiled mode-1 hulls with the accepted 0.5-unit horizontal inset.
- The broad central clearing is left free for the existing manual sentinel or
  dummy encounter. No hostile starts attacking automatically on map load.
- The rock masses and flat terraces are intentionally simple blockout geometry,
  not final sculpted cliffs, foliage, trees, narrative landmarks or new art.

The source remains directly editable in TrenchBroom. There is no generator that
runs during build and replaces your edits. Keep any custom revision under a
separate map name if you want future source updates without conflicts.

## Existing art only

Ground tops use **`imported/dirt_2`**, native 64x64, with face scale 1.5 for the
ordinary-texturing fallback. The accepted automatic ground preset stays at .75
scale/.12 macro. Other surfaces use the existing original `heathen/rock`,
`heathen/stone` and `heathen/wood` blockout materials, not new final textures.

Worldspawn references the existing **`heathen_sunny_v2`** environment slot. The
six faces must already exist in the runtime. This does not rename/reimport/recolor
sky sources, alter cloud heights/speed/shape settings or copy a guessed sky over
your accepted one. The usual `--daylight` builder preset is unchanged.

`tools/check_exterior_assets.py` is a **read-only** local preflight. It checks
loose-file presence and basic headers for the required ground, sky, crate and
original runtime materials, native dirt_2 dimensions and equality of current
source/runtime dirt TGA bytes. It does not validate full models/receipts, identify
sky source art from appearance, upload anything or prove live rendering.

If it reports missing or different art, **stop and paste that diagnostic**. Do
not reimport, upscale, regenerate, replace your runtime, download third-party
assets or guess which sky to rename. The agent sandbox does not contain your
ignored local art, and this PR does not bundle it.

## Complete Windows update and map build

After this exterior-slice PR is approved/merged, save editor work and close the
game. Open the usual **x64 Native Tools Command Prompt**. Run each command
separately and stop on any failure.

```bat
cd /d "C:\game projects\heathen"
```

```bat
git pull --ff-only
```

```bat
ninja -C build
```

Check the existing source/runtime art before compiling:

```bat
python tools\check_exterior_assets.py --runtime build-runtime-sky-fix-v2
```

Expected: `READY: 15 existing loose assets checked; no files changed.` A failure
is a diagnostic, not permission to overwrite your accepted assets.

Compile the **new map name**, not the sandbox:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_exterior --daylight
```

Expect `Compiled static crate hulls: 5 (source unchanged)`, then **SUCCESS**.
Never copy a stale BSP after a compiler failure.

The map itself needs no new engine/game logic, but copy the current matched
build so the accepted PR #31 contact/feedback code is definitely present:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
```

```bat
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
```

Copy the new BSP alongside the sandbox. **This does not replace its BSP.**

```bat
copy /Y "C:\game projects\heathen\build-maps\tpp_exterior\tpp_exterior.bsp" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\maps\tpp_exterior.bsp"
```

Each copy should report `1 file(s) copied`. Keep the existing art, client ground
exec and launch scripts. As with previous targeted updates, the old runtime
snapshot manifest is not rewritten.

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

The launcher still starts its normal map. Open the game console using the key
below Escape (usually backtick/tilde) and enter:

```text
map tpp_exterior
```

Close the console with the same key. This starts a fresh test-map session; do not
use it in a live party session with unsaved progress. Do not load a sandbox save
into this different map or reuse a save from a different compiled BSP revision.
No `vid_restart`, camera change or art reimport is needed for this map switch.

## Local test route and combat

1. From arrival, take the broad western/left stair route past the central rock
   ridge. Check normal stepping and side contact; no jumping should be required.
2. Reach the upper clearing, walk around its crates and try the optional overlook.
   Return by the eastern stairs to complete the loop. Check side sliding, top
   support, camera clearance and that there are no unwanted holes/snags.
3. Check the accepted dirt/sky appearance at several heights. Do not tune their
   settings to disguise an unrelated geometry issue.
4. In the open central clearing, open the console and spawn the existing enemy:

```text
cmd sentinel start
```

Close the console. LMB attacks and RMB guards as before. The pale blade swoosh
shows the swing; a white target pulse confirms HP loss; red remains the enemy's
windup warning. The Warrior still starts with Block; Parry is not granted by
this map. Stop the runtime encounter afterward:

```text
cmd sentinel stop
```

For a stationary dummy instead, use these existing commands separately:

```text
cmd meleetarget
```

```text
cmd meleetarget clear
```

5. Optionally make a new save on this map revision, move, then load it and check
   position/contact again. No separate guest launch is required for the first
   local map-feel checkpoint; remote acceptance is not inferred here.

Return to your existing sandbox without editing the launcher:

```text
map tpp_sandbox
```

The next normal launch also remains unchanged. To stop using this slice, simply
return to the sandbox; no ground/sky/character rollback or source deletion needed.

## Verification and boundaries

`tests/test_exterior_map.py` checks the source's allowlisted materials/entities,
all four separated spawn points, five static compiled hulls, finite convex face
planes, unchanged startup config and the read-only asset preflight's failure
cases. It executes the real shared `PmoveNew`/`CM_BoxTrace` implementation against
all authored solid brush planes, including axial hull bevels, to walk both stair
routes and return to arrival without jump/noclip, and checks route elevations and
spawn/clearing space with normal collision tolerances.

With `HEATHEN_QBSP` and `HEATHEN_VIS` set, it runs real ericw 2.0.0-alpha11 QBSP
and VIS: IBSP 38, successful leak test/portal generation, nonempty visibility and
five compiler-stamped crate entities. The pinned verification tools were built
outside the project; no project/user dependency was added. Unit/native and real
compiler checks are not Windows visual/gameplay/camera/save/co-op acceptance.
A fresh real LIGHT pass is not claimed in this sandbox; the full Windows script
above still performs QBSP, VIS and LIGHT before publishing a success receipt.

Verification result: **307 tests run, 306 passed, one optional Blender skip**
with sanitizer-enabled harnesses and real QBSP/VIS enabled. The focused exterior
checks were repeated after the final read-only hash-comparison adjustment and
passed. `ninja -C build` and `git diff --check` passed before committing. No
Windows rendering or play-feel result is claimed from these checks.

## User acceptance and follow-up

The user reports “everything is fine” and then asks to continue. PR #32 is
merged following that acceptance. This quiet map is retained unchanged. The
next independent [authored encounter variant](authored-encounter.md) adds a
single upper-clearing guard on a **different map name**, without replacing this
slice or changing its accepted appearance/contact. The reported local result
does not establish comprehensive save/load, performance or remote acceptance.
