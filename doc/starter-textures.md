# Original starter textures and pixel-art workflow

## What the screenshots show

- The gray checker on the placeholder player was deliberately baked into its
  generated `grunt.pcx` skin. It becomes obvious in shadow and can wash out in
  bright areas. It is not a transparent grating or a shadow-map effect. The
  generator now writes a plain opaque mid-gray (palette index 144) skin instead.
  Model lighting stays enabled; there are no fullbright/renderer fixes or model
  geometry changes. The user subsequently reported the updated map/materials
  working, but the player appeared completely black, with a screenshot of both
  player silhouettes. That is an **open rendering/lighting issue**, not accepted
  final appearance and not proven to be caused by the skin. It doesn't block
  collision/camera/server-aim diagnostics; don't hide it with a fullbright hack.
  The local sandbox/BSP and renderer state are not available here to establish
  its cause. No rendering fix is claimed by the next server-aim milestone.
- The red/black stairs look like a missing-texture fallback. The exact material
  name cannot be read from the screenshot, and the user's edited map is not in
  this checkout. Inspect the selected stair face's texture name in TrenchBroom.
  Up to this update only `heathen/blockout` was generated/staged. A texture visible
  in the editor may come from a search path that the isolated runtime doesn't use.

Do not solve missing textures by installing Quake II PAKs or hiding the fallback.
Use original materials present in both the compiler and staged runtime.

## Included set

`python tools\generate_blockout.py` now generates the original palette, unchanged
`heathen/blockout` WAL, and eight additional **64x64 opaque grayscale WALs**:

| Texture in TrenchBroom | Intended use |
| --- | --- |
| `heathen/stone` | Large staggered masonry blocks |
| `heathen/brick` | Smaller staggered bricks |
| `heathen/floor` | Square stone floor tiles |
| `heathen/wood` | Planks with dark seams/nails |
| `heathen/metal` | Simple bordered/riveted metal panels |
| `heathen/steps` | Parallel highlighted tread edges |
| `heathen/plaster` | Low-contrast wall fill |
| `heathen/rock` | Rough blocky stone fill |

These are intentionally simple programmer-art materials, not a finished Quake
texture pack. All use our existing shared grayscale palette unchanged, solid
contents, no transparency or special surface effects, and four mip levels. New
materials use averaged mip levels to reduce distant noise. Coordinate sampling
is periodic; check tiling/composition in the editor and game before final use.
They are deterministic Python source, original to this project, under the
project's GPL-2.0-or-later license. No downloads, third-party packages or retail
art are involved. Generated WALs remain ignored, not committed binaries.

The generator writes only its named outputs, never map sources or unrelated
custom textures. Both the map builder and runtime stager call the same generator,
so all these materials are included automatically in every fresh staged snapshot.

## Windows update and fix the stairs

Close games, save your sandbox in TrenchBroom, then:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\generate_blockout.py
```

**The engine build is required for the Escape change. No Meson reconfiguration.**
The skin/textures are generated during staging; rebuilding alone doesn't update
an old staged runtime.

1. Reload the map/material collection in TrenchBroom (or close/reopen the saved
   map). Keep `mygame` enabled under Mods and the existing project game path.
2. Find the `heathen` materials. Select the stair faces and apply
   `heathen/steps` or `heathen/stone`, including risers/sides, not just treads.
   Set ordinary opaque surface flags; remove any accidentally inherited special
   surface settings from unrelated materials. Align/rotate/scale the texture to
   suit the step geometry; `steps` doesn't automatically recognize tread edges.
3. Save the map, then compile it again. The material *name* is part of the map
   and BSP, so merely adding a new WAL does not rename old missing references.

For the suggested sandbox basename:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-textures-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-textures-guest
```

Only stage after successful compilation. If your basename differs, substitute it
in all three commands. Use new runtime names if these already exist. Launch the
host's `launch-test.cmd`, then the guest's `launch-join.cmd`; don't launch old
sandbox snapshots, which still contain old assets/executables/BSPs.

Verify: the shadowed player no longer has a checker skin; stairs have the selected
material rather than the fallback; F6, adjust a slider, Escape returns to gameplay
without saving the draft. Repeat via Escape > Options > Camera. Apply once, edit
again, Escape: the applied value must remain, with only the newer draft discarded.
Cancel now closes the whole menu stack too. Right-click retains parent-menu Back
behavior. Other menus' Escape behavior and global key routing aren't changed.

If stairs still show the fallback, send the exact face texture name and the
fresh runtime's `mygame\textures\heathen` file list, plus any missing-image message.
A custom material outside this generated set is **not** automatically copied by
the stager. Do not silently substitute another map or manually mix stale BSPs.

## Recommended art process

For the intended late-1990s fantasy look, start with 64x64 tileable stone/brick,
wood, iron, plaster and dirt. Use 128x128 only where the extra detail is useful.
Consistency of world texel density, mortar size and lighting matters more than
making every image tiny. Keep directional highlights subtle so baked map lighting
can do its job. Existing `GL_NEAREST_MIPMAP_NEAREST` keeps magnification crisp
while selecting mip levels at distance; don't disable all mipmaps to get pixels.

### Hand-painted / procedural (recommended first)

Use an image editor such as GIMP, Krita or Aseprite. Build large readable shapes,
then add restrained chips/grain. Work at target size or preview at target size
often, and check a repeated 3x3 tiling preview for visible seams. Use a small set
of related dark/mid/light tones rather than full-range random noise. The included
procedural set is a functional base, not a restriction on final art.

### Your own photographs

1. Use your own image or an explicitly licensed source; retain provenance and
   license. Don't extract commercial-game textures or use arbitrary image-search
   results. CC0 is a useful source criterion, but verify each download's terms.
2. Choose a flat, evenly lit surface. Correct perspective and crop out deep cast
   shadows, highlights, recognizable props and directional scene lighting.
3. Make it tile: offset half the width/height, heal the exposed center seams, then
   check repetition. Don't just blur the borders.
4. Reduce to 64x64 or 128x128 with an area/box or similar downsampling filter.
   This averages source detail cleanly. Nearest-neighbor is useful for enlarging
   the finished pixels, not usually for shrinking a high-resolution photograph.
5. Reduce contrast/saturation and palette complexity, then manually clean muddy
   shapes, noisy speckles and seams at final resolution. Avoid heavy dithering:
   it often looks like the unwanted player checker when viewed in motion.
6. Check scale and repeated patterns in-game, both lit and shadowed, not just as
   an enlarged texture swatch.

### Generated images

For a future image-based pack, request one material at a time, for example:
“Seamless tileable rough medieval stone blocks, orthographic flat surface,
uniform diffuse illumination, no cast shadows, no perspective, no text, broad
readable shapes suitable for a 64 by 64 pixel game texture.” Then perform the same
seam check, downsample, palette and hand-cleanup steps. A prompt saying seamless
is not proof the result actually tiles. Keep generation/provenance notes.

### Important current pipeline boundary

Our current shared `pics/colormap.pcx` is a **grayscale palette**. A colored image
quantized into today's WAL pipeline becomes grayscale. Eight-bit WAL pixels are
palette indices, not arbitrary RGB. Don't replace the palette with Quake's, and
don't overwrite the current PCX with an unrelated colored image: that would also
change existing WALs and PCX skins/fonts.

The engine has image formats beyond WAL, but this milestone deliberately does
not add a custom-photo importer, RGB material pack, palette redesign or arbitrary
asset copying. Before introducing colored textures, choose a coherent original
palette/export pipeline (including matching editor/compiler/runtime assets), or
explicitly implement and test true-color replacements with matching WAL metadata
and staging. Keep source photos/projects and license records separate from
regenerable runtime outputs. This avoids “works in TrenchBroom, missing in game.”

## Automated coverage and remaining checks

49 stdlib/C-harness tests pass with this update; normal UI and no-UI/variable-FPS
builds compile. Coverage includes registered camera Escape/Cancel callbacks for
direct/nested entry and Apply preservation, skin PCX decoding/palette/opacity,
all material WAL headers/mips/periodicity/determinism, preservation of custom
files, and staged texture bytes/manifest hashes. No real renderer or TrenchBroom
session runs in those tests. New materials, plain skin and Escape mouse-capture
behavior still need the Windows acceptance checks above. No server/game,
shared movement/prediction, FGD, map source or Meson changes are made.
