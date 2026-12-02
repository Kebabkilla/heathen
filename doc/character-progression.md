# Character progression: first server-owned foundation

The previous combat checkpoint was accepted by the user on **both host and
client** (screenshots 104–105/user report). PR #10 is merged as
`d53597d77d117918a23ee9eadaee0d07689acacb`. The accepted camera, mouse controls,
sword attachment/pitch, sentinel combat and guard/parry are not being reopened
as failed tests.

This milestone adds persistent **session/host-save character state**, not an
account service. It is groundwork for the Warrior/Rogue/Mage design, not three
finished class kits or a claim of finished RPG progression.

## What is new

- **Escape → Character**: class choice, status and skill spending. Console
  equivalents are listed below. Only your own server-controlled character can
  be changed by your command.
- **Warrior / Rogue / Mage identity**: choose before earning your first XP.
  Warrior is the default. Switching a label does not grant equipment, reset XP,
  respec skills or heal the player. All three currently share the accepted
  sword/guard prototype; class-specific spells/stealth/abilities come later.
- **Confirmed sentinel deaths award 50 XP** to each eligible nearby live co-op
  player. A live connected player must cause the kill; the recipient must be
  within 512 units of the enemy with unobstructed world/brush line of sight.
  Nearby unarmed players may share the award. Dead players, spectators,
  disconnected slots and players behind walls do not. There is no client
  target/XP claim. Dummies, stop/cleanup, environmental deaths and unrelated
  entities do not grant XP. Each sentinel spawn has one death receipt.
- **Levels 1–10**, derived from cumulative XP. Level 2 takes 100 XP (two credited
  defeats), level 3 takes 300 total, then 600/1000/1500/2100/2800/3600/4500.
  XP caps at 4500. Each level after the first provides one skill point.
- **Three shared prototype skills**, each capped at rank 5:
  - **Might:** +2 sword damage per rank against sentinels only. Dummy damage
    stays exactly 25. No sword friendly fire is added.
  - **Fortitude:** -1 nominal incoming sentinel damage per rank, before stock
    difficulty/protection/armor handling. At rank 5 a nominal 10 becomes 5.
  - **Technique:** -0.1 seconds from the fresh-parry rearm cooldown per rank,
    down to 0.5 seconds. The 0.2-second parry window, frontal cone and single-use
    rule are unchanged. Spending a point does not refresh an existing window.
- **Character HUD line**: authoritative class, level, cumulative XP/next total,
  and available points under the existing health/control strip while wielding
  the sword. The level-cap line says `MAX` instead of displaying a zero goal.

Points cannot be spent twice, beyond the earned budget or above rank caps.
Finish a swing and lower guard before class/skill changes. Skill purchases are
permanent for this first implementation; there is no respec/reset-XP command.
No purchase changes current health, movement speed or collision, and none
changes imported art or mouse binds.

## Persistence and its limits

Character class, XP and three skill ranks are explicit game-DLL save fields.
Level and unspent points are derived, not independently trusted/saved counters.
They survive death/co-op respawn and normal map travel. Co-op restoration must
preserve the player's latest character, not roll back to the old respawn
inventory snapshot. Host save/load serializes separate records for each client.
Malformed ranks/overspending are normalized without granting extra points.

This is **not account persistence**. Disconnect explicitly clears character
progress in that slot; a fresh join starts a fresh character. Nicknames and
userinfo do not select a character, and no client-controlled profile path is
read. Host save restoration uses the existing engine's saved client slots, so
restore the same party/join order; it is not authenticated cross-server identity.
Keep the host save for deliberate session restoration. Standalone reconnects
without loading that save are not a way to retain a character yet.

### Save compatibility — important

The client-field schema has changed, so the game save version is bumped to **9**
(legacy API) / **0x101** (new API). Existing pre-progression saves are rejected
with the normal version error **before reading incompatible game fields**.
They are not migrated or silently interpreted as new saves. Keep previous
runtime/save folders intact and start a fresh runtime for this milestone.
Your map source, BSP, textures, `.blend` and imported sword are unaffected.

Transient equipment selection, target sessions and defense windows retain their
previous load cleanup rules; reselect the sword after loading. Runtime encounter
enemies do not become persistent pets or loot containers. Map-authored surviving
sentinels still restart safely idle. Host cvars are not stored in character
records: enable the gates again after a fresh server launch.

## One update, when ready

Close both games. In the usual Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-character-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-character-guest
```

Stop if a command fails. Both outputs should report **Sword asset: registered
custom pilot**. This copies your already registered import unchanged. No art
re-export, map edit, new dependency or manual Meson option is needed. If a name
already exists, choose a fresh suffix in both the stage and launch commands.
If staging detects a stale map build receipt, use your normal saved-map rebuild
workflow, then stage again; don't discard your map. An old staged runtime is a
snapshot and will not receive these changes on its own.

```bat
start "" "C:\game projects\heathen\build-runtime-character-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-character-guest\launch-join.cmd"
```

Host console:

```text
set g_swordequip 1
set g_meleetest 2
set g_sentinels 1
set g_progression 1
```

`g_progression` defaults off. With it off, awards and skill effects are off and
character HUD stats are cleared; stored character progress is retained in the
session, not erased. Guests cannot enable the server gate from the menu.

1. On each player, **Escape → Character → Choose Warrior/Rogue/Mage** before
   fighting. You may choose different classes. Choose **Status / skill points**
   to see the current record; **Resume** returns to the game.
2. Select the sword using Equipment as before, then start a sentinel encounter
   on open floor. You can fight the same enemy together. Stay nearby/in sight
   for shared XP; a kill is 50 XP per eligible player, not a divided 50-XP pool.
3. After two credited defeats, level 2 provides one point. Choose **Character →
   Spend point: Might / Fortitude / Technique**. Status/HUD should reflect the
   purchase only for the player who made it. There is no separate Apply button.
4. Continue using left-click attacks and right-click guard/parry unchanged.

Useful console equivalents:

```text
cmd character status
cmd character class rogue
cmd character skill might
```

For an optional host persistence check, use **new** save names in this runtime:

```text
save character01
load character01
```

Use the same host/guest slots when reconnecting. Reselect equipment and restart
runtime encounters after load; do not expect transient windows/targets to resume.
This optional live save check has not yet been accepted. Keep your original
runtime and saves rather than trying to convert them.

## Verification and boundaries

- Regression suite: **147 run, 146 passed, one optional Blender integration
  skip**. New actual-C tests cover reward eligibility, shared/occluded/range
  filtering, one award per death, class lock, point budgets/rank caps, skill
  effects, disabled gates, extreme/corrupt integers and per-player isolation.
- A real `T_Damage` death-path test exercises two full sentinel defeats, both
  player awards, level-up, and independent skill-scaled sword damage. Explicit
  cleanup grants no XP. Existing damage/guard/attachment tests continue to pass.
- Actual **full client-field codec** round trips restore two distinct character
  records under **both legacy and new game API layouts**, using a temporary
  stdio save stream. Actual co-op spawn/client-wipe code preserves the latest
  progress over an intentionally stale respawn snapshot. Actual disconnect
  cleanup clears only the departing player's progress.
- Standard build and a UI-disabled, variable-FPS, new-game-API build pass without
  new warnings. Twelve focused actual-C test groups (13 compiled runs including
  both codec layouts) pass **ASan + UBSan**. `git diff --check` passes.
- These tests do not claim a live two-client Windows save/load round trip,
  packet-loss acceptance, full class ability kits, account security, loot,
  quests, enemy navigation or a new inventory UI. Existing stock inventory
  persistence is not presented as a newly built RPG inventory system.

Runtime encounters remain a convenient prototype source of XP, not an anti-farm
or economy-balanced release system. Future encounter/progression balancing can
replace that source without giving clients authority over rewards.
