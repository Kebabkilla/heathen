# Static sword import/preview milestone

## Implemented scope

- `tools/blender_export_sword.py`: run in Blender with selected static meshes;
  temporary evaluated triangles, world positions x8, flat transformed normals,
  active per-corner UVs, mirrored-transform winding correction. Writes JSON
  beside a saved blend without changing scene geometry or overwriting an export.
- `tools/static_model.py`: standard-library JSON/PNG validation, one static MD2
  frame and opaque TGA, correct renderer winding, atlas vertical orientation,
  position quantization and nearest normal index from the bundled engine table.
  Limits are deliberately narrow: 1–512 triangles, <=96-unit extents, nonzero
  thickness, coordinates within +/-128, normalized normals, UVs within 0–1,
  nondegenerate faces, 128/256-square opaque RGB/RGBA 8-bit input PNG.
- Local registration only under ignored `mygame/models/imported/sword_pilot`.
  Original mesh/PNG inputs and author/license notes are retained in the local
  receipt. Registration refuses existing targets; backup outside the repository
  before replacing a revision. No download or overwrite of player/weapon assets.
- Staging independently validates hashes, regenerates/compares MD2/TGA, and
  copies ONLY those two validated outputs to `models/heathen_sword/`. Source art
  is not staged; provenance appears in `manifest.json`. Invalid imports fail
  before exposing any runtime. Without an import, generate an original plain
  cuboid fallback so art is not a development prerequisite.
- `src/game/g_sword.c`: fixed-path, non-solid, non-damageable static prop. Placement
  is 64 units forward, with the grip at eye height. A point MASK_SOLID trace
  checks its path, not the full mesh extents. Only one per requester; failed
  blocked placement preserves the previous preview. No attack/pickup/AI code.
- Default-off unarchived host `g_swordpreview`; strict `cmd swordpreview [clear]`
  arguments, connected/living/normal-move guards and no arbitrary model paths.
  Placement reuses the existing diagnostic cooldown/busy check, so wait for a
  swing and its cooldown before placement; it does not lock player movement.
  Clear works gate-off and does not consume an attack. Disconnect removes only
  that player's preview (also when the gate is off). Map reset removes it.
- FGD comments document runtime-only status, no new map-spawnable entity/key.
  No new save callback, serialized attack field, network service or client pose
  integration. Ordinary replicated entities carry preview placement.

This is real **static model integration**, not an equipped sword. Player damage,
guard rules, attack samples/reach and stock weapon code are unchanged.

## Optional fallback smoke check (no modeling required)

Use the usual `git pull --ff-only && ninja -C build` from the Windows build prompt.
Close old games, then stage fresh snapshots:

```bat
cd /d "C:\game projects\heathen"
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sword-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sword-guest
start "" "C:\game projects\heathen\build-runtime-sword-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-sword-guest\launch-join.cmd"
```

Stop if a build/stage command fails. If these snapshot names exist, choose a new
suffix; don't overwrite an old runtime. Use an already successfully compiled
map; no map edit is required.

Host console: `set g_swordpreview 1`. Either player: `cmd swordpreview` while alive
and facing open space on an open floor. Expect an upright grey sword (fallback)
or the registered textured sword (custom), visible to both clients in the same
visible map area. You can walk through it. Inspect both sides; repositioning
should replace only your own preview. `cmd swordpreview clear` removes yours;
disconnect should leave the other player's preview intact. Host
`set g_swordpreview 0` disables creation, not explicit clear.

Old snapshots do not have these generated assets. Use freshly staged runtimes,
not just a copied DLL. No request to complete this visual check or the Blender
lesson before unrelated game development continues.

## Verification status

Python regressions check binary header/offset/index layout, decoded positions,
UV orientation, normal indices, atlas limits, malformed/nonfinite geometry,
provenance/source/output tampering, symlink rejection, atomic registration,
exact staging, fallback reproducibility and source preservation. Both a converted
fixture and the original fallback also pass the extracted actual renderer
`MOD_ValidateMD2` C validator (not just a Python interpretation of its layout).

A compiled actual-C harness checks command gates/arguments, finite positions,
life/spectator/intermission/busy guards, failed-placement cooldown, one per player,
clear with gate off, non-solidity, absence of damage, preservation of other props
and actual ClientDisconnect cleanup. Existing melee/guard/prediction regressions
remain enabled.

`test_blender_sword_export.py` is an **optional** actual-Blender API smoke test:
create four cubes, apply transforms/join/unwrap, save source, export JSON and
convert a saved PNG. Blender is not a game/test-suite dependency. A sandbox
attempt using Blender's 4.3 Python package could not import the API because
Blender runtime system libraries (starting with libXrender) are missing. This is
not a passed Blender test and does not establish 5.3 support. The normal suite
skips it when Blender is unavailable. No exporter add-on is installed/required.

Live Windows mesh/texture rendering and the reported Blender 5.3 UI/export are
not accepted yet. Existing basic Windows front/rear dummy guard and unguarded
melee remain accepted and do not need repetition.

Verification for this milestone: **127 tests run, 126 passed, 1 optional Blender
test skipped**. `ninja -C build` and `ninja -C build-camera-no-ui` pass. Preview/
command/disconnect, existing dummy disconnect and the actual renderer validator
harnesses pass ASan+UBSan. No new Windows/Blender acceptance is claimed.

## Follow-up: select and hold the imported sword

The separate [equipment milestone](sword-equipment.md) now adds per-player menu
selection, a temporary right-hand attachment and primary-attack timed training
swings. This extends the static import/preview path without replacing its assets
or requiring a new export. The user reports their sword imported in-game; live
held-weapon fit and new primary routing still need their own focused check.
This is not final skeletal hand animation, mesh-driven damage or a first-person
viewmodel. Existing standalone previews remain available.
