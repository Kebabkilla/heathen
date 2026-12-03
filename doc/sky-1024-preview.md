# Native 1024 sky-detail preview

The user reports the evolving shapes and softer overlay work in-game. Preserve
that accepted behavior and the 2048/4096 heights. The next isolated step is
higher-detail native art, not another animation redesign or character change.

The cloud-dome importer now accepts square 128/256/512/**1024** sources and
faces. Existing projection modes and smaller exports use unchanged arithmetic;
no old assets, originals or receipts are overwritten. This is additional size
support, not a new projection version. Faces use the existing smooth v2 mode.

## Authoring/export

Export from the original procedural graph at 1024 x 1024, not by resizing the
old 256 PNG. Keep colors/composition the same for a useful resolution comparison.
Save new files, preserving all originals:

```text
C:\game projects\heathen-art\skies\sky_sunny_clouds_1024.png
C:\game projects\heathen-art\skies\sky_stormy_clouds_1024.png
```

Open the new sunny file in the image viewer: confirm it is the blue sky before
import. The prior local source filenames were reversed, so do not identify the
new source solely by copying an old filename. Keep both variants; audition the
sunny one first. RGB or fully opaque RGBA PNG, non-interlaced, no color-profile
conversion or global palette changes required by this importer.

Native export can refine generated edges and graph details but cannot create
features absent from the graph. Mirrored repetition, central-patch sampling and
large cloud scale remain separate limitations. A 1024 source/face still does not
provide 1024 texels across the sampled patch. Do not claim low-res solved before
the user's GPU comparison.

## Exact Windows steps, after approval and merge

Close the game and use the usual Windows build Command Prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop if either command fails. With the native sunny PNG exported and visually
identified, paste the following import command as **one line**:

```bat
python tools\import_sky_dome.py "C:\game projects\heathen-art\skies\sky_sunny_clouds_1024.png" --name heathen_sunny_hd_v1 --source-note "Original user-authored sunny cloud graph, native 1024 export" --smooth --size 1024
```

Wait for `CLOUD DOME REGISTERED: heathen_sunny_hd_v1`. Pure-Python projection
can take tens of seconds or longer depending on the PC. It generates six faces,
a retained source and a receipt in the checkout, without editing the input PNG.
If the name exists, it refuses to overwrite it; do not delete files to bypass
this. Choose a new version name if another import is actually wanted.

Only after successful import, copy the **six matching TGA files** and receipt
to the existing runtime (no new runtime snapshot needed):

```bat
copy /Y "mygame\env\heathen_sunny_hd_v1*.tga" "build-runtime-sky-fix-v2\mygame\env\"
copy /Y "mygame\env\heathen_sunny_hd_v1.sky-dome.json" "build-runtime-sky-fix-v2\mygame\env\"
notepad "build-runtime-sky-fix-v2\mygame\heathen-sky-local-day.cfg"
```

The first copy should report six copied files. Replace the local day config with:

```text
sky heathen_sunny_hd_v1 0
exec heathen-sky-animated.cfg
```

Save, close Notepad and launch:

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

This assumes the already working PR #19 executable/config are installed; no
new renderer changes are needed for larger dome TGAs. Keep that executable,
config and launcher. If PR #19 has not been installed, follow its update first.
The runtime manifest is not a fresh receipt for manually added files. Future
normal staging verifies the import against its retained source and receipt.

For an immediate comparison in the running game:

```text
sky heathen_stormy_v2 0
```

This is the user's audited older blue source, despite its local name. Restore:

```text
sky heathen_sunny_hd_v1 0
```

These console sky selections leave animation/overlay controls unchanged. The
local day config determines the next launch's selection. Do not run old
comparison configs here; they deliberately disable the moving mode.

## Cost and limits

One 1024 RGB TGA is approximately 3 MiB; six are approximately 18 MiB on disk,
four times the 512-face output. GPU usage can be higher due to RGBA storage and
mipmaps. Only selected skies need rendering, but local imports and runtime copies
both occupy disk. Source files remain local/ignored, not committed. No dependency
or new image format was introduced. Current audit_sky_variants.py identifies the
two original v2 registrations only; it is not a general HD sky identification
tool and unknown hashes must not be labeled by guesswork.
