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
