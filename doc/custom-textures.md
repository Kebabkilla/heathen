# Import a PNG texture without losing color

The user's first material is `test-brick.png`, 1024x1024, reported as 32-bit PNG,
at `C:\game projects\heathen\mygame\textures\custom\test-brick.png`. Screenshots
show its file properties and image, **not the original PNG bytes**. The agent
has not converted or inspected the actual source file. The script below runs
locally on that original, preserving it and the project's shared palette.

## Why two exports?

The verified Quake II editor/compiler workflow needs a WAL material name,
dimensions and mip levels. WAL pixels use our existing grayscale palette.
Q2PRO also supports a true-color TGA replacement for the same material. This
workflow writes **same-resolution** WAL and color TGA, so pixel size/world scale
is not accidentally changed by a high-resolution replacement. The current
engine default enables TGA and texture overrides; no renderer code changes.

- TrenchBroom may preview the grayscale WAL; that is expected with its Quake II
  WAL collection. Do not change the shared palette to fix the editor preview.
- The game should display the TGA's color using normal lighting, nearest filtering
  and mipmaps. Actual Windows editor/compiler/game acceptance remains pending.
- The tool does not brighten dark art, retile seams, correct perspective, apply
  ICC/gamma color management or turn a source photograph into finished pixel art.
  It averages source byte values down to the chosen size. This is a deliberately
  narrow import path, not a general image editor.

## 1. Update and import

Save any map work, then in a command prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
python tools\import_texture.py "mygame\textures\custom\test-brick.png" --name test_brick --size 64 --source-note "User-generated brick texture"
```

This is a Python-only milestone: **no engine rebuild, Meson reconfiguration,
package installation or new third-party dependency**. It assumes the engine
already built for the preceding server-aim milestone (TGA default enabled).

The command leaves `test-brick.png` untouched and creates:

```text
mygame\textures\imported\test_brick.wal
mygame\textures\imported\test_brick.tga
mygame\textures\imported\test_brick.texture.json
```

The editor material name is **`imported/test_brick`**, not `custom/test-brick`.
Exported names use lowercase letters/digits/underscores, a leading letter,
maximum 22 characters, no directories/extensions/device names. Source filenames
may contain spaces/dashes; quote source paths. Names are limited to keep the
complete internal WAL name within 31 bytes plus its NUL terminator.

The receipt records source filename/dimensions/SHA-256, export size, output
hashes and your source note. That note is **provenance, not a license grant**;
keep real generation/source/license records with your original art. The script
can't verify the right to distribute an image. Nothing from a retail game is
imported implicitly. Generated pairs/receipts are ignored by Git; keep originals
and the import command/note backed up separately. The source PNG is not copied
into runtime snapshots or automatically committed.

Supported input: still, non-interlaced **8-bit-per-channel RGB or opaque RGBA
PNG**, square, at most 2048x2048 and 32 MiB. Windows “32-bit PNG” commonly means
8-bit RGBA; the script checks the actual file. It accepts source widths that are
integer multiples of target **64 or 128**. It refuses palette-indexed/16-bit,
transparent, animated, corrupt, unsupported or incompatible-size input with a
message. If needed, re-export from your image editor as RGB/opaque RGBA with
interlace disabled; do not just rename the extension. Do not flatten over your
only original. No automatic cropping, stretching, upscaling or dithering.

## 2. Apply in TrenchBroom

Keep the project game path and `mygame` mod enabled. Use **File > Reload Assets**
or reopen the saved map. Find the `imported` collection and apply
`imported/test_brick` to selected wall faces. Check texture alignment/scale.
Keep ordinary opaque surface flags, then **save the map**.

If you don't see it, check the three export files exist and import printed
`IMPORTED: imported/test_brick 64x64`. A source PNG placed in `custom` alone is
not a registered WAL export. If import failed, stop and send the full error.

## 3. Compile and stage fresh snapshots

A newly applied material changes map/BSP texture references, so compile after
saving. Use your actual sandbox basename if different from this example:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
```

Only after SUCCESS:

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-brick-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-brick-guest
```

Staging should report `Registered imported textures: 1` for just this one import.
It validates registered flat `textures/imported/*.texture.json` receipts and
copies only their exact WAL/TGA/receipt triples, not arbitrary directories,
source PNGs, PAKs or unrelated files. It checks output sizes/hashes, material
names, WAL/palette/TGA consistency and rejects symlinked directories/files.
Broken or incomplete registered imports fail staging rather than quietly
shipping a missing/grayscale replacement. The runtime manifest lists import
notes separately from the built-in placeholders' license and hashes all files.

Close older game instances. Launch **these exact new snapshots**:

```bat
start "" "C:\game projects\heathen\build-runtime-brick-host\launch-test.cmd"
```

Wait for the room, then optionally:

```bat
start "" "C:\game projects\heathen\build-runtime-brick-guest\launch-join.cmd"
```

Use `-02`, etc. for new names in both staging and launch commands when needed.
Old runtime folders don't update. Check the wall at several distances, in light
and shadow, and on both clients. Send editor and in-game screenshots. A black
player is a separate open lighting/rendering issue, not fixed by this importer.

If the game shows grayscale, first check you're using the newly staged folder
and that `mygame\textures\imported\test_brick.tga` exists there. Normal builds
have TGA enabled and `r_override_textures 1` with wall overrides enabled. If those
preferences were changed, inspect them before changing anything; texture reload
or restart is needed after override changes. Do not enable global fullbright as
a texture fix. Missing textures still require the exact saved face name and
compiler/runtime error, not installing retail assets.

## Editing / 128x128 alternative

For more detail, import under a **new name** with `--size 128`, e.g.
`--name test_brick128`. Compare at the same intended world scale: a 128x128 WAL at
scale 1 spans twice as many map units as 64x64. Adjust face scale deliberately
(e.g. 0.5 for the same repeat size), save, recompile and stage new snapshots.
64x64 remains the recommended starting point for this art direction.

Default imports refuse to overwrite existing outputs. To update an already
verified import after editing its original, rerun its command with `--replace`.
Only a complete, unmodified, registered prior export may be replaced. Unmanaged
or manually edited outputs are never overwritten; use a new name instead.
Publication writes the receipt last, so interrupted exports aren't accepted by
staging. Don't run simultaneous imports of the same name. Original image edits
do not update exports automatically: the receipt describes the last imported
source bytes, not a live link to the PNG. Reimport before rebuilding/staging.
If dimensions/material assignment change, recompile the map as well.

## Validation / boundaries

Tests cover PNG RGB/RGBA and all five scanline filters, split IDATs, CRC/truncation,
unsupported/transparency/animation rejection, bounded decompression, known area
averages, 1024-to-128 orientation, WAL mip offsets/opacity, color TGA bytes,
source/palette preservation, receipt/hash/content checks, safe names, explicit
replacement, symlink rejection and exact staged files/provenance/manifest hashes.
Renderer source/default checks confirm existing TGA override support, not live
rendering. Test images are procedural fixtures, not the user's copyrighted or
actual image. No C, FGD, map source, prediction, protocol, damage or Meson changes.
This update does not alter the existing lighting issue or other texture files.
