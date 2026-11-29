# Build your own TrenchBroom test map

The user already has working TrenchBroom 2026.2, ericw-tools and standalone game
runtimes. No installation is needed. This authoring workflow lets you experiment
while engine work continues without editing the verified `tpp_test.map`.

## Keep the source separate

1. Open `C:\game projects\heathen\mygame\maps\tpp_test.map` in TrenchBroom.
2. **File > Save As**:

   ```text
   C:\game projects\heathen\mygame\maps\tpp_sandbox.map
   ```

3. Check the editor title now names `tpp_sandbox.map` before changing brushes.
   Keep the baseline `tpp_test.map`, its existing runtime folders and receipts.
4. Retain Quake 2 / standard Quake2 map format, `mygame` enabled under Mods, and
   the project's `game.fgd`. Existing original `heathen/blockout` texture is enough.
   If textures/definitions aren't visible, see `trenchbroom.md` and
   `map-compilation.md`; don't install retail PAKs or another game's assets.

The coding agent won't create/overwrite this sandbox source. Save frequently;
Git pull doesn't preserve unsaved editor buffers. The new map is local until
you choose to track it. Before committing editor metadata, make `_tb_def`/mod
paths portable rather than committing machine-specific absolute paths. If Git
reports a conflict, stop rather than resetting/discarding map edits.

## Useful first layout

Start by preserving the existing sealed outer floor, ceiling and walls; move/add
interior obstacles first. A small functional blockout is more useful now than
final art:

- An open spawn area, with one `info_player_start` and three `info_player_coop`.
  Keep all four inside air, separated by at least 64 units, and leave
  `targetname` empty for the default spawn group. Check the FGD bounding boxes
  do not intersect walls/ceiling. Above a floor at Z=0, origin Z=32 leaves a
  little initial drop; do not bury the spawn at floor height.
- A column, L-shaped corner and doorway for shoulder-camera/eye-ray checks.
- A small staircase: 8- or 16-unit risers and generous tread depth. This tests
  existing movement, not a promised new traversal system.
- A ramp and a few platforms at different heights for jump/landing checks.
- A short **40-unit-clear-height** tunnel between open areas, with enough width
  for the player. Existing standing hull height is 56, crouched is 28; this is
  a useful first crouch-clearance fixture. Keep both tunnel entrances open to
  the room, but the entire level sealed against the outside void.
- Existing `light` entities inside the room, not inside solid brushes. Add a
  light to new enclosed corridors; the diagnostic runtime has no final sky/art.

Use an 8/16-unit grid for structural blockout. Don't make paper-thin outer walls,
cut holes into the outside void, or place spawns overlapping each other. When
expanding beyond the starting shell, seal the connected new area before compiling.

For now use only supported `worldspawn`, player-start/co-op-start and `light`
entities. Don't assume monsters, weapons, doors or triggers are standalone-ready
because upstream engine code exists; their original assets and exposed FGD setup
have not been prepared. No new entity code/FGD entries are added by this update.

## Compile the saved sandbox

Once the scripts in this update are pulled, save the map, then use a command
prompt in the checkout root:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only
python tools\build_test_map.py --tools "C:\game projects\ericw-tools" --map tpp_sandbox
```

`--map` is a basename, **without** `.map`, spaces or directories. It accepts a
lowercase leading letter, lowercase letters/digits/underscores, at most 32
characters; Windows reserved device names are rejected. If you choose another
basename, use that same name in every compile/stage command.

The builder reads `mygame\maps\tpp_sandbox.map`, compiles a copy, and writes:

```text
build-maps\tpp_sandbox\tpp_sandbox.bsp
build-maps\tpp_sandbox\build-success.json
build-maps\tpp_sandbox\qbsp.log
build-maps\tpp_sandbox\vis.log
build-maps\tpp_sandbox\light.log
```

It runs the same verified `-q2bsp -leaktest` pipeline, stops on failure and only
publishes a success receipt after all stages succeed. The source file is never
rewritten. A failed sandbox build does not invalidate `tpp_test`'s receipt.
If QBSP reports a leak, stop, read the sandbox's `qbsp.log`, and load its leak
point file in TrenchBroom if one was generated. Don't stage a partial BSP after
failed QBSP/VIS/LIGHT. Send the exact error/log if needed; do not disable leak tests.

## Stage and launch

Quit old test games to free local server port 27910. No engine rebuild or Meson
reconfiguration is needed if your build already contains the working eye-ray
feature; this update changes only Python tooling/tests/docs. No new tools or
libraries are needed.

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sandbox-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-sandbox-guest
```

For a small original texture set and the missing-stair-texture checklist, see
[Starter textures](starter-textures.md). Generate/reload the new materials in
TrenchBroom, apply them to faces, then save and recompile before staging.

Each staged runtime contains only the selected BSP. The staged host config loads
`tpp_sandbox`; the tracked `mygame\heathen-test.cfg` remains unchanged. The guest
remains join-only. The manifest records the selected map and staged file hashes.
Only original generated assets (including the starter WAL set) are staged;
additional arbitrary textures/models aren't copied. To register your own PNG
material as a WAL/color-TGA pair, follow [Custom texture imports](custom-textures.md).

Start host, wait for the room, then guest:

```bat
start "" "C:\game projects\heathen\build-runtime-sandbox-host\launch-test.cmd"
```

```bat
start "" "C:\game projects\heathen\build-runtime-sandbox-guest\launch-join.cmd"
```

For a solo look, just launch the host. For co-op use the same saved/compiled map
on both staged copies; they already get identical BSP bytes from the compiler
output. Don't manually mix older BSPs/configs into these folders. Check host
`status` lists `tpp_sandbox` and both players when testing co-op. Optional
`cl_aimdebug 1` can test your corners/column without firing anything.

After another edit, save, recompile and stage new names such as
`build-runtime-sandbox-host-02` / `build-runtime-sandbox-guest-02`. Existing
snapshots/config preferences are never overwritten, and a source/BSP changed
since its receipt is rejected. Remember both launch paths must use the new names.
A same-map transition in this runtime is `gamemap tpp_sandbox`, not `tpp_test`:
the baseline map is not included in a sandbox-only snapshot.

## Scope and validation

Without `--map`, the original build/stage commands still select `tpp_test`.
No C, protocol, prediction, damage, FGD, map source or Meson changes. Tests cover
selected-map build paths and hash receipts, default/sandbox isolation, unsafe
names, missing/stale receipts, exact host command substitution including CRLF,
source/config preservation, manifests and fresh-directory safeguards. Compiler
subprocesses and Windows PE/BSP data are mocked in tests, not real mapping
validation. The user has previously verified the default-map pipeline; a real
sandbox ericw build and Windows launch are this feature's next acceptance test.
