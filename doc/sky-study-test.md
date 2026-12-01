# Put the Material Maker cloud study into a sealed test map

The user supplied an opaque native 128x128 `sky_cloud_study.png` and the
FBM -> Colorize -> Quantize -> Albedo graph screenshot. The actual PNG has been
accepted by the new study importer locally. This guide tests the engine sky
path using **six identical copies**, not a projection-correct or seamless sky.
There will be repetition and seams. This is not panorama conversion and makes
no claim of a finished artistic result. Source colors are preserved in the TGA.

## 1. Save the original and update/build

Save `sky_cloud_study.png` from Material Maker in:

```text
C:\game projects\heathen\mygame\textures\custom\sky_cloud_study.png
```

Use the actual native opaque 128x128 PNG, not a screenshot of the preview.
Do not overwrite your .ptex source graph. In the Windows build command prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

The engine build is for the new orientation overlay. The sky path itself adds
Python tooling/FGD/marker assets, not renderer code. No Meson reconfiguration.

## 2. Register the study (run once)

```bat
python tools\import_sky_study.py "mygame\textures\custom\sky_cloud_study.png" --source-note "User-created Material Maker cloud study"
python tools\generate_blockout.py
```

Stop on any error. Success messages are output, not commands. The default sky
basename is **`heathen_cloud_study`**. The first command writes:

```text
mygame/env/heathen_cloud_studyrt.tga
mygame/env/heathen_cloud_studylf.tga
mygame/env/heathen_cloud_studybk.tga
mygame/env/heathen_cloud_studyft.tga
mygame/env/heathen_cloud_studyup.tga
mygame/env/heathen_cloud_studydn.tga
mygame/env/heathen_cloud_study.sky-study.json
```

It refuses existing exports. Source/palette/map are never changed. If already
imported, don't run it twice. A different study can use a new `--name`, with the
same name in the map's sky key. Only default-study filenames are currently in
Git's generated-art ignores; don't commit other regenerable env outputs.

## 3. Set worldspawn in TrenchBroom

1. Save the map before changing anything. Keep a backup of your working layout.
2. Reload the updated project `game.fgd` in Entity Inspector settings, or reopen
   the map/editor as needed to refresh definitions. Don't use retail definitions.
3. Select a world brush (e.g. floor) and inspect its **worldspawn** properties.
   Do not create a point entity called worldspawn; there is already one world.
4. Add/set these worldspawn key/value pairs (raw properties can be used if the
   new FGD fields aren't displayed):

   | Key | Value |
   | --- | --- |
   | `sky` | `heathen_cloud_study` |
   | `skyrotate` | `0` |
   | `skyaxis` | `0 0 1` |

Use just the basename, no `env/`, `.tga` or directional suffix.

## 4. Mark only the inward-facing ceiling surface as sky

1. Keep the outer ceiling/wall brushes intact. **Don't delete the roof or open
   a hole to the void.** The world must still be sealed by solid brushes.
2. Reload assets to get the new **`heathen/sky`** WAL material.
3. In face-selection mode, select **only the underside of the ceiling** visible
   from the room. Not the floor, outside/top face, or all six sides of the brush.
   For the first test use a simple flat ceiling area, not an elaborate opening.
4. Apply `heathen/sky` to that face. Its WAL supplies the standard Quake II
   **sky surface flag**. Confirm the Face panel's surface flags include **sky**
   after application. In standard Q2 this is bit value 4; retain **solid contents**,
   not an empty/non-solid brush. If existing flags persist after changing the
   material, explicitly set sky via the Face Surface flags editor and clear
   unintended light/warp/transparency/nodraw flags for this test surface.
5. The editor may still show our grid marker, not the actual environment image.
   The game uses the worldspawn environment; this is expected.
6. **Ctrl+S**. Confirm the map title has no asterisk.

Changing the worldspawn key alone doesn't turn an ordinary ceiling into sky.
Applying the marker alone doesn't select the desired environment. You need both.
Sky art does not automatically create sunlight: retain room lights for this test.
No ericw sunlight parameters or global fullbright hacks are added here.

## 5. Compile, stage and launch

Run the compile and wait for SUCCESS before staging. Don't edit/save between
compiling and staging (the source hash must match its success receipt):

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
```

Only after success:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-orient-sky-host
```

Staging should print `Registered sky studies: 1`. The stager validates all six
face bytes/hashes/dimensions and receipt before publishing a runtime; unrelated
env files aren't copied. It records the study/provenance in the runtime manifest.
Missing/changed registered faces fail rather than silently staging a broken sky.
If the name already exists, use a new name such as suffix -02 in both stage/launch.

Close older games, then:

```bat
start "" "C:\game projects\heathen\build-runtime-orient-sky-host\launch-test.cmd"
```

Look up: expect a cloud environment through the marked ceiling, not a stretched
flat wall material. Moving sideways shouldn't make it scroll like a nearby
ceiling. Repeated faces/seams are accepted limitations of this study, not final
art. If missing/black, send the console log, exact map sky key, face flags and
fresh runtime name. Don't install retail assets to hide missing resources.

In this same game enable the separate read-only orientation diagnostic:

```text
cl_orientdebug 1
```

Close console; stand, turn, strafe and backpedal. See `orientation-debug.md` for
expected values and limits. Disable with `cl_orientdebug 0`.

## Limits and next steps

This does not ship a final sky, projection tool, moving clouds, sun, or a new
lighting model. It doesn't change player/server/entity behavior. FGD changes
only expose the bundled world's existing sky/rotation keys; marker WAL uses
SURF_SKY with solid contents. The user's sandbox source is not edited here.

Automated tests cover marker flags, six identical TGA outputs, source preservation,
no-overwrite/invalid-size/name guards, face corruption/missing rejection and exact
staging/manifest hashes. The real uploaded study was decoded and registered in
an ignored scratch export; no source image or generated sky binaries are committed.
Windows map/editor/compiler/sky rendering acceptance remains pending.

After this works, author a coherent panorama or six matching cube views before
replacing the study. Do not use the wall importer's aspect override to pretend
one square cloud tile is a projection-correct environment.
