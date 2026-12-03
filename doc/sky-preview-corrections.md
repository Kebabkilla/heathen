# Sky preview correction: switching, horizon dots, filtering and motion

> **Second audition still unresolved:** user sees reversed-looking sunny/stormy
> selection. The overlay/parallax is liked but wind is subtle; final sky is not
> accepted. Use the [read-only source/runtime audit](sky-variant-audit.md) before
> another import/rebuild/restart loop. Do not assert this correction solved it.

## What the user's screenshots establish

The user reports that sunny/stormy selection does not visibly change the sky,
that it is stationary and excessively pixelated, and that dark dots appear near
the horizon. No cube seams were noticed. **This is not finished-sky acceptance.**
Do not proceed to ground under the assumption that the sky is approved. Keep
brown-earth ground and exterior mapping next; do not reopen character work.

The console echo only proves that a config executed. It is not proof that the
requested image pixels were uploaded. The screenshots alone do not establish
which renderer path/settings or local source filenames were used.

## Roles: Material Maker, TrenchBroom, engine

- Material Maker authors/exports the actual cloud artwork.
- Python projects that artwork into six direction-correct faces.
- TrenchBroom marks solid sky brush faces with SURF_SKY and sets the worldspawn
  environment basename. It does **not** scale the surrounding sky like a wall,
  project cloud art or supply automatic animation.
- The engine samples the distant sky environment. The existing optional finite
  procedural cloud overlay provides separate wind and translation parallax.

Leave the user's sealed geometry and sky faces alone. No map rebuild is needed
for console comparisons; a worldspawn source change needs a compile later.

## Confirmed renderer bug: cached legacy faces in the shared cubemap

When `gl_cubemaps` is enabled and six legacy `env/` faces are used, those images
upload into `TEXNUM_CUBEMAP_DEFAULT`. Selecting another environment overwrites the
shared pixels. Previously, revisiting cached images returned their records but
did not restore their pixels, so sunny → stormy → sunny could remain stormy.

The cached-image branch now reloads/reuploads only explicit IT_SKY requests with
both IF_CUBEMAP and IF_TURBULENT, which is the legacy-side upload path used by
R_SetSky. It does not reload ordinary walls/models/pics or touch the per-frame
sky drawing path. A temporary image record preserves cached metadata and avoids
changing texture ownership. Missing/non-square reloads fail rather than reusing
wrong image data. Packed standalone cubemaps and the legacy 2D path retain their
existing ownership/lookup behavior. No gameplay/prediction/server changes.

This is a demonstrated code bug, not proof of every local setting. If switching
still fails on the updated build, inspect the local source/receipt hashes and
renderer path before blaming the map or changing colors again.

## Pixelation and dots: new opt-in v2, existing v1 preserved

The original five-color source is magnified over a hemisphere; nearest sampling
and large hard color regions expose stair steps. Larger output dimensions alone
cannot restore absent artwork detail. The old ordered horizon fade deliberately
selected source colors per pixel; those selections produced unwanted stippling.
That was a poor fit for this preview and is not a map lighting/leak symptom.

`--smooth` now selects `cloud-dome-smooth-v2`:

- bilinear sampling within the source image;
- a continuous RGB blend into its existing horizon color, no Bayer/dotted fade;
- optional 512x512 face output for finer sampling;
- sky-only `gl_bilerp_skies 1` in explicit v2 preview configs; wall/model filtering
  and normal launch defaults stay unchanged.

**V2 adds intermediate colors** between source colors. It is not advertised as
palette-preserving like v1. The original PNG is unchanged, the direction function
still matches at cube edges/corners, and v1 receipts regenerate identically.
V2 softens edges; it does not turn a flat five-color painting into detailed cloud
art. If the composition still looks like camouflage, revise the source gradient/
cloud structure deliberately after reliable variant switching, not by calling
this a completed artistic solution or silently changing the whole game's palette.

## After the next approved fix merge: exact local retry

Do not rerun the old v1 importer or overwrite accepted source art. No new Material
Maker exports or TrenchBroom geometry edits are required for this correction.
In the normal Windows build prompt, after approved merge, close the game:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Each import below is one line:

```bat
python tools\import_sky_dome.py "C:\game projects\heathen-art\skies\sky_sunny_clouds_v1.png" --name heathen_sunny_v2 --size 512 --smooth --source-note "Own Material Maker sunny cloud art; smooth sky-only projection"
python tools\import_sky_dome.py "C:\game projects\heathen-art\skies\sky_stormy_clouds_v1.png" --name heathen_stormy_v2 --size 512 --smooth --source-note "Own Material Maker stormy cloud art; smooth sky-only projection"
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sky-fix-v2
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-test.cmd"
```

Both v1 and v2 registrations may coexist; four registered domes is expected if
v1 remains. Registry validation regenerates every face from retained local PNG
bytes/mode before staging. Existing runtimes/PNGs/graphs/map are not overwritten.

In the game console, compare these individually:

```text
exec heathen-sky-sunny-v2.cfg
exec heathen-sky-stormy-v2.cfg
exec heathen-sky-sunny-v2.cfg
```

Expected: blue/day → dark charcoal/violet → blue/day, not merely different echo
text. The dotted horizon selection is absent from v2 exports. Background clouds
remain static during this comparison. Do not persist worldspawn yet if selection
or appearance is wrong. No guest or repeated placement diagnostics are needed.

## Enable the existing motion/parallax preview explicitly

Once the selected sunny background is confirmed, enter these commands **in order**
in the game console:

```text
gl_shaders 1
gl_cubemaps 1
vid_restart
exec heathen-sky-sunny-v2.cfg
gl_heathen_clouds 0.3
gl_heathen_cloudspeed 1
gl_heathen_cloudheight 2048
```

`vid_restart` applies the renderer path and may restore the map's default sky;
the following sunny config selects the intended environment again. That config
disables the overlay for comparison, so the cloud opacity command must come
**after it**. These are explicit preview settings, not normal launch defaults.

Stand still: the overlay should drift. Freeze wind with
`gl_heathen_cloudspeed 0`, then strafe: finite-layer shapes should shift relative
to the infinite background. Restore speed 1 or use `gl_heathen_clouds 0` to remove
the overlay. Camera above world Z 2048/4096 may be above a layer; heights are world
planes, not offsets from the player. Legacy rendering without shader cubemaps
has a static fallback. Actual appearance/cost still needs visual evaluation.

**The authored background features do not move in this implementation.** The
moving layer is procedural, not extracted from the user's PNG. If that is not the
intended result, it is a remaining art/renderer task, not finished animation. Whole
sky rotation is not a substitute for translation parallax.

After the sunny appearance/motion choice is actually accepted, set worldspawn
`sky` to `heathen_sunny_v2`, rotation 0, using the existing sealed sky brushes;
save/compile/stage normally. Only then continue to the brown-earth texture set
and small exterior blockout. Do not reinterpret "no seams" as blanket acceptance.

## Verification for this correction

- **247 tests run: 246 pass, one optional Blender API skip**, full suite with
  `HEATHEN_SANITIZE=1`.
- Standard SDL and alternate UI-disabled / variable-FPS / new-game-API builds
  pass. The fresh sandbox's optional media/zlib dependencies remain disabled as
  documented previously; no dependency/build-option changes are committed.
- A compiled ASan/UBSan harness runs the production sky-side reload helper across
  alternating sunny/stormy selections, checks six restored face values, metadata
  preservation, pixel cleanup and load/non-square failures. Source checks tie it
  to the production cached-image branch; it is not a real GPU/context test.
- New smooth-mode tests check direction-shared cube edge equality, a uniform
  azimuth-independent horizon blend (no Bayer dots), receipts/regeneration and
  continued v1 compatibility. Both supplied real PNGs were also successfully
  exported/validated at 512-face smooth v2 with different source hashes/colors.
- No generated art/binaries are committed. No authored PNG, world geometry,
  gameplay/prediction, normal launch config or source palette is modified.
- Real Windows switching, smoother appearance and optional overlay acceptance
  remain pending. Shader source was unchanged; external glslang was not rerun.
