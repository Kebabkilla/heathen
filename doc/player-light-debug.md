# One-shot player lighting report

## Why this milestone

The user confirmed the local body-turn preview on Windows. Later screenshots
show a gray player in shadow and a near-white player under strong light; the
user also reports whitening at a light entity's position. That is evidence of
lighting response, not a diagnosis of an always-fullbright player. This step
collects comparable values before changing art or renderer behavior.

## Scope

`gl_playerlightdebug 1` arms a one-shot report for the next visible
`players/male/tris.md2` alias model. It automatically returns to 0 when reported.
Default 0, not archived. No map edit, FGD change, server/game change, new assets,
movement change, normal/skin fix, brightness adjustment or extra light query.
The report reuses the model's existing color sample. It does not output every
frame. `gl_playerlightdebug 0` cancels a pending request.

**Selection limitation:** it reports the first visible matching body, which can
be a remote player in co-op. Use a solo host for this check. Linked weapon models,
shadow-only passes and other model paths do not consume the request. It stays
armed if the player model is hidden/not rendered (e.g. first person). It is not
a general MD5/custom-character diagnostic. Stay in third person.

## Update/build and stage

Close the old game. In your Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

No Meson reconfiguration required. Stage the last compiled sandbox with a fresh
runtime name (or new suffix if already used):

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-playerlight-host
```

If staging reports a map/BSP receipt mismatch, stop: save the map, then run:

```bat
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
```

Only after SUCCESS, retry staging. Do not edit/save between compile and stage.
After successful staging, launch the exact new runtime:

```bat
start "" "C:\game projects\heathen\build-runtime-playerlight-host\launch-test.cmd"
```

## Two captures, no lighting changes

1. Use the solo host, no guest. Look level with the player fully visible and
   stand away from walls so camera fading is minimal. If preview was enabled,
   use `cl_bodyturnpreview 0` to simplify the comparison.
2. Stand in the shadow where the player looks gray.
3. Open console and enter:

   ```text
   gl_playerlightdebug 1
   ```

4. Wait for `PLAYER LIGHT DEBUG` output. If it hasn't appeared, close console
   briefly to allow a visible render, then reopen. Screenshot the complete report.
   Label this **SHADOW** when sending it.
5. Move into the bright spot where the player looks white. Keep approximately
   the same horizontal facing, distance from walls and camera settings.
6. Repeat `gl_playerlightdebug 1` and capture **BRIGHT**.
7. Do not change `intensity`, gamma, modulation, dynamic-light settings, model
   normals, map lights or fullbright between captures. We want one controlled
   position comparison, not compensating settings that mask the cause.

No assignment-success message is expected when setting the cvar. The diagnostic
prints its own report once a matching body is rendered. After a successful
capture the cvar is 0 again, so rearm it for the second location.

## Reading the report

- **model/origin/yaw/flags** identifies the body selected. This is its render
  origin, not the camera position. Flags can expose a special lighting mode.
- **sample RGB** is the existing `GL_LightPoint` result before mesh minlight,
  glow and clamp. It already includes the renderer's world/lightgrid sampling,
  color adjustment and dynamic/double-light behavior. It is **not** raw BSP
  lightmap bytes and doesn't distinguish a failed-world-sample fallback.
- A special render-flags branch reports sample unavailable rather than printing
  an older body's sample. `gl_fullbright` can also affect GL_LightPoint itself;
  the current setting is included separately.
- **base RGB** is mesh setup's final base lighting color, before directional
  normal/dot shading, texture intensity, skin texels, blending, fog/display etc.
  Values reaching 1 show base clamping; they don't alone prove final pixels white.
- **skin source/upload dimensions** identifies the selected first mesh skin,
  not a GPU texture readback or measured texture RGB.
- **modulation/fullbright/doublelight/intensity/gamma/shader path** provides
  context. Settings are reported, never changed (except consuming this debug cvar).
  Upload-time texture processing may reflect settings from when assets were
  loaded, not a later cvar edit. Do not tune during this experiment.

## Source findings, not yet an accepted fix

1. Our skin is opaque grayscale index 144 except for the black flood-fill guard.
2. At capture time the asset generator wrote MD2 normal index 5 for every
   vertex in every frame. The [hard-edge normal correction](placeholder-normals.md)
   now replaces that defect with face-specific normals; the user confirmed correct
   face shading on Windows. Bright-light saturation remains visible.
3. `src/refresh/texture.c` registers `intensity` default 2. In the nonshader
   path its intensity table maps 144 * 2 to 255 (clamped); gamma/hardware path
   conditions also matter. Shader paths instead apply intensity during drawing
   (`src/refresh/shader.c`, GLS_INTENSITY_ENABLE). Thus preserving source PNG/PCX
   colors does not guarantee the same values reach the screen.
4. `setup_color` clamps ordinary sampled base RGB, and `shadedot` can further
   amplify the result according to normals. A uniformly normaled, uniformly
   colored placeholder can therefore lose visible surface differentiation.

The user supplied bright/shadow reports. The [capture analysis and asset-level
normal correction](placeholder-normals.md) records their values and explains
the next isolated test. Neither base sample was clamped; no global renderer
change is warranted from those samples.
No global lighting defaults are changed and no exact cause is claimed from the
screenshots alone. Map property `'1'`, sky seams and sky illumination remain
separate issues; this diagnostic does not fix them.

## Verification

Extracted actual setup/report C runs with mocked light sampling, skin selection,
console and renderer context: debug on/off base colors byte-identical, no extra
queries, pre-clamp capture, special-branch invalidation, first-body matching,
weapon/shadow/path exclusion, one-shot rearming/consumption and minlight/glow/
alpha preservation. Scope checks cover default-off unsaved registration and
capture order after dot-shading setup. Real Windows bright/shadow reports
were received; the one-shot diagnostic is accepted for this local test.
