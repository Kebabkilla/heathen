# Import a PNG texture without losing color

The user's first material is `test-brick.png`, 1024x1024, reported as 32-bit PNG,
at `C:\game projects\heathen\mygame\textures\custom\test-brick.png`. Screenshots
show its file properties and image, **not the original PNG bytes**. The agent
has not converted or inspected the actual source file. The script below runs
locally on that original, preserving it and the project's shared palette.
The user subsequently confirmed that the imported brick appears in-game with
correct color, while TrenchBroom previews grayscale. This accepts the initial
square import's visible result, not rectangular imports or the black-player issue.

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
  and mipmaps. The user confirmed this on Windows for the initial square brick;
  new rectangular imports still need the same editor/compiler/game check.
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
PNG**, at most 4096 on either axis, **4194304 total pixels** and 32 MiB. This
keeps the prior 2048x2048 decoded-pixel budget while admitting tall 1024x4096 art.
Windows “32-bit PNG” commonly means 8-bit RGBA; the script checks the actual file.
Square, 1:2 and 1:4 aspect ratios (tall or wide) are supported. `--size 64` or
`--size 128` now selects the **short edge**, preserving aspect ratio with the same
integer reduction on both axes. The source short edge must be an integer multiple
of that target; unsupported ratios/sizes are rejected rather than stretched. It refuses palette-indexed/16-bit,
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

## Tall cliffs / rectangular imports

The importer now preserves tall **width:height = 1:4** images instead of requiring
a square. Examples of output dimensions (not commands):

| Source dimensions | `--size 64` output | `--size 128` output |
| --- | --- | --- |
| 1024x1024 | 64x64 | 128x128 |
| 512x2048 | 64x256 | 128x512 |
| 1024x4096 | 64x256 | 128x512 |
| 2048x512 | 256x64 | 512x128 |

Both WAL and TGA use those dimensions and every WAL mip level preserves the
rectangle. There is no automatic rotation, crop or squeeze into a square. The
existing `--size 64` command form works for either the square or cliff source;
choose a **different `--name` for each material**. Do not reuse `test_brick` for
new art unless intentionally replacing that verified import.

The user has now attached `mossy_stone_square.png` and `mossy_stone_tall.png`.
Both files actually decode as 1024x1024 opaque RGBA, despite the latter's name.
They requested higher detail and identified the tall file as the stretched cliff
artwork. The agent exported the square at 128x128 and, with an explicit 1:4 aspect
override, the cliff at 128x512. No crop, source edit or extra pixel invention is
performed: the tool area-averages 8x8 source pixels for the square, 8x2 for the
cliff. The cliff's displayed proportions intentionally change from the packed
square file. Local Windows material/scale acceptance is still pending.

Existing v1 square receipts/exports remain valid with byte-identical WAL/TGA
output and need no reimport. New rectangular imports use v2 receipts with
`dimensions: [width, height]`. Current staging accepts and validates both schemas,
including mixed square/cliff snapshots; use the updated stager for v2 receipts.
The snapshot manifest contains the actual receipt for each material. Older
runtime snapshots still don't update automatically.

In TrenchBroom, `64x256` at face scale 1 repeats over 64 map units across and 256
along its vertical texture axis; orient it to suit the cliff face. Match **X and
Y scale factors** to preserve its proportions. Inspect multiple faces/seams at
corners; this tool doesn't infer cliff direction or create seamless art. A source
at a different ratio will fail with a useful error, not be force-fit.

After import: reload assets, apply the exact `imported/<name>` material, **Ctrl+S
and confirm the map-title asterisk disappears**, compile, then stage and launch
new runtime names. Wait for each command to succeed before the next. Terminal
lines beginning `IMPORTED:`, `SUCCESS:` or `STAGED:` are output messages, **not
commands to type**. Repeated staging of an existing name intentionally fails
without changing it. You don't need another compile/stage merely because the
same staging command was accidentally repeated; launch the successful snapshot.

## Explicit aspect override for the supplied mossy textures

Only use `--aspect` when intentionally changing packed/stretched artwork's
proportions. Default `--aspect source` still preserves the source's actual aspect.
Supported explicit width:height overrides are 1:1, 1:2, 2:1, 1:4 and 4:1. Both
axes must still have integer reductions; upscaling, cropping and rotation remain
unsupported. The override is recorded as `aspect_override` in the receipt and
validated against source/export dimensions during staging. It is not inferred
from a filename containing “tall”.

For the user's actual files, after pulling this tool update, run these commands
from `C:\game projects\heathen` (no engine build/reconfiguration needed):

```bat
python tools\import_texture.py "mygame\textures\custom\mossy_stone_square.png" --name mossy_stone_square --size 128 --source-note "User-provided mossy stone texture"
python tools\import_texture.py "mygame\textures\custom\mossy_stone_tall.png" --name mossy_stone_tall --size 128 --aspect 1:4 --source-note "User-provided mossy cliff; intentional 1:4 aspect"
```

Run each once, stop on error, and do not type the output success messages back
into the terminal. Existing exports are not overwritten without `--replace`.
The materials are `imported/mossy_stone_square` (128x128) and
`imported/mossy_stone_tall` (128x512). Apply and orient them in TrenchBroom, keep
matching X/Y scale for the intended exported proportions, **save** the map, then
compile and stage fresh snapshots. At scale 1 the tall material repeats over
128x512 map units along its texture axes; scale 0.5 on both axes gives 64x256.
Grayscale editor preview is still expected; true-color TGA is used in-game.

A ZIP of the actual converted WAL/TGA/receipt pairs is supplied separately as a
convenience, outside Git. Its `mygame/textures/imported` tree can instead be
copied into the checkout after updating the tool. Do not use both installation
methods or overwrite prior unrelated exports. Source PNGs are not included in
that bundle and remain unchanged. Keep the original art and provenance records.
No Windows files are changed by the agent-side conversion itself.

## Editing / 128-pixel short-edge alternative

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

## Native 128x128 comparison / filtering feedback

The user subsequently supplied `mossy_stone_square-2.png`, verified as opaque
128x128 RGBA. It was exported under a **new name**,
`imported/mossy_stone_native128`, at 128x128, without changing the older mossy
materials or original PNG. All **16384 decoded RGB pixels** match the color TGA
exactly (after accounting for TGA's BGR channel order). The source SHA-256 is
`42df5789a88a2f3afc9c44aaa9c3991936ba698cb99479b0cac6857bc32bb767`.
The WAL fallback remains grayscale with averaged mip levels; the color TGA base
image is not resized or requantized. The renderer can still generate its own
smaller color mip levels for that TGA. This verifies the import path,
not that the new source is artistically sharper in-game.

The user saw no visible difference when entering `gl_texturemode GL_NEAREST`.
The console screenshot shows no reported invalid-mode error. In this engine,
valid assignments normally print no success message. Query the actual value
with **`gl_texturemode` alone**. The renderer's change callback updates loaded
wall/skin texture filtering, so a restart isn't normally required for this cvar.
Our baseline `GL_NEAREST_MIPMAP_NEAREST` already uses nearest magnification;
`GL_NEAREST` can look identical on a nearby wall because it mainly removes mip
selection in this comparison. Filtering cannot undo averaging baked into an
older export. No filtering/rendering default changes are made for this test.

An asset-only ZIP is supplied separately, containing the new WAL/TGA/receipt
under `mygame/textures/imported` plus a readme. Copy its `mygame` folder into the
checkout root (merge, don't nest `mygame/mygame` or overwrite existing exports).
This is an alternative to running the unchanged importer locally with `--size
128` and `--name mossy_stone_native128`. Original PNGs aren't bundled and no
custom image binaries are committed. The existing stager validates/copies the
new import like the earlier ones; no new engine build or Meson configuration.

Reload TrenchBroom assets, apply the **new name** to one comparison face, keep
another face on the older *square* material with matching scales, save the map,
compile and stage a new snapshot (e.g. `build-runtime-native128-host`). Close
old games and launch the new snapshot. Use comparable lighting/viewing distance;
comparing different square/tall art and different scales won't isolate export
softening. Check close/mid-distance behavior with the same filtering. Native
artwork can still contain soft detail of its own, and oblique viewing/mip levels
can change the result. Windows acceptance of this new material remains pending.
The black-player appearance is a separate open issue, not fixed by this import.

## Validation / boundaries

Tests cover PNG RGB/RGBA and all five scanline filters, split IDATs, CRC/truncation,
unsupported/transparency/animation rejection, bounded decompression, known area
averages, 1024-to-128 orientation, WAL mip offsets/opacity, color TGA bytes,
source/palette preservation, receipt/hash/content checks, safe names, explicit
replacement, symlink rejection and exact staged files/provenance/manifest hashes.
Rectangular coverage adds both orientations, short-edge ratio validation,
1024x4096 decoding within the existing pixel budget, rectangular mip content and
offsets, v1 square golden hashes, v2 receipt replacement/rejection, and mixed
square/cliff staging with exact dimensions/hashes. Renderer source/default checks
confirm existing TGA override support, not live rectangular rendering. Explicit
aspect tests cover independent X/Y area averages, default non-stretching behavior,
no-upscale guards and override metadata validation. Automated test images remain
procedural fixtures; the separately converted real mossy images were validated
with the same receipt/header checks and unchanged source hashes. A native-size
regression test now verifies nonuniform 128x128 RGBA pixels survive PNG filters,
import and TGA channel conversion exactly. No C, FGD, map source, prediction,
protocol, damage or Meson changes.
This update does not alter the existing lighting issue or other texture files.
