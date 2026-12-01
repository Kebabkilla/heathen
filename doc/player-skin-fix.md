# Black placeholder player: paletted-skin flood-fill fix

## Reproduced cause

The player became solid black after the checker skin was replaced with uniform
palette index 144. It wasn't necessary to alter room lighting to reproduce this:
`IMG_LoadPCX` in `src/refresh/images.c` calls `IMG_FloodFill` for paletted IT_SKIN
images before palette expansion. That function treats the top-left texel's
color as background. A uniform 64x64 gray skin has no differently colored
boundary to propagate, and the fallback fill is index 0 (black).

A regression test extracts the actual renderer flood-fill types/macros/function
and runs it against decoded generated PCX data. The previous uniform skin turns
entirely black. The fixed skin remains byte-identical after that same function.
The user subsequently confirmed “it's working” on Windows and supplied a lit
stair-room screenshot with a visible bright player rather than a black silhouette.
This accepts the black-skin fix in that test. Final character lighting/art,
shadow behavior and separate remote-player checks are not inferred from it;
the player is very bright in the screenshot, not accepted final shading.

## Minimal asset fix

`tools/generate_runtime.py` now emits index 0 at the top-left texel and index 144
at all 4095 other texels. The existing flood-fill implementation explicitly
returns for a top-left index of 0, preserving the gray. The guard is opaque, not
index 255 transparency. It is one black corner texel, not a checker pattern.
The tiny dark texel can contribute near UV corners/mipmaps; this is a placeholder
asset fix, not a final skin/UV design. Normal model lighting stays enabled.

No fullbright/minlight hacks, renderer changes, MD2 geometry/normal changes,
server/game changes, movement, prediction, palette, map source or FGD changes.
No new dependencies. Generated skins/binaries are not committed.

## Windows acceptance

Close old games. Update the checkout:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
```

**No engine build or Meson reconfiguration is required for this asset-generator
fix** if your existing binaries are current. Staging regenerates the skin.
No map compile is required unless you edited the map since its last build.

Run each stage once, then launch these exact new snapshots (not older copies):

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-skinfix-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-skinfix-guest
```

If these names exist, use a new suffix such as -02 consistently in both staging
and launch paths. Do not overwrite old runtimes. Stop on any staging failure.

```bat
start "" "C:\game projects\heathen\build-runtime-skinfix-host\launch-test.cmd"
```

Wait for the host room, then:

```bat
start "" "C:\game projects\heathen\build-runtime-skinfix-guest\launch-join.cmd"
```

Check the local player in the lit stair room and the remote player from both
clients. Expect a normally shaded gray placeholder, not a solid-black silhouette
or checkerboard. Walk through light/shadow, turn, crouch and jump. No attack
bindings are needed. Send a lit-room screenshot; if the model remains black,
send the fresh runtime name and its log rather than compensating with fullbright.

Tests: decoded opacity/palette/guard; real flood-fill old-skin reproduction and
new-skin preservation; existing full regression suite. Linux build success is
not a claim that the new appearance was rendered on Windows.

## Follow-up Windows lighting observation

The user supplied a later shadowed-room screenshot: the player is dark gray in
shadow, contrasting with the near-white figure in strong light. The user reports
the overbright appearance occurs in full light or at a light entity's position.
This demonstrates a response to map lighting in those tests; it is not evidence
of an always-fullbright player. It does not yet identify the cause of the lit
saturation, prove final normals/skin/shading quality, or validate remote shading.

Renderer `src/refresh/mesh.c:setup_color` samples `GL_LightPoint` in its ordinary
lighting branch and clamps the sampled RGB to [0,1]. This is context for a future
controlled lighting test, not proof that this clamp alone explains the screenshot.
No renderer, palette, light intensity or skin changes are made in response to
this observation. Keep the original black-skin flood-fill fix separate from
remaining lighting/art tuning. Actual current cvar values and map light settings
would be needed to diagnose saturation rather than guessing from screenshots.

The next diagnostic is now implemented as the opt-in
[one-shot player lighting report](player-light-debug.md). It reuses the existing
sample and reports skin/settings without changing brightness; the original skin
flood-fill fix and gray art remain unchanged. Capture shadow and bright reports
before choosing a fix. Actual Windows reports are still pending.
