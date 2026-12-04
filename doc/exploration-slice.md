# Sheltered exploration route and east viewpoint

## Scope

After accepting the authored encounter, the user requested autonomous
continuation and the next verified merge. PR #33 was merged following
acceptance; the receipt-verified map installer was then delivered and merged as
PR #34 under that authorization. This subsequent checkpoint returns to mapping.

**`tpp_exploration.map` is a new independent variant**, not an overwrite of the
accepted `tpp_exterior`, `tpp_encounter` or `tpp_sandbox`. It retains every existing
world brush, spawn, crate and guard property from the encounter map and adds
22 original solid blockout brushes on its far eastern side:

- A third walking approach: four 16-unit steps to a raised trail, then a short
  stone shelter with open ends and four more 16-unit steps to the upper landing.
- A shelter corridor 192 units wide, with 192 units from floor to roof underside;
  no crouch, jump, scripted movement, new collision policy or camera setting.
- A landing connecting the new route to the upper clearing. Only in this new
  variant, the single existing activation volume extends east from X=768 to
  X=992 so **all three approaches activate the same shared guard**. Target,
  retry interval, dormant guard, enemy count and encounter rules are unchanged.
- Eight optional 16-unit steps from that landing to an eastern viewpoint at
  floor Z=256. Return by those stairs; the continuous lower floor remains under
  the whole map, but this is not a tutorial promising every ledge drop is safe.

Only existing `imported/dirt_2` and `heathen/rock` are used for new geometry.
The five existing crates, .5-unit compiled XY inset, 24x24 extended player box,
blade feedback, host gates, progression, rewards, resources, camera, character,
ground/sky presets and original two stair routes are unchanged. No item, secret
reward, new enemy, quest objective, transition, final village layout or new art
is introduced. The sentinel still uses bounded open-floor chase, not general
navigation around piers or up stairs. This is editable spatial blockout work,
not a final environment-art pass.

Source: `C:\game projects\heathen\mygame\maps\tpp_exploration.map`.

## Complete Windows build, compile, verified install and launch

Quit the game. Open the usual **x64 Native Tools Command Prompt**. Run each line
separately and stop on any failure. Keep the same existing runtime and local art;
no new tool installation, art export, configuration reset or runtime regeneration
is required.

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C "C:\game projects\heathen\build"
python "C:\game projects\heathen\tools\check_exterior_assets.py" --runtime build-runtime-sky-fix-v2
python "C:\game projects\heathen\tools\build_test_map.py" --tools "C:\game projects\ericw-tools" --map tpp_exploration --daylight
```

Expect `READY: 15 existing loose assets checked; no files changed.`, then five
compiled static crate hulls and **SUCCESS** after QBSP/VIS/LIGHT. Source geometry
and TrenchBroom settings are never baked over; the work map is disposable.
The compiler flag is `-q2bsp`, not `-q2`. Do not continue after a compiler failure.

Check and install the **new map only**, using the merged receipt validator:

```bat
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_exploration --daylight --check
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_exploration --daylight
```

Expect `READY (check only; no files changed)`, then `INSTALLED (verified map only)`
or `UNCHANGED`. A stale source/BSP/receipt/hull/lighting mismatch is an error,
not permission to copy an old BSP manually. Close the game before retrying a
Windows sharing-lock error. Existing other maps, art, configs, binaries,
launchers and the old snapshot manifest are untouched by the installer.

Copy the current matched engine/game build explicitly, then launch:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Each copy should report `1 file(s) copied`. The launcher still starts its usual
map. Open the console with the key below Escape (usually backtick/tilde):

```text
map tpp_exploration
```

Close the console with the same key. This starts a fresh map session; do not
switch away from unsaved party progress. Use fresh saves for this BSP revision,
not existing encounter/exterior saves. No camera tweak or video restart needed.

## Focused local route

1. From arrival, take the lower ground to the **right/east of the central ridge**.
   Pass to the left of the isolated eastern rock, then turn right around its
   north end. The new far-right stairs lead into the stone shelter.
2. Walk through it normally. Check camera clearance and baked shadow/readability
   under the roof without changing the accepted sky/lighting/character settings
   to disguise a geometry problem. The open ends should remain readable exits.
3. Climb its short exit stairs. The upper landing activates the same single
   guard. Turn left into the clearing to approach it; the existing AI does not
   acquire players at unlimited range or gain new pathfinding for this route.
   Do not run `cmd sentinel start` during this check.
4. From the landing, the longer far-right stairs continue north to the optional
   raised viewpoint. Walk up, look across the clearing, and return by the stairs.
   There is no secret pickup, extra XP or encounter reward at the top.
5. Return down the ordinary eastern stairs, or retrace the sheltered route.
   The old western approach and overlook also remain intact. No repeated
   combat/save/guest checklist is required; this checkpoint is the new route's
   spatial readability, camera clearance and local stepping feel.

For a fresh run of this map:

```text
map tpp_exploration
```

Return to the accepted encounter:

```text
map tpp_encounter
```

Or the quiet exterior:

```text
map tpp_exterior
```

Or the normal sandbox:

```text
map tpp_sandbox
```

No art/ground/sky rollback or launcher edit is required.

## Verification and next boundary

`tests/test_exploration_map.py` checks the exact original world-brush prefix,
unchanged entity properties/five baked crates, paired convex axial planes for
all 22 new brushes, existing material slots, unchanged startup config and one
activation volume covering all three approaches. It executes production shared
`PmoveNew`/`CM_BoxTrace` to walk the original loop, then the new sheltered route,
upper landing, viewpoint stairs and return without jump/crouch/noclip input.
It checks elevations, standing-hull clearance and an upward roof collision ray.
A separate real QBSP/VIS test checks sealing, IBSP 38, one trigger submodel and
one authored sentinel.

Native/compiler tests do not establish Windows camera/visual/play-feel, live
save/load, co-op networking or FPS acceptance. A real LIGHT pass is not claimed
inside this sandbox; the complete Windows build command performs it before
publishing SUCCESS. The new sheltered geometry needs a local visual/camera
checkpoint before it can become an accepted map baseline. Future class trees,
passive bonus values, resource tuning and final art remain user-authored choices,
not missing specifications to silently invent while continuing development.

Milestone verification: **324 tests run, 323 passed, one optional Blender skip**,
with sanitizer-enabled native harnesses and real ericw 2.0.0-alpha11 QBSP/VIS
checks enabled. The accepted exterior/encounter and new exploration variant
compiled sealed. Original/new-route movement, roof collision, single-trigger/
single-guard assertions, map installer and all existing regressions passed.
Full Ninja engine/game build and final `ninja -C build` passed, as did
`git diff --check`. No generated BSP, art, toolchain or build directory is
committed. This result is not a Windows visual/camera acceptance claim.

## User acceptance and next playable-loop step

The user reports “it's all fine” with screenshot 190 and requests an explanation
of the plan and continued implementation. PR #35 is merged following acceptance.
Preserve this map's local route/camera presentation. The next
[camp storage foundation](camp-storage.md) adds one empty shared chest on a
separate integration-map name, using unchanged existing art; it does not add
another route or replace this accepted source map. The larger sequence moves
toward world interactions/shared quest state and the home/farm/return opening,
not endless traversal variants or invented skill/crafting rules.
