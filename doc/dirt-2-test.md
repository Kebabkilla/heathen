# dirt_2 import and accepted 0.75 ground preset

## User decisions and source inspection

The user reports the ground preview is working well and **scale 0.75 is very
good**, then requests automatic startup and a comparison with their new
`dirt_2.png`. Keep the existing `earth_base_v1`; own-photo experiments are deferred
until this comparison. No sky, character, crate or collision changes here.

The supplied `dirt_2.png` is **64x64, opaque**, with 328 distinct RGB colors.
Do not silently upscale it to 128 or claim it has more pixels than earth v1.
It looks lower-contrast/more finely varied than the first earth sample, which
is promising for less camouflage-like soil. It may also look softer after
blending; the user subsequently accepted its in-game appearance (see acceptance below).

Source SHA-256:

```text
6052d2b97007a7a5d433c5a77701bb4193d2b4e811b576d1eabcd2a8f325c4df
```

Read-only diagnostic means (absolute RGB channel differences, 0..255):

| Measurement | Horizontal | Vertical |
| --- | ---: | ---: |
| Interior neighbors | 4.03 | 3.91 |
| Wrap edge | 4.35 | 4.02 |

Maximum wrap-edge channel jump is 18 on both axes. These are comparable to the
internal grain, not a certificate of invisible tiling or finished art. The
existing `audit_ground.py` intentionally requires 128px exports and is not used
to resize this 64px source. Dimensions/edge statistics here were measured at
native size. The PNG was imported in the agent workspace using the existing
verified 64px WAL/TGA workflow; generated assets remain ignored/uncommitted and
do not magically appear in the user's Windows checkout.

## Default behavior

The generic renderer still starts with ground rendering off and an empty name
list. **Isolated Heathen host/join launchers** load the shared client config,
which now executes `heathen-ground-preview.cfg` automatically. That preset sets:

```text
set gl_heathen_groundtexture "imported/earth_base_v1 imported/dirt_2"
set gl_heathen_groundscale 0.75
set gl_heathen_groundmacro 0.12
set gl_heathen_ground 1
```

The selector now supports a whitespace-separated list of **exact material names**.
A single name still works. No prefixes, wildcards, extensions or arbitrary
same-colored textures match. Either named texture can be present or absent
without affecting the other. The prior upward/static/opaque/GLSL-only gate
remains unchanged. This changes the startup preset, not the user's map material
assignment. Bricks, wood, meshes, sky, props and collision stay untouched.

The shader's world reference remains 128 units: scale .75 gives a 96-unit tile
period before stochastic blending, for either input resolution. `dirt_2` has
64 native pixels over that reference period, whereas earth v1 has 128. Comparing
at the same world scale is useful, but does not promise identical texel density.
The accepted .75 is now also the numeric cvar default/nonfinite fallback; generic
rendering remains off unless enabled explicitly or by the isolated config.

## Windows: import the new source without replacing earth v1

1. Save the supplied/new exported PNG here, preserving its native size:

   ```text
   C:\game projects\heathen-art\textures\earth\dirt_2.png
   ```

   Keep its editable source too. No source repaint, second quantization, forced
   128px upscale, palette replacement or photo import is required.
2. In the usual x64 Native Tools Command Prompt, update the current checkout
   and build the new selector/config changes:

   ```bat
   cd /d "C:\game projects\heathen"
   git pull --ff-only
   ninja -C build
   ```

   Stop on failure. This follow-up is pushed on the session branch in PR #28;
   if working from main instead, it requires that PR's approval/merge first.
3. Import locally:

   ```bat
   python tools\import_texture.py "C:\game projects\heathen-art\textures\earth\dirt_2.png" --name dirt_2 --size 64 --source-note "Original user-authored dirt_2 texture; editable source retained locally"
   ```

   Expected material: **`imported/dirt_2`**. If it says an import already exists,
   do not delete files or add `--replace` without verifying what was imported.
4. Save a backup of `tpp_sandbox` in TrenchBroom. Reload textures or restart the
   editor. Select a floor top face on a separate comparison patch and apply
   **`imported/dirt_2`**. Retain some `imported/earth_base_v1` nearby.
   The editor can show a grayscale WAL while the game uses the colored TGA.
5. With ground rendering enabled, the shader controls world scale/phase for
   both materials, ignoring individual face UV transforms. For a useful ordinary
   fallback comparison, set editor dirt_2 face scale **1.5 / 1.5** (64px * 1.5 =
   96 units) and earth v1 face scale **0.75 / 0.75** (128px * .75 = 96 units).
   Keep rotation/offset 0. These editor values are only for matching the fallback
   physical period; do not change the shader's accepted .75 setting.
6. Save the map. Fully quit the game and compile daylight:

   ```bat
   python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox --daylight
   ```

   **Continue only after SUCCESS.** Never copy a stale BSP after a compile error.

## Update the existing runtime, preserving local config

After successful engine build/import/map compile, with the game closed, run each
copy separately and stop on any error:

```bat
copy /Y "build\q2pro.exe" "build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "mygame\heathen-ground-preview.cfg" "build-runtime-sky-fix-v2\mygame\heathen-ground-preview.cfg"
if not exist "build-runtime-sky-fix-v2\mygame\textures\imported" mkdir "build-runtime-sky-fix-v2\mygame\textures\imported"
copy /Y "mygame\textures\imported\dirt_2.wal" "build-runtime-sky-fix-v2\mygame\textures\imported\dirt_2.wal"
copy /Y "mygame\textures\imported\dirt_2.tga" "build-runtime-sky-fix-v2\mygame\textures\imported\dirt_2.tga"
copy /Y "build-maps\tpp_sandbox\tpp_sandbox.bsp" "build-runtime-sky-fix-v2\mygame\maps\tpp_sandbox.bsp"
```

Do not overwrite the existing runtime host config, map selection, sky launcher,
saves or entire shared client config just to enable startup. Instead open:

```text
C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\heathen-client-test.cfg
```

Add this once, immediately after the `set gl_texturemode` line, and save:

```text
exec heathen-ground-preview.cfg
```

Fresh staging already includes this line. For the existing runtime, this one
edit preserves local controls/preferences and means the preset runs on every
host/join launch through the shared config. Do not put the ground exec in the
sky config or change `g_protocol_extensions 1`.

Launch:

```bat
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Use the freshly spawned map, not an old save. Both dirt materials get the effect
without a console exec. Compare lighting/shadow readability, grain, blur,
repetition, motion shimmer and frame rate. This explicit runtime update leaves
its old manifest stale; future normal staging validates imports automatically.

## Controls and rollback

```text
gl_heathen_ground 0
```

Temporarily disables the effect, restoring authored face UVs for all materials.
Use `gl_heathen_ground 1` to restore it. To select only the new material:

```text
gl_heathen_groundtexture "imported/dirt_2"
```

Restore both with:

```text
gl_heathen_groundtexture "imported/earth_base_v1 imported/dirt_2"
```

For a persistent opt-out in an existing isolated runtime, comment/remove its
`exec heathen-ground-preview.cfg` line, then set `gl_heathen_ground 0` or restart.
Do not modify earth v1 to undo dirt_2. Reapply the old material and compile the
map again if you want to revert the face assignment itself.

## Verification boundaries

Tests execute the production list matcher/gate with single and multiple names,
whitespace, empty/prefix/wildcard/extension rejection, preserved surface/backend
exclusions, accepted .75 nonfinite fallback, config default execution from both
isolated launch paths, and staging inclusion. Existing shader generation/link,
continuity/rotation/mip-gradient and import tests remain in place. The PNG was
inspected/imported locally without changing its source bytes. No generated asset
is committed. Windows runtime appearance is now accepted as recorded below;
no new editor-specific, remote co-op, frame-rate or motion-shimmer result is
inferred solely from screenshots.


## Windows visual acceptance

The user confirms `dirt_2` looks much better with the anti-repetition effect on
and likes the texture a lot (screenshots 180–181). Together with the earlier
explicit scale-.75 acceptance, this establishes the selected ground look:
`imported/dirt_2`, ground rendering enabled, scale **0.75**, existing preset macro
strength **0.12** unchanged. Preserve the native 64px source and current settings;
do not retune, replace with a photo or regenerate it without a new request.
The previous earth_base_v1 remains available rather than being overwritten.

The default-startup path is implemented/tested, but these images alone do not
establish a separate restart test or quantitative performance/motion acceptance.
Crate art, character, sky and collision remain unchanged. Angled static-prop
collision is the next previously identified technical milestone before detailed
exterior prop placement, separate from this accepted ground appearance.
