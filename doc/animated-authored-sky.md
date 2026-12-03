# Scrolling authored sky preview

The user accepted the visible procedural moving clouds in PR #17, but correctly
observed that the painted cloud shapes behind them remained fixed. This opt-in
renderer mode removes that stationary upper-dome image, instead sampling the
registered authored art as two world-plane scrolling layers over a flat sky
color. It is a Quake-1-inspired presentation, not an exact Quake 1 implementation
or a rotation of the entire skybox. Final appearance is pending a Windows audition.

## Scope and controls

- `gl_heathen_skyanim 1`: replace static background with two scrolling authored layers.
- `gl_heathen_skyanim 2`: also gently deform those shapes over time.
- `gl_heathen_skyanim 0`: restore the original static background immediately.
- `gl_heathen_clouds`: existing procedural overlay opacity, independent of the
  authored-layer toggle. Zero hides procedural clouds, not the authored layers.
- `gl_heathen_cloudspeed`: shared wind multiplier for both systems. Zero freezes
  wind and shape deformation, while finite-plane camera translation still changes layer coordinates.
- `gl_heathen_cloudheight 2048`: near authored/procedural planes at world Z 2048,
  far planes at world Z 4096. These are world heights, not camera-relative offsets.
  A layer disappears above its plane; below-horizon rays use only the base color.

Renderer defaults stay opt-in. The new `heathen-sky-animated.cfg` sets authored
mode 2, procedural strength 0.65, speed 3, height 2048 and sky-only bilinear sampling.
It deliberately does not select a sky basename. Explicit sunny/stormy comparison
configs disable authored mode to keep their static audition meaningful.

Use only with the registered cloud-dome exports, preferably smooth v2, with sky
rotation zero and shaders/cubemaps already enabled. The dome's uniform lower
hemisphere supplies the plain open-sky color. This is not a general-purpose
animation for arbitrary landscape panoramas or cubemaps with ground pictures.
The legacy classic-sky shader and non-sky materials are unchanged.

## How artwork is reused without another import

The renderer reuses the existing dome cubemap, so there are no new source PNGs,
retained-source copies, image dependencies or export formats. It samples a
central patch of the dome through inverse stereographic projection, converting
world Z-up directions to cubemap Y-up coordinates. The patch stays above the
importer's horizon fade. Two projected planes scroll this patch at independent
rates/scales/offsets. Both coordinates use camera world position, not cube face
IDs; there are no independently scrolled face edges.

The original square PNG was not authored as a seamless tile. Mirrored periodic
coordinates make arbitrary patch boundaries continuous without editing it.
Trade-offs: reflected/repeated shapes may be visible, only the central part of
the original artwork is used, and fold derivatives are not smooth. Near/far art
share the same source rather than being separately hand-painted cloud assets.
The foreground mask estimates cloud coverage from color difference to the
source's flat base; this works for the supplied art but is not a hand-authored
alpha mask. These limitations need visual evaluation. An eventual purpose-made
seamless cloud/alpha texture can improve them without changing the originals.

The far authored layer blends at 0.75 coverage; the near can reach 1.0. Both fade
at the horizon. The liked brighter procedural overlay is composited afterward.
No stationary upper-sky image remains behind the layers in this mode.

## Windows update after approval and merge

Close the game. In the normal Windows build Command Prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Stop if pull or build fails. On success:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "mygame\heathen-sky-animated.cfg" "build-runtime-sky-fix-v2\mygame\heathen-sky-animated.cfg"
notepad "build-runtime-sky-fix-v2\mygame\heathen-sky-local-day.cfg"
```

Keep the existing local sky selection. The user's audit confirmed that their
`heathen_stormy_v2` registration actually contains the supplied blue sunny PNG;
do not reverse the global tracked configs to accommodate that local naming.
Add this as the **last line** of the local day config, after its old settings:

```text
exec heathen-sky-animated.cfg
```

This replaces the previous local height 768 with 2048 automatically each launch.
Save and close Notepad, then launch the existing advanced-sky launcher:

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

No texture reimport, restaging, map compilation, new runtime folder or manual
`vid_restart` is needed. The advanced launcher already enables shaders/cubemaps
before startup and runs the local day config after entering the map.
As with the prior executable-only update, the old runtime manifest is no longer
a fresh hash receipt for changed executable/config files. Assets are unchanged.

### Short visual comparison

With the new mode running, stand still and watch a recognizable authored cloud
edge move. For a diagnostic that hides procedural clouds but leaves the authored
layers running, enter `gl_heathen_clouds 0`. Restore `gl_heathen_clouds 0.65` afterward.
`gl_heathen_skyanim 0` restores the fixed painted background for comparison;
`gl_heathen_skyanim 2` restores the evolving mode; `1` compares scrolling only. No restart is needed for these.
Height 2048 reduces translation parallax relative to the old 768 setting, as
requested; do not promise the same apparent speed from camera movement.

## Verification boundaries

Production shader generation harness covers desktop GLSL 130/140 and ES 300,
including sky/fog/bloom and non-sky mesh paths. Numerical/source-bound tests
check periodic/continuous reflected coordinates, projection normalization and
avoidance of the baked horizon fade, independent drift, speed-zero behavior,
translation parallax, opt-in uniform wiring, config staging and no static upper
sample in authored mode. These are not a live GPU or aesthetic acceptance test.


## Evolving texture follow-up

The user reports the scrolling sky is nearly perfect, but asks for lower
procedural-cloud opacity, more apparent texture detail and shape evolution
rather than drift alone. The preview config now uses overlay strength 0.65.
Heights remain 2048/4096. Mode 2 adds low-amplitude time-varying two-axis UV
warping before the mirrored art sample. This changes relative positions of
features (non-rigid deformation), not just their common scrolling offset.
It is not a frame sequence, fluid simulation, or newly generated art. Mode 1
preserves the previously liked scroll-only behavior. Speed zero freezes both.

Reference supplied: https://www.youtube.com/watch?v=ViJ31TjXpOQ from 0:08.
Only the page metadata was retrievable, not video playback; no claim of exact
visual matching or knowledge of that implementation is made.

Resolution is a separate constraint: the source is 256 square and the mirrored
central patch uses only part of it. Sky-only bilinear filtering is already on.
Larger face exports cannot invent source details. No source resizing, global
filtering, sharpening or palette changes are made. A higher-detail hand-authored
seamless cloud/alpha texture is the eventual improvement if needed; retain both
originals. This deformation revision should be auditioned before requesting
new artwork or claiming the low-resolution appearance solved.

For the existing advanced launcher, the Windows update is the same two copies
above: rebuilt q2pro.exe plus the new heathen-sky-animated.cfg. Keep the local day
config's final `exec heathen-sky-animated.cfg`; do not replace that with old
hard-coded opacity settings. Console comparison after updating: skyAnim mode 1
for drift only, mode 2 for evolving shapes; `gl_heathen_clouds 0.65` for the softer
overlay. No reimport/restaging/new runtime/restart command is required.

## Smaller authored pattern follow-up

After the HD audition (images 147/148), the user still finds enlarged cloud
edges too jagged and asks to zoom the texture out. New `gl_heathen_skyscale`
controls only the two authored plane texture scales, independently of their
heights and procedural overlay. Default 1 preserves prior behavior; preview
config uses 0.5 for half-size features. Values clamp to 0.25..4 with non-finite
input falling back to 1. The existing reserved vec2 uniform slot is reused;
C/GLSL layouts retain their size/alignment. No additional texture or sampler.

The smaller setting fits more pattern into the view. It does not add detail,
change the source image, or guarantee alias-free edges. Sky-only bilinear
filtering remains enabled; repeated/mirrored shapes may become more apparent.
Procedural pattern scales, world heights 2048/4096, wind coordinate rates,
opacity 0.65 and deformation settings stay unchanged. World-space feature travel
is smaller with smaller features; texture-space wind rates are unchanged.

After approval/merge, close the game, pull and build as above, then replace only
the executable and the animated config in the existing runtime:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "mygame\heathen-sky-animated.cfg" "build-runtime-sky-fix-v2\mygame\heathen-sky-animated.cfg"
```

Keep the local day config as just the selected sky followed by
`exec heathen-sky-animated.cfg`; old settings appended after exec override the
new defaults. Launch the same advanced launcher. No reimport, map build,
restaging, new folder, or manual renderer restart is needed for this change.

In-game comparisons after the new build:

```text
gl_heathen_skyscale 0.5
```

Half-size is the new preview. `0.75` is a gentler reduction; `1` restores the
previous feature size. Values apply immediately. Visual edge quality and
repetition still require user evaluation; do not claim the jaggedness solved
from build/tests alone.
