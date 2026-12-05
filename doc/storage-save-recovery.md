# Camp storage: explicit load must restore the saved world

**Current status:** PR #36 is merged. The original `camp_storage_v1` had zero
stored draughts; a later `camp_storage_probe_01` had one, and the user confirmed
its load/retrieval check worked. The exact original zero-count cause remains
unknown. The open-PR and pending-verification text below is retained as a
historical account, not current status; do not grant replacement items.

## Report and reproduced failure path

The user reports that deposit/retrieval worked, but after saving and loading the
chest and carried draughts were zero (screenshots 191–193). PR #36 is **not
accepted or merged** on the strength of the earlier field-codec tests.

A full native engine/game test restores the saved count with default settings.
A separate real-engine reproduction with `sv_noreload 1` saved a chest count of
one, then silently skipped `ReadLevel` during an explicit `load`. `ReadGame`
restored the player, but map initialization left the chest at its fresh zero.
Restarting with the same flag can repeat the bypass. This reproduces the type
of reset reported; **the user's actual Windows setting/save contents have not
yet been established**, so it is not proof of their exact cause.

Earlier storage tests exercised field serialization, not the entire engine load
policy. The new regression runs the actual engine and game module through a
save, transfer, load and complete process restart, not merely a field round trip.

## Fix and boundaries

- `src/server/save.c`: an explicit normal/manual load restores its level even
  with `sv_noreload 1`. The flag still suppresses ordinary level-revisit reloads.
- If a normal load cannot read its world archive, it aborts clearly instead of
  silently presenting a freshly initialized world as a successful load. The
  named original save is left untouched. Missing level-start autosave data keeps
  its existing fresh-start behavior.
- No save schema, callback ordinals, chest counts, inventory rules, loot, maps,
  artwork, menus or client prediction change. **The updated EXE is required**;
  this fix is in the engine, not just the game DLL.
- No reconstruction or automatic item grant: a draught still present in a named
  saved world can be restored normally; one absent from that file cannot be
  truthfully reconstructed from a screenshot. Preserve the original named save
  and any older slots. Do not overwrite them to test this patch.

## Complete Windows preservation, inspection and update

Quit the game. In the usual **x64 Native Tools Command Prompt**, run each line
separately; stop if a command fails:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
python -B "C:\game projects\heathen\tools\inspect_storage_save.py" --runtime build-runtime-sky-fix-v2 --slot camp_storage_v1 --map tpp_camp
```

Use the **actual slot name** if you chose something other than the earlier
`camp_storage_v1` example. This reads:

```text
C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\save\camp_storage_v1\tpp_camp.sav
```

The stdlib-only diagnostic reads plain or gzip current-schema level files,
reports saved map/frame and chest count(s), and changes no runtime/save file.
It does not load a game, inspect userinfo, generate a new save or repair counts.
It rejects malformed/truncated/unsupported files instead of guessing offsets.
Missing-file errors are information: do not create/rename/replace saves to bypass
them. Preserve and report the output if it cannot locate your actual slot.

- **Saved stored draughts greater than zero:** those items exist in that named
  world file. Try the updated explicit load below, without a fresh map command.
- **Saved stored draughts zero:** this file does not hold the deposited goods;
  keep it and other slots intact, and report the diagnostic output. Do not add
  items by editing the save or overwrite the slot with another empty world.

Build and copy the matched current binaries:

```bat
ninja -C "C:\game projects\heathen\build"
copy /Y "C:\game projects\heathen\build\q2pro.exe" "C:\game projects\heathen\build-runtime-sky-fix-v2\q2pro.exe"
copy /Y "C:\game projects\heathen\build\gamex86_64.dll" "C:\game projects\heathen\build-runtime-sky-fix-v2\mygame\gamex86_64.dll"
start "" "C:\game projects\heathen\build-runtime-sky-fix-v2\launch-advanced-sky.cmd"
```

Each copy should report `1 file(s) copied`. No BSP recompile/install, menu copy,
asset preflight/reimport, art/sky/ground changes or runtime regeneration is needed
for this engine-only restoration fix. Existing save files are not overwritten.

Open the console. First this **query** reports the current flag without changing
it (please retain its output):

```text
sv_noreload
```

Then load your existing named save, not a fresh map:

```text
load camp_storage_v1
```

Substitute the actual slot name if different. Wait for the normal player view,
then inspect the nearby camp chest through Inventory → Camp storage, or:

```text
cmd storage inspect
```

If you are not next to it in that saved position, approach the arrival chest and
inspect again. **Do not run `map tpp_camp` after loading**: `map` intentionally
starts a new world and empties a fresh chest. Simply restarting the launcher also
does not by itself load a named save. This distinction is not an assumption
about what the user did; it prevents destroying the recovery test's state.

If load fails or a saved-positive chest is still empty, retain the exact console
error, the `sv_noreload` query output and the read-only inspector output. This is
the next diagnostic boundary; no guest launch or repeated asset/camera tests.
Do not resave over the original slot while investigating.

Once the recovery check is finished, returning to the accepted exploration map
or sandbox starts a separate fresh session and discards unsaved changes:

```text
map tpp_exploration
```

```text
map tpp_sandbox
```

## Verification

`test_save_restore.py` executes the production engine restore-policy function
across normal loads, level starts/revisits, disabled saves, missing archives and
both flag values. `test_engine_storage_save.py`, when explicitly enabled with
local verification binaries and QBSP, runs the actual engine/game module in a
temporary runtime through real paired save files, deposit/retrieval, both flag
values, a process restart and missing-world rejection. The native adapter seeds
supplies **only in the test fixture**, never in a staged/shipping game. It checks
that the original named save bytes remain unchanged. `test_storage_save_inspector.py`
covers plain/gzip current ABI schemas, exact counts, truncation/version/magic
errors and no writes; integration also checks an actual engine-written archive.

Linux native engine verification is not confirmation of the user's Windows
setting, existing file contents or recovery outcome. Keep PR #36 open until the
reported live save/load failure is resolved rather than assuming a matching
symptom proves the entire diagnosis.

Verification result: **337 tests run, 336 passed, one optional Blender skip**,
with sanitizer-enabled harnesses, real QBSP/VIS and the complete native engine/
game integration enabled. The new restore-policy regression also rejects the
previous engine implementation. The real-engine adapter verified positive chest
and carried counts after normal load, `sv_noreload 1`, complete process restart,
and named-save byte preservation; a missing world archive was rejected clearly.
Final Ninja and `git diff --check` passed before commit. This does not establish
which path the user's Windows session took or whether their named file holds
the draught; the read-only output remains necessary for that conclusion.
