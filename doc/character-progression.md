# Character progression: first server-owned foundation

> **Current launcher workflow:** see [attack commitment/defaults](attack-commitment.md).
> Fresh staged launchers now enable tested systems and equip the sword automatically;
> this guide retains the original milestone's manual-enable procedure for reference.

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
  respec skills or heal the player. The default configuration still shares the accepted
  sword/guard prototype. The later [Rogue evade slice](rogue-evade.md) optionally
  specializes Rogue defense; spells, stealth and full ability kits come later.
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

## Save/load follow-up: screenshots 106–110

The user demonstrated Rogue XP/level progression and a Technique purchase
(one available point became Technique rank 1 / zero free points). A Mage record
and successful **host** save are also shown. The user reports that loading
restored character positions, but Character menu actions then appeared inert.
This is **not** recorded as full post-load character/party acceptance.

The guest's `You must be in a game to save` message comes from its local engine,
which is not running the server. Only the host saves/loads the party. A guest
must not start a second local server to work around that message.

Two issues were corrected:

1. `ReadLevel` marks game clients disconnected. The engine can retain an existing
   connection through map/load reset and call `ClientBegin` without another
   `ClientConnect`. `ClientBegin` now restores `pers.connected` when that slot
   actually enters the game. It does not reset saved characters, positions or
   XP, and does not mark clients connected early during `ReadLevel`.
2. The legacy HUD is disabled by the launch config, and the normal HUD also
   suppresses center messages while menus are open. Gameplay replies now have
   a fallback draw **after the menu**, before the console. With the normal HUD
   visible they are not drawn twice. Menus prioritize the latest reply over an
   older combat message queue. Character actions have explanatory hover/status
   text and separate messages for class lock, no points, maximum rank and
   unfinished attack/guard. Selecting your already-saved class shows status.

The restrictions themselves are unchanged: a character with any XP cannot
switch class; a character with zero free points cannot buy another skill.
Loading deliberately preserves those restrictions, rather than refunding points.
Status remains available after a completed load, and an actually available
skill point can be spent.

### Apply this fix while retaining the new progression save

**No further save-version change:** progression version 9 / 0x101 saves from
this milestone remain compatible. The older pre-progression saves are still
incompatible. Keep both old runtime folders as backups.

Close both games, then run:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-character-fix-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-character-fix-guest
```

Stop on any failure. Confirm `Sword asset: registered custom pilot` in both
stage outputs. Use fresh folder names if those names exist. Fresh staging does
not copy saves automatically. For the earlier example runtime/save names, copy
**only the host's named save folder**, not an old executable or game DLL:

```bat
xcopy "build-runtime-character-host\mygame\save\character01" "build-runtime-character-fix-host\mygame\save\character01\" /E /I
```

Substitute your actual old host runtime and save name if different. Keep the
source folder intact; if it isn't found, locate it rather than creating a new
empty save or overwriting a working one. Staged launchers disable the external
home directory, so the host's saves live beneath its own `mygame\save` folder.
The guest does not need a separate copy of the party save.

```bat
start "" "C:\game projects\heathen\build-runtime-character-fix-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-character-fix-guest\launch-join.cmd"
```

On the host, enable the usual gates and load the transferred save:

```text
set g_swordequip 1
set g_meleetest 2
set g_sentinels 1
set g_progression 1
load character01
```

Then use **Escape → Character → Status / skill points** on each resumed player.
It should respond visibly without requiring a disconnect/reconnect. Class/skill
restrictions should explain themselves. Reselect equipment as before. Do not
use a manual disconnect as a repair for the old bug: character disconnect
cleanup intentionally clears that session slot's progress.

### Verification for the fix

150 tests run: **149 passed, one optional Blender integration skipped**. The new
actual-C regression resumes two loaded existing clients through `ClientBegin`
without calling `ClientConnect`, then checks preserved records/position, status,
spending a saved free point, class/no-point messages, and resumed shared XP.
A renderer-helper test checks hidden-HUD/menu fallback, latest-menu-reply
selection, normal-HUD duplicate avoidance, and invalid/loading-state exclusion.
Both build configurations pass without new warnings. Seven focused test groups
(eight compiled runs, including both save-codec layouts) pass ASan + UBSan.
### Windows confirmation — screenshots 111–112

The user confirmed that the fix works after loading. Both Character menus now
show the server response. Screenshots preserve distinct records: Rogue, level 2,
200/300 XP, Technique 1, zero free points; Mage, level 1, 50/100 XP, all ranks 0,
zero free points. This confirms the reported post-load menu issue is resolved.
It is not separate evidence of another post-load skill purchase: neither shown
character has an available point. PR11 still needs explicit approval to merge.

## Subsequent design and development

The [consolidated design](game-design.md) records the user's full draft and latest
corrections in English, separating decisions from recommendations. Class resource
and progression-tree details remain provisional. The next bounded playable
milestone is [Rogue evade timing](rogue-evade.md); it does not reset saved XP,
prototype ranks, class identity or the accepted Warrior defense.
