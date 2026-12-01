# Make a retro sky in Material Maker 1.8

This guide focuses on **authoring the artwork in Material Maker**, using the
noise, Blend, Colorize and Quantize workflow already used for Heathen textures.
You don't need to move the artwork creation to Blender. The final environment
projection/export is a separate step: an ordinary flat Albedo export is not,
by itself, a six-face Quake II skybox.

Node labels/available controls can differ between Material Maker builds. The
names below follow the user's existing 1.8 workflow; the operations matter more
than exact port labels. This is a proposed recipe, not a supplied/tested .ptex
graph. If a node or input differs, send its inspector screenshot rather than
hunting for an assumed “Export Quake II Sky” button.

## First target: quiet overcast fantasy sky

Start with a still slate-blue/violet sky, broad muted cloud masses and a gently
warmer horizon. No stars, mountains or visible sun yet. That gives us fewer seams
and no obvious mismatch with the level's eventual sunlight direction.

Use color/Albedo only. No roughness, metallic, normal, height or PBR lighting
exports. Do not bake a glossy material-preview sphere's lighting into the image.
Some restrained painted cloud shading is fine, but the sky should represent a
distant environment, not embossed stone.

## 1. Build and inspect a square cloud study first

Use the familiar **Static PBR Material** with **128x128** output. Connect only
Albedo. Set **Preview2D Filter: None** and set any resolution-owning buffered
nodes to 128x128 too, just as with the mossy textures. Keep the editable project.

This square is a fast art study, **not** the final environment format. Don't
stretch it onto the ceiling or call it a finished skybox.

### Suggested graph

```text
FBM Noise (broad) -----------------------------+
                                               Blend (Multiply, subtle)
FBM Noise (secondary) -> optional gentle Warp --+
                         |
                         v
                  Filter/Tones (soft cloud mask)
                         |
                         +--------------------------> final Blend mask

cloud field -> Colorize (cloud tones) --------------> final Blend cloud input
background color / background field ---------------> final Blend sky input
                                                       |
                                                       v
                                                Quantize -> Albedo
```

Blend input names/order vary: use the preview to verify that **white mask reveals
clouds and black mask reveals sky**, swapping inputs/inverting the mask if needed.
Wire an acyclic graph: the warp/noise branch must not depend on the final Blend.

## 2. Make broad cloud shapes, not fine stone noise

1. Add **FBM Noise** as the broad cloud field. Start around **Scale 2-4**.
   Use a low-detail/few-octave setting if your node exposes one. The goal is a
   few connected cloud groups, not hundreds of tiny islands.
2. Add a second FBM at about **Scale 6-8** for variation. Combine it subtly with
   the broad field using **Blend**. Start with Multiply at a small influence,
   roughly **0.1-0.2** where that node's mix control uses a 0-1 range. Verify the
   broad silhouette survives; these numbers are starting points, not a preset.
3. Optionally apply **Warp** with a low-scale noise driver, around **0.01-0.03**
   Amount to start. Stop before the clouds become worm-like/veiny. Skip Warp for
   the first successful sky if the wiring is distracting.
4. Shape the field with **Filter/Tones** to leave both open sky and cloud masses.
   Keep a broad transition: a hard threshold makes camouflage-like blobs; too
   much contrast makes the sky read as the mossy rock material.

For this first sky, avoid the folded high-contrast rock setup and strong Emboss.
Cloud volume should come mainly from broad tone changes, not outlines around
every noise island. Check the field in grayscale before assigning colors.

## 3. Color the sky and clouds separately

Use your familiar **Colorize** gradient node for the cloud field. Try these
sRGB hex colors as an art starting point, not a required palette:

| Role | Example |
| --- | --- |
| Upper/open sky | `#30394F` |
| Softer horizon atmosphere | `#77717D` |
| Cloud shadow | `#414555` |
| Cloud body | `#737887` |
| Restrained lit cloud edge | `#A5A6AC` |

Map the darker cloud values to shadow, middle values to body, and reserve the
lightest color for a small portion of the field. Blend those clouds over an
open-sky background with the mask from step 2. Keep highlights below pure white
and shadows above featureless black for this study.

Initially a **constant sky color** is enough. Once cloud shapes work, use a
vertical gradient field, passed through Colorize if needed, to vary atmosphere
with height. Find a gradient/UV-coordinate node in your installed node browser;
we haven't verified an exact node/port name for that control in your build.
For a panorama, that field needs to depend on **vertical position only**, not
horizontal position, so it does not introduce a left/right seam.

## 4. Pixel treatment last

Put the final **Quantize after the cloud/background Blend**, so the moss/cloud
blend doesn't reintroduce continuous tones after your color crunch. Start with
**12-16 Steps**, then compare 8, 12 and 16 visually. Steps are not a guaranteed
count of total image colors or a hardware palette format.

Keep resolution-owning nodes at the intended working output, inspect at native
size, and enlarge with nearest display filtering to inspect pixels. Don't
sharpen by piling on fine FBM noise. Use a small number of broad, readable bands.
If the noise's natural transitions look too smooth, simplify/reshape the tonal
field before applying stronger Quantize; don't merely stretch the texture.

**First checkpoint:** save the Material Maker graph and export this square study
as an opaque **128x128 RGB/RGBA PNG**. Send that image and a screenshot of the
node graph. This lets us judge cloud shapes/colors before introducing projection
and seams. No map rebuild, texture import command or skybox staging is needed
for this art-only checkpoint.

## 5. Expand the artwork into an environment source

Once the square study looks good, make a separate environment version of the
graph. A practical source format is a **2:1 equirectangular panorama**, initially
**1024x512**. This is a projection intermediate, not a return to oversized wall
textures: a panorama describes the whole sphere, while the final cube has six
separate views.

If your Material Maker output/export controls allow independent width/height,
use that 2:1 size and check the actual exported PNG dimensions. Do **not** assume
that “128 resolution” means 128x256 or that changing a preview aspect changes
export dimensions. If the installed material/export setup only allows squares,
keep it square for the first art checkpoint and send the output inspector; we
can supply a controlled assembly/projection tool next. Don't silently resize a
square preview and assume it became a spherical environment.

For a proper panorama:

- Left/right must join continuously. Use a periodic/wrapping noise setup where
  available and inspect the actual wrap. Warping can break an otherwise tileable
  field; a node being called procedural is not proof of seamless output.
- Make the cloud groups broader than in the tiny square study if the panorama
  otherwise contains a lot more repetitions. Inspect the whole panorama.
- Top and bottom represent the sphere's poles. Fade cloud detail toward uniform
  colors at those edges, otherwise a simple 2D noise field can pinch when
  projected. The horizon sits around the middle of an equirectangular panorama;
  don't paint the horizon at the bottom edge as if this were a flat landscape.
- A horizontal offset/wrapped preview is useful for checking the left/right
  join. Any externally edited cleanup must preserve the 2:1 projection.
- Keep the palette restrained and brightness consistent across the full width.

Tileable 2D clouds are useful ingredients, but they do not automatically become
correct spherical clouds. A panorama/cube preview is the acceptance check.

## 6. Convert/export the final Quake II skybox separately

Material Maker is suitable for the art above. We have **not verified a native
six-face cubemap exporter in this user's 1.8 setup**. Don't confuse its lit 3D
material preview with exported environment artwork. Unless an appropriate export
node/template is confirmed, use a proper panorama-to-cubemap conversion after
exporting the PNG. No Blender installation is required just to start this guide;
we can add a focused conversion tool after reviewing the source panorama.

Choose **256x256 per final cube face** initially (128 for an intentionally
chunkier sky). Conversion samples the panorama, so inspect the final cube faces
and apply the final color-band/pixel cleanup there as needed. A quantized
panorama can gain intermediate colors during resampling; don't claim its final
palette remains unchanged without checking.

The existing renderer's legacy naming convention is:

```text
mygame/env/heathen_duskrt.tga
mygame/env/heathen_dusklf.tga
mygame/env/heathen_duskbk.tga
mygame/env/heathen_duskft.tga
mygame/env/heathen_duskup.tga
mygame/env/heathen_duskdn.tga
```

These are right/left/back/front/up/down views of **one** environment. Don't
independently generate six skies or just crop a panorama into six squares.
Check all cube edges, pole joins and orientation with a cube preview; verify
flips/rotations using labels before final art. Export opaque color TGA without
reducing it to our grayscale WAL palette. Keep PNG masters, source graph and
provenance/license records.

## 7. Game integration comes after the art check

**Keep the map sealed; don't delete its ceiling to expose the void.** A visible
sky face will use SURF_SKY while the outer brush shell continues sealing the map.
The worldspawn `sky` value selects the environment basename. Visible art does
not automatically supply correct compiled sunlight or ambient illumination.

Our current stager does **not** copy arbitrary `env` folders, the minimal FGD
doesn't expose the planned sky setup, and the wall-texture importer is not a
skybox importer. A separate small milestone must add validated sky staging,
needed FGD fields/sky-marker material and a sealed-map lighting test. This guide
makes no entity/FGD/map or staging changes. Do not use baseq2 or retail PAKs as a
workaround.

**Next action:** build/export the 128x128 cloud study in Material Maker and send
its PNG plus graph screenshot. We'll tune that actual graph here, then move to
a coherent panorama/cube source and finally the engine integration.
