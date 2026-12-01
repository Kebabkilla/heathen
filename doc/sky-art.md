# Sky artwork recommendation for Heathen

## Art direction first

For the late-1990s fantasy look, start with a still **overcast dusk sky**: muted
blue-gray or violet above, a slightly warmer/darker horizon, and a few broad
readable cloud masses. Keep the horizon low enough not to dominate canyon walls.
Avoid detailed mountains initially; they expose scale/perspective seams and can
conflict with actual level silhouettes. A restrained palette with deliberate
banding fits the existing art better than highly photographic HDR clouds.

Recommended final resolution: **256x256 per cube face** for the first test.
128x128 is a deliberately chunkier option; 512x512 if 256 visibly lacks detail.
A sky fills a large angular area, so it need not use the same resolution as a
128x128 wall texture. No normal, roughness, metallic, specular or depth maps.
Use opaque RGB color art; no transparent cloud holes are needed for a static sky.
Keep cloud shading coherent with a single implied light direction. A visible sun
should eventually agree with compiled sunlight/shadow direction in the level.
Don't add a bright sun until that direction is chosen.

## Quake II skybox format: six views, not six independent paintings

The simplest supported path in this checkout is a legacy six-face environment
skybox. The renderer loads a basename plus these suffixes:

```text
mygame/env/heathen_duskrt.tga
mygame/env/heathen_dusklf.tga
mygame/env/heathen_duskbk.tga
mygame/env/heathen_duskft.tga
mygame/env/heathen_duskup.tga
mygame/env/heathen_duskdn.tga
```

These are six **separate square images**, right/left/back/front/up/down, all
with consistent orientation and adjoining edges. The engine also has a modern
cubemap path; the six-face TGA fallback avoids requiring a particular packed
cubemap layout and does not depend on optional PNG support. Do not guess flips
or face rotations from these names alone: use a cube preview and an orientation
label/grid test before final export.

A 128x512 cliff texture or one tiled cloud image is not a complete skybox.
Putting a cloud texture on a flat ceiling produces a textured ceiling, not a
sky at infinity. Making six unrelated AI generations almost always creates
mismatched cloud edges, exposure and horizons.

## Recommended creation workflow

1. Author **one coherent environment**. Two useful routes:
   - In Blender (if desired), build/procedurally shade a cloud environment,
     render six 90-degree square views from exactly the same point, and export
     color only. Use a cubemap workflow that maintains shared orientation.
   - Paint/generate an equirectangular 2:1 panorama, make its left/right seam
     continuous and check the poles, then convert it to a cubemap using a proper
     panorama-to-cube projection tool. Cropping a panorama into six squares is
     not equivalent to projection conversion.
2. Material Maker can help create the cloud/noise layers and limited colors,
   but a flat tileable cloud material alone doesn't supply the six perspective
   views. Keep broad structure; avoid full-frame high-frequency FBM speckle.
3. Inspect the six faces assembled as a cube: all 12 edges, the four-side horizon
   and the top/bottom joins. Check that no face has a different exposure.
4. Resize to the chosen final cube resolution, then do final palette/banding
   cleanup at that size. This avoids averaging away quantized color bands after
   the fact. Preview nearest-filtered at enlarged size, but also view in motion.
5. Keep the editable project, source panorama and color PNG masters. Export
   opaque true-color TGA runtime faces only after their layout has been checked.
   A sky's true colors should not be reduced to our WAL grayscale palette.

If using AI to create a panorama source, a useful brief is:
“Equirectangular environment panorama, full 360-degree overcast fantasy dusk sky,
muted slate-blue and violet, broad layered cloud masses, restrained warm horizon,
uniform exposure, late-1990s painted game art, no ground objects, no text, no sun,
continuous left/right boundary.” A prompt is not proof of correct projection or
seamlessness: conversion and cube inspection remain necessary. No art is generated
or downloaded by this guide, and no installation is required just to plan it.

## Project integration is a separate small milestone

**Do not open the map to the void or delete its sealing ceiling yet.** In Quake II,
interior sky-facing brush faces receive SURF_SKY while the brush shell continues
to seal the map; the worldspawn `sky` key selects the environment basename.
Visible sky art and compiled illumination are separate: a skybox image by itself
doesn't install the desired sunlight/ambient setup. The pinned ericw compiler
needs a deliberate tested lighting configuration, not blindly copied parameters.

The current small `game.fgd` does not expose the sky settings, and the runtime
stager currently copies generated materials/registered texture imports, **not
arbitrary env folders**. Existing `import_texture.py` creates wall-material
WAL/TGA pairs; don't run it on skybox faces or expect it to register a skybox.
Before testing a sky in-game we should add explicit sky asset validation/staging,
FGD worldspawn sky fields where appropriate, a source-controlled sky-face marker
material, and a sealed test-map/checklist. No such entity/map/staging changes are
made in this recommendation-only step. Don't place assets under baseq2 or install
retail PAKs to work around missing sky art.

Next art handoff: one panorama plus its dimensions/provenance, or six original
cube faces with their orientation convention and a cube preview. We'll verify
that input, convert/export if needed, and wire it through a separate compilable
milestone before altering the working sandbox's ceiling.
