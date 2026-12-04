# Receipt-verified map updates in the existing Windows runtime

The user accepted the authored encounter and requested continued autonomous
work. PR #33 is merged. This follow-up changes **only developer tooling**:
`tools/install_map.py` installs one selected BSP into an existing runtime after
checking its successful build receipt against the current editor source, BSP
hash and compiled crate-hull policy. Fresh staging uses the same validator.

It does not compile, download, regenerate a runtime, copy EXE/DLLs, change a
launcher, alter art/configs or select a startup map. No gameplay, save schema,
character, camera, ground/sky, attack, damage, XP or reward behavior changes.

## Complete Windows workflow

Quit the game. Open the usual **x64 Native Tools Command Prompt**. Run each line
separately and stop on failure:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C "C:\game projects\heathen\build"
python "C:\game projects\heathen\tools\check_exterior_assets.py" --runtime build-runtime-sky-fix-v2
python "C:\game projects\heathen\tools\build_test_map.py" --tools "C:\game projects\ericw-tools" --map tpp_encounter --daylight
```

Expect preflight **READY** and compile **SUCCESS** after QBSP/VIS/LIGHT. Then
validate without changing any files:

```bat
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_encounter --daylight --check
```

Expect `READY (check only; no files changed)`. Install that map only:

```bat
python "C:\game projects\heathen\tools\install_map.py" --runtime build-runtime-sky-fix-v2 --map tpp_encounter --daylight
```

Expect `INSTALLED (verified map only)` or `UNCHANGED` if it already matches.
Copy the current matched engine/game build explicitly; the map installer does
**not** verify that your runtime binaries match the current source/build:

```bat
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Both copies should report `1 file(s) copied`. In the game console:

```text
map tpp_encounter
```

Walk either stair approach into the upper clearing. The accepted one-guard
encounter remains unchanged. This tooling milestone does not require repeating
combat/save/guest acceptance. Return to the quiet exterior or sandbox:

```text
map tpp_exterior
```

```text
map tpp_sandbox
```

The existing launcher/startup/configs and old runtime snapshot manifest remain
untouched. A targeted BSP update is not a refreshed snapshot manifest; use the
installer's local receipt checks for map-build consistency.

## Refusal and recovery behavior

- Invalid map/runtime names, missing runtime directories/markers, linked map or
  runtime paths (including redirects through parents), stale/malformed receipts,
  modified source/BSP and mismatched crate-hull versions/counts/hashes fail
  before a destination write. The installer never creates a missing runtime.
- `--daylight` requires the exact current daylight-v1 receipt. Omit it only
  intentionally for a different map compiled without that lighting preset.
- Build receipts are local consistency records, **not cryptographic signatures
  or proof of trusted compiler provenance**. Logs remain in
  `C:\game projects\heathen\build-maps\tpp_encounter`.
- On stale/missing build data, rerun the full compile command printed above;
  do not edit the JSON hashes or bypass the error with a manual stale BSP copy.
- Installation writes a temporary file beside the destination and atomically
  replaces the one selected BSP. Write/replace failures retain the previous BSP
  and clean up the temporary. If Windows reports a sharing/permission error,
  close the game and retry the install command above; do not delete the old BSP.
- An already matching destination is left byte-for-byte and timestamp unchanged.
  `--check` does not create even a temporary file, including when the destination
  map is not installed yet.
- The tool assumes a trusted local workspace, not an administrator maliciously
  changing directories during installation. Do not edit/rebuild the map in
  parallel with installation. Do not load saves from a different BSP revision;
  choose fresh save slots after changing geometry.

## Verification

Dedicated tests cover map-only isolation (including preservation of binaries,
configs, local textures/skies, launchers, manifests and other BSPs), idempotence,
read-only check, bad names/paths, stale/tampered source/BSP/receipt/hull/light
metadata, missing runtime, symlink redirects, simulated Windows replacement
lock and disk-write failure. Existing fresh-staging/build/hull tests use the
shared validator unchanged. Native/Ninja verification does not claim a live
Windows filesystem or game-play test.

Milestone verification: **320 tests run, 316 passed, four optional tool skips**
(Blender and three real-QBSP checks while that external toolchain was rebuilding).
Sanitizer-enabled native harnesses passed, as did the full engine/game Ninja
build and `git diff --check`. The six new installer tests and existing selected
build/staging/hull-receipt tests passed. No new BSP compile or live Windows
filesystem result is inferred for this tooling-only milestone.
