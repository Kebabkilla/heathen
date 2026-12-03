# Read-only diagnosis after the second sky audition

The user reports consistent reverse-looking selection: sunny config shows dark
clouds, stormy config shows blue clouds, and the next sunny resembles the first.
Do not assert that the last cache fix solved the local result. The screenshots
show actual changed colors, but cannot establish source file naming or GPU state.
The user likes the cloud/parallax effect, finds wind barely visible, and wants
visibly distinct layers sliding at different rates in a Quake-1-like presentation.
This is direction for further work, **not final sky acceptance**.

The user also mentions an error during renderer restart. No specific error text
is legible in the provided images. Ask for the actual text, not another full
rebuild/guest test. `vid_restart` intentionally restarts the renderer and may
restore worldspawn's old environment; this is expected by itself, not evidence
of a crash. The observed old sky after restart does not prove importer corruption.

## Do not repeat the authoring/import/switching loop

Before another renderer change, use `tools/audit_sky_variants.py`. This diagnostic:

- Reads retained source bytes and identifies the two original user-supplied PNGs
  by known SHA256 fingerprints, rather than trusting their filenames/receipts.
- Reports unknown images without guessing identity from brightness.
- Checks receipt mode/hash, six imported and staged face hashes/bytes, staged
  selection configs and staged executable vs current `build/q2pro.exe`.
- Does not import/relabel/re-export anything, touch map geometry, change config,
  start/restart the game, upload files or write bytecode caches.
- Does not claim to prove what the live renderer displays. Matching files with
  wrong live colors means continue investigating loading/renderer behavior.

The script uses the existing PNG decoder in the normal checkout. It can be
saved externally and run **without a merge, pull, Ninja build or new runtime**.

### Exact Windows steps

1. Download [audit_sky_variants.py](https://github.com/Kebabkilla/heathen/blob/arena/bc4e53d6-heathen/tools/audit_sky_variants.py)
   with GitHub's **Download raw file**. Save as:

   ```text
   C:\game projects\heathen-art\tools\audit_sky_variants.py
   ```

2. In the normal Windows build Command Prompt, paste as one line:

   ```bat
   python "C:\game projects\heathen-art\tools\audit_sky_variants.py" --root "C:\game projects\heathen" --runtime build-runtime-sky-fix-v2
   ```

   If the running game came from a different staged folder, use that actual
   folder name for `--runtime`. Do not stage a new folder just for this audit.

3. Paste its console output into the conversation. It prints relative slot/file
   names, hashes and color ranges, not the user's private art paths. No image,
   geometry or texture upload is needed.

Interpretation:

- `SOURCE LABEL REVERSED`: the retained registered slot contains the other known
  supplied original, even if all receipt/runtime checks match. Plan a new named
  correct import from visually identified PNGs, preserving old assets.
- `runtime face differs`, `runtime receipt differs` or executable `DIFFERS`:
  the compared staged snapshot is not the current import/build. Check the actual
  launched folder before overwriting/rebuilding anything.
- Both slots report their expected art and matching files/configs/executable:
  do not blame or recolor the source; investigate runtime renderer selection.
- Unknown source or missing file: inspect that explicit condition first, not an
  automatic relabel/delete action.

## Motion direction and reversible existing controls

The fact that the user sees the overlay/parallax establishes that some active
shader/cubemap cloud path works in that session. Do not ask them to repeat
`vid_restart` solely to enable a path they already demonstrated.

On the running overlay, `gl_heathen_cloudspeed 3` temporarily increases wind.
`gl_heathen_cloudheight 768` lowers the two world-height planes to 768/1536,
which can increase translation parallax at low map elevations. The controls are
bounded and can be restored to speed 1 / height 2048. They are preview choices,
not accepted defaults or proof of final art. If the camera is above a plane it
will not appear; these are world heights, not relative offsets.

Current shader layers use different rates/heights but combine into the same
brightness treatment over a static authored background. That is not equivalent
to visibly distinct independently moving authored cloud layers. Keep the liked
prototype while developing that visual distinction; do not sell whole-sky rotation
as camera parallax or claim the painted PNG features already move.

Resolve the label/runtime issue first, then continue the stronger layered sky
presentation. Brown-earth ground and exterior mapping remain next. Do not expand
character work, change its chest, edit map geometry or infer sky acceptance.

## Stronger moving-cloud shader revision

The user confirmed that strength 1 was still barely visible. Higher values do
not help because the renderer clamps strength to [0,1]. The previous tint was
only `sky * 0.8 + 0.18`, with both masks averaged before a single blend.

The revised `write_heathen_clouds` composites far then near independently:
blue-grey far (`sky * 0.25 + (0.38,0.42,0.48)`) and brighter near
(`sky * 0.15 + (0.72,0.74,0.76)`). At full strength and mask, each layer reaches
its own tint; near occludes far. Tints remain bounded and keep some background
influence. Strength zero and clear masks preserve the background exactly.
World-plane heights, drift rates, source art, horizon fade and opt-in default
remain unchanged. This does not animate the painted background.

Requires a newly built executable; existing Windows runtime cannot gain the
change through a console command. Keep `set gl_heathen_clouds 1` in the user's
local day config for the first audition of the new build; the earlier 0.4
setting still attenuates the effect. No new art import is needed. Distinctness
and appearance still require GPU/user evaluation, not just numerical tests.

Verification: 252 tests, 251 pass and one optional Blender skip with
HEATHEN_SANITIZE=1; full client/server/game Ninja build using locally compiled
SDL2 succeeds. Shader harness generates desktop GLSL 130/140 and ES 300; no
external GLSL validator or live GPU was available. Numeric/source-bound tests
cover separate layer compositing, bounded output, disabled/clear identity,
full-mask opacity and improved contrast on the representative blue background.

### Confirmed Windows audit and minimal update

The user's image-136 audit identifies `heathen_sunny_v2` as the supplied stormy
PNG and `heathen_stormy_v2` as the supplied sunny PNG. Both imported/staged face
sets and configs match; the executable matches the build. This establishes
reversed local source registration, not an additional renderer selection bug.
Preserve both registrations. The user's local `heathen-sky-local-day.cfg`
intentionally selects `heathen_stormy_v2` for the verified blue artwork, and
`launch-advanced-sky.cmd` applies it through `cl_beginmapcmd` after map entry.
These two files were created locally by the user, not by the staging tool.

After the PR is approved and merged, close the game and run in the usual
Windows build Command Prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
```

Only if the build succeeded, replace the existing preview executable:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
notepad "build-runtime-sky-fix-v2\mygame\heathen-sky-local-day.cfg"
```

Ensure the config contains `set gl_heathen_clouds 1`, save, then launch:

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

No Ninja reconfiguration, texture import, stage_runtime invocation or
`vid_restart` is needed. This is an intentional in-place executable-only local
preview update; the runtime's original manifest executable hash will therefore
be stale, while its asset hashes remain useful. Do not treat that manifest as a
fresh staged-build receipt. These commands assume the user's normal checkout
tracks main after merge; they do not switch branches or discard local changes.
