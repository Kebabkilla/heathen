# Shared loot bags and persistent healing supplies

## Scope and latest author decision

The user confirmed that **Rogue rolling remains cooldown-only**. It does not
consume Focus, and this update does not create a separate Rogue Stamina bar.
Focus remains assigned to future stealth/precision abilities; Combo design and
shared-rank migration are not silently finalized.

This independent next slice implements one complete, bounded loop:

**defeat sentinel → inspect shared loot → collect draught → use for health → save/load**.

It is a prototype inventory foundation, not the full bag grid, crafting system,
shop economy, storage chest, armor/loadout ownership or randomized loot table.
No quest fact, named ingredient, specialist equipment unlock or final drop-rate
balance is invented.

## Playable controls

**Escape → Inventory** contains:

- **Show supplies** — read the player's draught count and usage rules.
- **Inspect nearby loot** — inspect the nearest visible shared bag within 80 units.
- **Take nearby loot** — collect that bag's one draught if space is available.
- **Use healing draught** — spend one draught to restore up to 25 HP.

There is no new bind, `+use` conflict or enable-command list. Right-click still
performs the current class defense. The compatibility commands are strict
`cmd supplies status|inspect|take|use`; they accept no quantity, item path, player
number, health amount or target ID from the client.

### Inventory and healing

- Each player starts with **zero** draughts and holds at most **nine**.
- A draught restores **up to 25 HP**, never above the player's actual maximum.
- At full health or with no draughts, nothing is consumed.
- Living connected active players can collect/use; no dead/spectator/intermission
  healing. Read-only inventory status remains available.
- Use is rejected during an attack, roll, held defense, live grenade or stock
  firing state. It does not cut movement/attack recovery or change any timer.
- Current use is instantaneous outside those states; there is no finished potion
  animation, new prediction lock, crafting step or final combat-use economy.
- A draught does not restore Mana/Concentration, award XP, grant immunity or heal
  another player remotely. Basic attacks and existing defense costs are unchanged.

These counts/healing values are initial tuning. This does not settle future
inventory size, potion cooldowns, crafting recipes or final sentinel rewards.

## Shared-world bag behavior

Each eligible sentinel defeat makes **at most one** loot attempt after the central
saved death receipt. It can produce one small green-highlighted bag containing
one healing draught. There is no loot from practice dummies, arbitrary props,
players, a live sentinel, repeated corpse damage or an extra client drop command.
Existing nearby shared XP still happens independently of who claims the bag.

The conservative first prototype uses **shared, single-claim world contents**:
whichever eligible player collects first owns that one draught. It is not copied
into each player's inventory. The server executes pickup and bag removal in one
command transaction, so two players cannot duplicate one bag. A full inventory
leaves the bag available for a companion. Inspection never consumes its contents.
This is a documented prototype policy, not a final rare-loot allocation system.

The server selects the nearest valid bag itself, within 80 units, and traces from
the player's eye to the bag. Walls block both inspection and pickup. There is no
camera-supplied target, through-wall claim, global auto-loot or remote transfer.

Drops require safe walkable world/brush support beneath the defeated sentinel.
The bag does not have physical collision, move, block players or require gravity
prediction. Unsafe placement skips the optional drop instead of leaving a floating
item. At most **32** bags can remain in a level; if the cap or edict allocator is
full, another drop is skipped rather than crashing/exhausting entities. A consumed
or malformed bag is removed by the central game loop. Uncollected valid bags do
not silently expire in this prototype.

## Art and host controls

The bag is original generated placeholder art, GPL-2.0-or-later: a small leather
sack, gathered neck and pale tie, with a chunky 128×128 atlas. Staging generates
`models/heathen_loot/model.md2` and `skin.tga` in the isolated runtime and hashes
both into the manifest. No retail/imported asset, new external dependency or
binary file is committed. The registered sword, axe, player models, textures and
expanded map are not overwritten.

Host `g_lootbags` defaults off globally and is enabled in the usual isolated
launcher. It gates new drops, inspection/pickup and use. Switching it off does not
erase saved inventory or valid existing bags. Drops also require the existing
progression/sentinel death path; all normal launcher gates are already enabled.

`heathen_loot_bag` is a runtime identity, **not a map-spawnable entity**. No new FGD
entity, map key or required map placement is added. Runtime notes in `game.fgd`
are updated alongside the entity code. Bags use existing serialized entity fields
and no new saved function pointers or per-frame callback.

## Save and respawn boundaries

Current game-DLL saves are **11 / 0x103**. Readers explicitly support:

| Game-DLL schema | Migration |
| --- | --- |
| 9 / 0x101 | Preserve class/XP; discard retired rank slots; initialize new Mage reserves once; zero supplies |
| 10 / 0x102 | Preserve exact Mage reserves and character; zero newly introduced supplies |
| 11 / 0x103 | Preserve character, exact reserves and each player's exact supplies |

The original character codec remains unchanged. Versioned Mage and supply
extensions follow it per client; the reader never mistakes one player's extra
fields for the next player's data. Zero supplies are valid, not a refill trigger.
Bag class/count/visual state round-trip through existing level entity fields.
The level reader accepts the same three schema headers; unknown versions are
rejected before decoding. This is not support for arbitrary older Q2 saves.

Normal co-op respawn keeps the **latest** supply count, not the old respawn
snapshot. Class/equipment changes do not refill supplies. Disconnect clears the
slot with the existing character identity; host saves restore the party using
the established slot-based workflow, not a new online account system. Uncollected
world bags belong to their saved level; carried supplies travel with the player.

**Keep old saves/runtimes as backups. Do not load new saves in older builds.**
Current weapon selection remains transient: load still defaults to sword and does
not turn menu equipment into earned inventory ownership.

## Main-window update

Close the game and use the usual build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-loot-supplies
start "" "C:\game projects\heathen\build-runtime-loot-supplies\launch-test.cmd"
```

Use a new suffix if that runtime exists. Staging should report the generated bag,
generated axe and registered custom sword pilot. No map rebuild, installation,
manual host enable list or routine guest launch is needed. The normal host-save
copy/load procedure remains available; migration is automatic on reading either
supported older game schema.

Optional focused main-window check: defeat a sentinel, approach its green bag,
inspect and collect from Inventory, take some ordinary damage, then use a draught.
At full health the item must remain. No repeat of accepted camera/Warrior/co-op
checklists is requested. Automated tests are not claimed as new live acceptance.

## Verification

**195 tests run: 194 passed, one optional Blender integration skipped.** Both
standard and UI-disabled / variable-FPS / new-game-API builds pass without
warnings. **52 actual-C groups / 62 ASan + UBSan compiled runs pass.** New coverage
includes one death/one drop, safe placement and edict/bag caps, inspection,
range/visibility, nearest selection, full-inventory/shared-claim behavior, capped
healing, invalid/recovery states, no client quantity/target claims, current
inventory/level-bag codecs, both older schema migrations in both API layouts,
latest-count co-op respawn, and a real T_Damage → XP/death → loot → use integration.
Generated art is deterministic and actual staged files are manifest-hashed.
`git diff --check` passes.
