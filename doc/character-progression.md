# Character progression foundation and retired prototype stats

> **Latest playable slice:** [free Skill Gameplay Test](skill-gameplay-test.md).
> Parry/Dodge now require explicit test selections; no permanent purchases yet.

## Current character state

The server owns **Warrior / Rogue / Mage identity and cumulative XP**. Levels
1–10 remain derived from XP: 0/100/300/600/1000/1500/2100/2800/3600/4500.
XP caps at 4500. Levels currently identify progress only: **they do not award a
spendable point budget or automatic combat/stat increases**.

The user explicitly retired **Might, Fortitude and Technique**. Their ranks,
purchase commands, menu controls, HUD point count and combat bonuses are removed.
There is no refund, conversion, respec or replacement temporary stat system.
Sword/axe use their weapon damage (25/32), sentinel nominal damage is 10 before
normal difficulty/protection/armor handling, and fresh-parry rearm is one second.
The existing parry window, frontal cone and attack/recovery rules are unchanged.

**Escape → Character** offers status, class choice and a read-only future skill
tree plan. Console equivalents:

```text
cmd character status
cmd character class rogue
cmd character skills
```

Old `cmd character skill might|fortitude|technique` commands cannot spend or
change state. Class choice still locks once XP has been earned. Class changes
still require a live eligible player with attack/roll/defense recovery finished;
removing ranks does not create a free class reset, healing or cooldown refresh.

## XP and authoritative state

With host `g_progression 1`, a confirmed sentinel death awards 50 XP to each
eligible nearby live co-op player. A live connected player must cause the kill;
recipients must be within 512 units with unobstructed world/brush line of sight.
Nearby unarmed players may share the award. Dead players, spectators,
disconnected slots and players behind walls do not. Dummies, stop/cleanup and
environmental deaths award no XP. Each sentinel spawn has one death receipt;
clients cannot submit XP amounts, targets, levels or ranks.

The character HUD shows class, level and cumulative XP/next total, or `MAX` at
the cap. The former point-stat slot remains reserved and is explicitly cleared,
so old snapshots cannot display a stale point count. Disabling progression clears
the character HUD and stops awards without deleting stored class/XP.

## Future skill-tree rules — decided, not implemented

- Basic skills appear at the **top** of each tree; advanced skills descend below.
- Every **three points spent in a given tree** grants a passive character-stat
  bonus tied to that tree.
- Possible stat categories mentioned by the user include maximum health/resource
  amounts, regeneration and damage. These are examples, not assigned bonuses.
- The user will design the actual trees and stat increases. Skill definitions,
  prerequisites, point acquisition, bonus selections/values and final stat system
  are still undecided. The menu plan does not make these playable or purchasable.

## Persistence and compatibility

Class and XP survive co-op death/respawn, normal map travel and host save/load.
Restore uses the latest character rather than stale respawn snapshots. Mage
Mana/Concentration and carried healing supplies remain separate persistent data.
Disconnect clears that slot's character: this is **not account persistence** or
authenticated cross-server identity. Host saves still use engine client slots.

Current saves remain **11 / 0x103**, reading **9 / 0x101** and **10 / 0x102** too.
All three supported layouts contain three historical integer rank slots. Reads
consume and discard them, including nonzero or corrupt values; writes put zeros
there. No rank fields exist in the in-memory character. Class, XP and the rest of
the record remain aligned. Version 9 initializes Mage reserves once and supplies
to zero; version 10 preserves reserves and initializes supplies to zero; version
11 preserves both. Unsupported versions are rejected. Keep old saves as backups;
new saves are not promised to load in older runtimes.

## Accepted post-load behavior

The earlier Character-menu load fix was accepted on Windows (screenshots
111–112): separate Rogue/Mage records and visible status responses survived host
load. `ClientBegin` restores the entering client's connected state even when the
engine retains the connection without a new `ClientConnect`; it does not reset
saved character/location data. Gameplay replies remain visible above an open menu
or hidden legacy HUD. Removing purchases does not undo either fix.

Only the host saves/loads the party. A guest's “You must be in a game to save”
message is not a reason to start another local server. Staged runtimes keep saves
under their own `mygame/save` directories; fresh staging does not copy saves.
Keep original runtime/save folders intact and transfer only a named host save if
needed, not executables or DLLs. No new guest launch or live acceptance is required
for this retirement milestone.

## Update and verification

Use the single current [loot/supplies update workflow](loot-and-supplies.md), not
a separate progression runtime or manual guest acceptance pass. Existing accepted
camera, prediction, controls and original art are not being reopened.

Actual-C regressions cover reward eligibility/one award, class locks, malformed XP,
rejected retired purchases, fixed combat/parry values, cleared HUD padding, both
save APIs and debug layouts, nonzero retired-slot discard/zero rewrite, all three
supported schema readers, and latest-state co-op restoration. The read-only tree
plan is checked without inventing a skill or passive-bonus implementation.
