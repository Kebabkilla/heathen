# Make a retro sky in Material Maker 1.8

> **Current artwork:** the user has exported both 256x256 stormy and sunny cloud
> variants. Do not repeat the initial graph lesson. Follow
> [sunny/stormy dome integration](sunny-stormy-sky.md), then brown-earth ground.
> These squares use a dome projection, not the strict panorama input path.

> **Next pipeline:** [seamless panorama sky and animated parallax preview](seamless-sky.md).
> The six-face study below is historical groundwork, not the final seamless path.

The user has completed the first 128x128 study and supplied its graph/PNG.
For a deliberately repeated six-face **test** in the game, follow
[Sky study integration](sky-study-test.md). It is not a seamless finished sky.

Start with the beginner walkthrough below. The later sections are optional
background and the eventual skybox pipeline—not extra steps to do immediately.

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

## Complete beginner walkthrough: your first cloud image

**Goal:** save an editable Material Maker project and export one opaque 128x128
cloud PNG. This is an art study, **not yet a sky installed in the game**. No
terminal commands, map editing, downloads, texture importer or game builds are
needed for this exercise. Allow roughly 15-25 minutes.

We will use only this chain:

```text
FBM -> Colorize -> Quantize -> Material: Albedo
```

A **node** is a processing box; a **port** is a small connector on its edge;
a **wire** carries an image between nodes. Outputs are on the right, inputs on
the left. Connecting a different output to an occupied input replaces its wire.
The image updates automatically: there is no “run graph” step.

### A. Open and save a new material

1. Open Material Maker 1.8.
2. Choose **File > New material**, not New paint project. A new material contains
   a Material output node in the central graph. If an empty material already
   opened automatically, you can use that instead.
3. Choose **File > Save as**. Save outside generated game-runtime folders, e.g.
   in your existing art-work folder as **`heathen_sky_cloud_study.ptex`**.
   The .ptex file is the editable recipe; it is not a game texture.
4. Identify the central graph, Library panel, 2D preview and 3D preview. We will
   judge the flat **2D preview**, not reflections/lighting on the 3D sphere.
5. Set your Static PBR Material output resolution to **128x128** as in your
   existing texture project. If the exact resolution control isn't visible,
   don't change unrelated settings: we will also explicitly check export size.
   No Emboss/buffer nodes are needed for this first graph.

### B. Add the FBM noise node

6. Move the mouse over an empty part of the graph and press **Space**. This opens
   the node menu. Right-click in empty graph space is another documented route.
7. Type **FBM** into the menu's filter/search field. Choose the ordinary **2D
   Noise / FBM** node—not 3D Texture FBM or an SDF node. Alternatively drag FBM
   from the Library into the graph.
8. Click the FBM node's title. Its grayscale output should appear in the 2D
   preview. Drag the title to place the node on the left of your graph.
9. Set its parameters to these starting values (press Enter to accept typed
   values):

   | Parameter | Starting value |
   | --- | --- |
   | Noise | Perlin, if offered |
   | X scale | 3 |
   | Y scale | 3 |
   | Folds | 0 |
   | Iterations | 3 |
   | Persistence (may be labeled Persistance) | 0.5 |
   | Lacunarity, if exposed | 2 |
   | Offset | Leave its default |

   Leave any parameters not listed alone. The preview should contain several
   broad gray cloud-like regions. These are starting settings, not an exact
   recreation of a screenshot; noise seeds and node variants can differ.
10. If the image looks like tiny gravel, check that you didn't choose the 3D/SDF
    node, set X/Y scale near 20, or enable Folds. Don't add detail noise yet.

### C. Create a sky-colored Colorize node

11. We can avoid manually editing gradient handles: Material Maker 1.8 documents
    a shortcut that creates a Colorize node from pasted HTML colors.
12. Copy **only this next line**, including the # characters:

    ```text
    #30394F #515B73 #858D9E #ADB2BE
    ```

    This is color data to paste into Material Maker, **not a terminal command**.
13. Click empty graph space (not a number/text entry) and press **Ctrl+V**.
    A **Colorize** node should appear with those colors in its gradient. Move
    it to the right of FBM. If it doesn't appear, add Filter / Colorize from the
    Space menu instead; select its gradient control to edit the endpoint colors.
    If that editor is unclear, send its screenshot rather than guessing.
14. Drag from the **right-side FBM output connector** to the **left-side
    Colorize input connector**. Release on the connector, not on the node title.
15. Click Colorize's title. The 2D preview should now be blue-gray cloud shapes.
    Dark noise maps to the gradient's left end, light noise to the right end.
    If you still see grayscale, check that Colorize—not FBM—is selected.

This deliberately simple gradient colors the open sky and clouds together.
Separate masks/horizon gradients can come later; don't build them yet.

### D. Add the final color bands

16. In empty graph space, press Space, search **Quantize**, and add the ordinary
    2D Filter / Quantize node to the right of Colorize.
17. Connect **Colorize output -> Quantize input**. If the node exposes several
    image slots, use the first input/output pair.
18. Set **Steps = 12**. Click Quantize's title to preview its result.
19. Compare 8, 12 and 16 Steps, then leave the version you prefer. Lower values
    give stronger banding; they don't change pixel dimensions. This is not a
    promise of exactly 12 total image colors.
20. Connect **Quantize output -> Albedo input of the Material node**. Do not
    connect it to Normal, Roughness, Metallic or Height. The 3D material preview
    may change, but the selected Quantize output in the 2D view is our reference.

If you connected the wrong port, drag the connected input away into empty space
and release to disconnect, then reconnect. If something unexpected is created,
use **Edit > Undo**. To find lost nodes, use **View > Center view**.

### E. Check without adding extra effects

21. Select Quantize again. In Preview2D, keep your **Filter: None** setting.
    Right-click the 2D preview for its display options; reset zoom/position if
    needed. A preview post-process is not proof of exported pixel dimensions.
22. Look for broad clouds and a restrained palette—not moss-like black outlines,
    bright speckles or fine stone noise. No Emboss, Warp, second noise or Blend
    node is required to finish this first exercise.
23. If clouds are too busy, reduce FBM Iterations from 3 to **2**. If too many
    cloud groups fill the image, reduce X/Y scale from 3 to **2**. Change one
    setting, reselect Quantize, and inspect before changing something else.
24. **Ctrl+S** to save the editable graph.

### F. Export the actual final image

25. Click **Quantize's output port** to ensure that exact output is shown in the
    first 2D preview. Don't export the grayscale FBM output by accident.
26. Right-click inside the **2D preview**, and choose its image export action.
    The 1.8 manual documents export of the previewed node here; wording/layout
    can vary. Use the still-image export, **not Export animation**.
27. In the export controls, choose **PNG** and **128x128** (or a square size of
    128 if a single dimension control is used). Save as **`sky_cloud_study.png`**
    beside the .ptex project, not in a build-runtime folder. If you can't find
    the size control, send a screenshot of the export dialog before proceeding.
28. In Windows Explorer, right-click the PNG > **Properties > Details**. Confirm
    **Width 128 pixels, Height 128 pixels**. An enlarged editor preview is not
    a substitute for this check. Export opaque color, not transparent clouds.
29. Send **the PNG and one screenshot showing the whole connected graph**.
    Keep the .ptex file so edits remain procedural.

**Stop here for the first sky-art checkpoint.** Do not run the wall importer,
change the map ceiling, generate six unrelated pictures or install this square
as a skybox. The later sections explain why projection/export is separate. The
art task need not block continuing game-code milestones.

### Beginner troubleshooting

| What you see | What to check |
| --- | --- |
| Gray image | Select Colorize/Quantize, not FBM; check the Colorize input wire |
| Stripes instead of clouds | Colorize may be showing its default input because FBM isn't connected |
| Uniform color | Inspect FBM first, then check gradient colors and the selected preview output |
| Blue-gray clouds in 2D, odd lighting on sphere | Use 2D to judge art; sphere lighting isn't exported sky illumination |
| New nodes when trying to connect | Release wires on ports, not blank space |
| 1024x1024 PNG | Correct the image export size; preview zoom didn't set file dimensions |
| Entire graph is slow | Remove optional effects, inspect resolution-owning nodes, stay at the study size |

### References checked for this walkthrough

Material Maker's **1.8-tag** documentation (not a claimed GUI test):

- [First steps / adding and connecting nodes](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/user_interface_first_steps.rst)
- [Graph controls](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/user_interface_graph_panel.rst)
- [Colorize, including paste-colors shortcut](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/node_filter_colorize.rst)
- [FBM parameters](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/node_noise_fbm.rst)
- [2D preview and node-image export](https://github.com/RodZill4/material-maker/blob/1.8/material_maker/doc/user_interface_2d_preview_panel.rst)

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
the [panorama importer](seamless-sky.md) now supplies that separate conversion,
with explicit source-wrap/pole validation and nearest sampling.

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

The new [sky-study test path](sky-study-test.md) now supplies registered six-face
study staging, the existing worldspawn sky fields in FGD and a SURF_SKY marker
material. Arbitrary env folders still are not copied. The wall-texture importer
is not a skybox importer. Use the study path for the first sealed-map test; final
projection-correct artwork remains a separate step. Do not use baseq2 or retail
PAKs as a workaround.

**Next action:** the first cloud study remains the color/shape reference.
Refine a coherent panorama and use the [new seamless pipeline](seamless-sky.md);
an opt-in animated/parallax cloud preview is separate from the authored background.
