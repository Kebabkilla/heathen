# Heathen: maintained agent handoff

This is the single living handoff for future agents. After each successful merge,
update this file in place to reflect the new current state; replace stale status
rather than adding another handoff or treating historical claims as current. Check
Git/PR state and actual local files before acting: this file is context, not proof
that a later checkout or the user's Windows runtime matches it. Do not invent
confirmation, hide uncertainty, or overwrite editable map source, original art,
saves or configs. Targeted updates to generated runtime files are appropriate
when the user requests them. Follow the platform's current branch restrictions
and higher-priority instructions.

## User's working style and protections

- English only. Before editing, inspect status/history and the relevant design,
  build, art and storage docs; briefly summarize the current state and the proposed
  milestone. Continue autonomously until genuinely necessary input is needed.
- Work in small buildable milestones. Run `ninja -C build` before every commit,
  use conventional commits, and exclude binaries, build directories and map
  compiler scratch output. Never discard unexplained files to fix snapshot limits.
- Give complete Windows commands and paths each time, not “use previous commands.”
  No Git identity setup merely to pull/build; no additional Windows tool installs
  without agreement. ericw QBSP uses `-q2bsp`, not `-q2`.
- User wants one working sandbox/runtime with fixes applied, not a growing set of
  backup copies and versioned runtimes. For ordinary updates use the existing
  source and runtime in place; do not generate dated backups or new runtime
  variants by default. Never delete existing backups, maps, saves or art without
  permission. Explain any exceptional destructive risk and ask before acting.
  The user says their existing launcher starts the sandbox by default; do not
  unnecessarily instruct them to start it again with a console `map` command.
- Game authority lives in `src/game/`, renderer/prediction in `src/client/` and
  `src/refresh/`; preserve co-op prediction. Update `game.fgd` for entity changes.
- Preserve accepted character appearance, camera, combat, collision, light, both
  skies and ground unless explicitly requested. Camera height 16, side 20, range
  80; stepped poses default on; player hull 24×24; baked crate collision XY inset
  0.5. Do not cosmetically “correct” the character or reapply the crate's baked
  Brightness/Contrast. Do not upload/modify unrelated NoAI character assets.

## Current project and Windows sandbox

- Goal: consolidate sky, accepted dirt, combat, inventory, shared storage, and
  user-authored guards in the user's `tpp_sandbox`; add reversible anti-repetition
  on suitable surfaces. The user places the geometry, guards and storage.
- Windows repo: `C:\game projects\heathen`; runtime:
  `C:\game projects\heathen\build-runtime-sky-fix-v2`; local art/backups:
  `C:\game projects\heathen-art`. Sandbox source:
  `C:\game projects\heathen\mygame\maps\tpp_sandbox.map`. These user files are
  local to Windows and are not present in the agent checkout. Preserve them.
- PR #36 (shared storage and explicit save restore), PR #37 (opt-in surface
  preview and read-only sandbox audit), PR #38 (in-place sandbox updater and
  optional masonry previews), PR #39 (readable notes), and PR #40 (one-shot
  interactions) were merged. PR #40 merged as
  `ffea322176a437852cb4da68f2d298598b1512bd`. The user's Windows checkout was
  previously on an older branch whose upstream did not track main; a plain pull
  does not guarantee updates. Verify its current state before proposing Git steps.
- User's sandbox was successfully built with `--daylight` and launched. They
  accepted the cobble anti-repetition and reported layered masonry joints.
  Screen captures alone do not establish active cvars or before/after lighting.
  Original runtime BSP lighting provenance was unknown; preserve backups and do
  not assert equivalence. Their local sky name/art mapping may be reversed;
  `heathen_cloud_study` in worldspawn does not prove which sky is live. Preserve
  both skies, sunny first, and the accepted dynamic-cloud settings.
- The user placed `misc_heathen_storage` in the sandbox and reports the game
  recognizes it as storage. Sandbox deposit/take and persistence were not reported
  tested. Do not claim those passed. Prior separate `tpp_camp` storage save/load
  was accepted: `camp_storage_probe_01` contained and returned one draught;
  `camp_storage_v1` had zero, cause unknown. Never grant replacement items.
- An authored sentinel and linked trigger were placed; the trigger was edited
  to `wait 1` in TrenchBroom. Actual activation/combat outcome has not been
  confirmed. See `doc/sandbox-surface-and-encounter.md` and
  `doc/authored-encounter.md` for setup, support/occupancy checks and host gates.
- Storage is empty on a fresh world, shared and saved with its level, not a
  cross-map hub database. Uses placeholder crate and stores existing healing
  draughts. Menu: Escape → Inventory → Camp storage. Do not load old sandbox
  saves against a recompiled BSP; starting `tpp_sandbox` fresh discards unsaved
  progress. Preserve existing saves and use a new slot for the new BSP revision.
- PR #39 adds an optional invisible `misc_heathen_note` point entity and menu
  action to read nearby authored text. The user confirms the note works in their
  Windows sandbox. Live co-op remains unconfirmed. An earlier startup warning
  `property 1 is not a field` affected an unknown entity; do not infer its cause.
- PR #40's optional `misc_heathen_action` marker fires authored native
  targets once per saved level, shared between players. It is not cross-map quest
  state, rewards or placed art. It is consumed on dispatch even if its target
  cannot act, so it must not be used where retry is required. See
  `doc/sandbox-surface-and-encounter.md`; local Windows/co-op acceptance is pending.
  The read-only sandbox audit counts markers and flags possible source links and
  invalid properties without printing note text; it cannot verify live behavior.
- The follow-up adds optional `target_heathen_flag` and `target_heathen_gate`
  for shared level-local, saved boolean state and conditional native dispatch.
  No story, rewards or cross-map persistence are implied; live Windows/co-op
  and engine save/load acceptance are pending. Gate targets remain repeatable,
  and duplicate flag names fail closed. See `doc/shared-world-state.md`.

## Rendering and material constraints

- Accepted dirt is `imported/earth_base_v1` / `imported/dirt_2`, native 64
  source for dirt, `gl_heathen_groundscale 0.75`, macro 0.12. Preserve it;
  lighter earth was rejected. See `doc/ground-antitile.md`.
- PR #37 adds default-off `gl_heathen_surface` and exact-name list
  `gl_heathen_surfacetexture` for opaque static world faces, independent of
  dirt. It blends UV-offset samples, retains orientation, but can double/blur
  masonry joints. User likes it on `imported/cobble1`; exclude
  `imported/masonry_dark_v1` from this list. These cvars are not archived by
  default. The user was advised to use `seta` for the cobble selector and toggle;
  they responded positively, but persistence across a restart is not yet proven.
- Separate default-off masonry preview: the user reported mode 1 merely made
  the texture slightly brighter/darker and mode 2 looked slightly bent but still
  similar to the original. They chose `gl_heathen_masonry 0`; leave masonry
  untreated unless requested otherwise. The optional experimental modes were
  merged in PR #38; see `doc/sandbox-surface-and-encounter.md` for precedence
  and limitations.
- User-made cobble/masonry PNGs and generated WAL/TGA are local, not committed.
  The user supplied timber-plaster art, applied it to a wall and showed it in
  game, then reported editing the PNG again. The updated import and live result
  are not yet confirmed. Their source is at
  `C:\game projects\heathen-art\textures\cobble\timber_plaster_v1.png`.
  In their TrenchBroom version, File → Reload Material Collections (F5) refreshes
  textures; File → Reload Entity Definitions (F6) refreshes the FGD.
  User also supplied `wood_planks_v1` at
  `C:\game projects\heathen-art\textures\cobble\wood_planks_v1.png` and asked
  to use it in TrenchBroom. A Windows screenshot confirmed the 128x128 import,
  saved sandbox compilation and installation of its WAL/TGA in the existing
  runtime. Live visual acceptance was not reported. The user later modified the
  PNG again and requested updating the same registered material; the new import
  and runtime copies were instructed but their execution is unconfirmed.
  `.ptex` upload is unsupported and not required for PNG import. Use screenshots
  or a readable `.txt` copy to discuss graph settings without changing originals.
  See `doc/cobble-test.md`, `doc/custom-textures.md`, `tools/import_texture.py`.

## Safe diagnosis and deployment

- Read `doc/sandbox-surface-and-encounter.md`, `doc/trenchbroom.md`,
  `doc/sandbox-map.md`, `doc/map-compilation.md`, `BUILDING.md`, and relevant
  system docs before modifying an accepted workflow. The read-only
  `tools/audit_sandbox.py` reports local source/runtime differences but does not
  prove the actual live sky, visual result, receipt BSP integrity, or gameplay.
- The earlier audit found missing runtime WAL/TGA for cobble/masonry; later
  screenshots show textures, but do not prove each installed file's provenance.
  Do not re-import or overwrite local art without confirming what is needed.
- `tools/update_sandbox.py` (merged in PR #38) compiles the saved sandbox, verifies
  BSP-referenced registered imported textures, and updates the existing runtime
  in place; see `doc/sandbox-surface-and-encounter.md`. It requires an explicit
  lighting choice and refuses different runtime texture copies without opt-in.
  Existing `tools/build_test_map.py` uses a separate work map and receipt;
  `tools/install_map.py --check` validates a targeted BSP install. No automatic
  backups or runtime variants; respect the user's workflow preference. Neither
  tool updates engine/DLL/configs. Stop on errors; do not copy stale outputs.
- Don't infer that a user ran a proposed command. Ask for the specific error or
  local evidence when needed; don't ask them to repeat checks already accepted.
  Sandbox-only Linux builds/tests cannot prove Windows GPU, gameplay or lighting.
