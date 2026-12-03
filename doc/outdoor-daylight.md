# Outdoor daylight from sky surfaces

The sky shader is visually unlit, but does not itself illuminate BSP surfaces.
For Q2PRO's existing lightmapped renderer, use ericw **baked directional sunlight
plus an upper-hemisphere skylight dome**. This lights exposed outdoor areas
without placing a grid of point-light entities. Shadows and indoor occlusion are
computed during map compilation. Interior lamps can still be needed.

This is not real-time emissive/global illumination, not sampled sky-image color,
and not animated cloud shadows. Changing the renderer's sky or storm variant
will not change baked lighting without a map recompile. No renderer/model
fullbright, global ambient floor, or player-light changes are part of this work.

## Preset and editor keys

Verified against ericw-tools **2.0.0-alpha11** documentation and settings/parser
source:

- https://github.com/ericwa/ericw-tools/blob/2.0.0-alpha11/docs/light.rst
- https://github.com/ericwa/ericw-tools/blob/2.0.0-alpha11/light/light.cc
- https://github.com/ericwa/ericw-tools/blob/2.0.0-alpha11/common/settings.cc

Starting values, not a final lighting balance:

| Worldspawn key | Value | Purpose |
| --- | --- | --- |
| `_sunlight` | `160` | Directional sun brightness |
| `_sunlight_color` | `1 0.95 0.85` | Mildly warm sun |
| `_sun_mangle` | `135 -50 0` | Angled sun; negative pitch shines downward |
| `_sunlight_penumbra` | `4` | Softened sun-shadow edge in degrees |
| `_sunlight2` | `45` | Upper-hemisphere skylight fill |
| `_sunlight2_color` | `0.8 0.9 1` | Cooler sky fill |

`game.fgd` now exposes these worldspawn keys, with light intensities defaulting
to zero so existing maps do not silently gain daylight. Other field defaults
are suggested colors/angles, not activated lights. These are compiler keys, not
new gameplay entities. No `_minlight` is used by the preset: that would brighten
enclosed rooms too and flatten contrast. Existing authored lights still add to
the new sun/sky; do not delete them en masse before inspecting the result.

## Fast trial without editing your map

`tools/build_test_map.py --daylight` supplies the table's values as light-compiler
CLI options, plus `-extra` for smoother shadow sampling. It overrides those sun
keys for this compile only. Source geometry, keys, editor settings and original
map bytes remain unchanged. The successful build receipt records the preset
and exact added arguments. Without `--daylight`, compiler commands are unchanged
and use the map's settings as before.

Close the game and save the updated map in TrenchBroom at:

```text
C:\game projects\heathen\mygame\maps\tpp_sandbox.map
```

After this change is approved/merged, run in the normal Windows build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop if pull/build fails. Then compile the saved map (one line):

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
```

Wait for **SUCCESS**; do not copy an old BSP after a failed build. If it fails,
read the named log, particularly:

```text
C:\game projects\heathen\build-maps\tpp_sandbox\light.log
```

On success, update the existing runtime. The first two copies also install the
approved smaller-cloud shader/config from PR #21:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "mygame\heathen-sky-animated.cfg" "build-runtime-sky-fix-v2\mygame\heathen-sky-animated.cfg"
copy /Y "build-maps\tpp_sandbox\tpp_sandbox.bsp" "build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Keep the local day config at only `sky heathen_sunny_hd_v1 0` followed by
`exec heathen-sky-animated.cfg`. No sky image reimport, restaging, new runtime
folder or extra game entity is needed. Manual runtime updates mean the old
manifest is not a fresh hash receipt for replaced files.

Compare exposed ground, an outside wall facing the sun, a shaded exterior
corner, and a roofed interior. Daylight should be directional, with cooler fill
in sky-visible shadows, not a uniform brightness increase. The user's edited
Windows map is unavailable in the agent workspace; no claim of an actual
successful compile or visual/gameplay acceptance is made here.

## Persist/tune in TrenchBroom, without the preset override

After testing, the same table can be saved on **worldspawn**:

1. Open your map. Press **Escape** to clear any brush selection.
2. In the right-hand **Entity** inspector, select/show worldspawn properties.
   If needed, select a world brush (not a light or other entity) to inspect its
   owning worldspawn. Confirm `classname` reads `worldspawn` before editing.
3. Add the six exact keys/values from the table using the property list's **+**
   button, or edit the exposed fields after reloading the updated `game.fgd`.
   Values are plain numbers/triples, without literal quote characters.
4. Save with **Ctrl+S**. Undo accidental changes with **Ctrl+Z** before saving.
5. Compile using the same command **without `--daylight`**. Otherwise the preset
   would override your tuned values. Copy the successful BSP and relaunch.

For less brightness, lower `_sunlight` first; for less filled-in shadow, lower
`_sunlight2`. Keep their colors/direction fixed while comparing. The sun position
is not visible in the painted art, so choose direction to suit level readability.
To revert the trial preset, recompile without `--daylight`; if keys were added
to worldspawn, set the two intensities to zero first. This does not remove any
existing point lights or change them. Keep lights in rooms/caves as appropriate.

## Sky shell and the reported black strip

Image 150 shows a black band above the far wall. It cannot be conclusively
identified from a screenshot. The animated dome shader returns the sky's base
color for low/downward rays, not a designed black horizon band. If the band
persists, inspect that corresponding face in TrenchBroom: is it an unlit wall,
a non-sky face of the shell, or a sky surface? Keep the enclosure **solid and
sealed**. Only faces intended as sky should have `SURF_SKY` (flag value 4).
Do not delete the roof/shell or turn it nonsolid to let sunlight in. Sun/sky
lighting needs the compiler to identify actual sky surfaces. Baked sunlight
will not repair missing sky flags, cover unintended geometry, or guarantee
that the band disappears. An exact diagnosis needs the face/map information.

## Verification scope

Tests cover opt-in flags on the light command only, separate vector arguments,
unchanged source bytes/default commands, receipt provenance, existing failure
cleanup, and editor definitions with zero-intensity defaults. Full engine build
is also required. The real compiler release download was blocked by sandbox
network access, so no local ericw lighting execution or live GPU lighting test
was possible. This limitation is separate from successful command-wiring tests.
