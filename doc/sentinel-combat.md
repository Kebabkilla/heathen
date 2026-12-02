# First hostile co-op combat encounter

The user accepted the stable held-sword movement and reports the previous
checkpoint is fine. This development batch adds default left-click, pitched
upper-body/hand follow, and the first original hostile combat opponent. It is
being bundled with the following active-defense step, not sent as an intermediate
Windows rebuild request.

## Implemented encounter

Host `g_sentinels 1` explicitly enables the original sentinel; the equipment
and timed-melee gates (`g_swordequip 1`, `g_meleetest 2`) remain required for the
Equipment-menu encounter. **Start sentinel encounter** places one 192 units
ahead after full-hull path and floor checks. A failed replacement leaves an
existing enemy alone. Successful placement ends the requester's passive practice
session and removes their old dummy. **Stop sentinel encounter** clears only
that requester's runtime enemy, even with the gate off.

The sentinel has 150 HP: six unblocked 25-damage sword contacts defeat it.
Either player's sword can damage it. The sword allowlist is still explicit:
training dummies plus enabled sentinels in timed mode, never players, arbitrary
stock monsters, or arbitrary props. Dummy-only guard and shove do not secretly
apply to the new opponent. Ordinary damageable objects/players still obstruct
sword traces.

The server selects the nearest visible live player within 512 units, including
the other co-op player. It moves at most 8 units per normal 100ms game tick over
fully clear, walkable-supported floor, never further than 768 units from its
home. It does not have pathfinding, stairs/jumping, or ledge dropping; a wall
can stop it. This is an open-floor combat opponent, not a complete navmesh AI.

Within 64 units it freezes its facing and shows a red shell/raised-arm windup
for 0.6 seconds. Then it attempts **one** nominal 10-damage strike within 72
units, a forward cone and compatible height, with a fresh blocking trace. The
victim can dodge away, get behind it, or put an obstacle in between. It does not
track a moving target during windup or hit a replacement player spawn. It then
recovers for 1 second. Standard server difficulty/protection/armor rules still
apply through real `T_Damage`; health feedback shows the actual remaining HP.
An enemy hit does not add movement knockback. Killing it before its strike
removes it before the AI update, so it cannot attack after death.

The bright block-figure opponent and raised/extended arm poses are generated
from original project geometry, with a distinct fixed model/skin slot. The
player artwork and registered sword are untouched. The red windup is a normal
engine shell effect, not a palette replacement or emissive texture.

## Editor and lifetime

`monster_heathen_sentinel` is exposed in `game.fgd` with fixed HP and facing yaw.
Place its origin at player standing height on a suitable flat open floor.
Map-authored enemies use the same AI when `g_sentinels 1` and timed mode are on.
With the gate off they remain harmless fixtures. Map-authored survivors retain
saved health, but load starts them in a safe idle with a fresh home at their
loaded position; an old windup is never replayed. No new saved function callback
is introduced: death uses the existing save-registered free-only callback.
This central AI intentionally does not opt into the stock `SVF_MONSTER`
AI/bonus-damage/loot bookkeeping.

Runtime encounter enemies are temporary: stop, requester death/disconnect,
spectating, respawn/teleport, switching off the sword, disabled gates, leaving
the home area, or loading removes them. Stopping one player's encounter never
removes the other player's or map-authored enemies. There is no automatic
hostile respawn, loot, XP or persistent character progression in this step.

## Automated verification so far

140 regression tests run: 139 passed, one optional Blender integration skipped.
Actual C AI/melee tests cover pursuit, support/wall rejection, nearest visible
co-op target, committed windup/recovery, dodge/height/occlusion, no skipped-tick
replay, disabled gates, runtime ownership/cleanup, friendly-fire exclusion and
six-hit death. A separate harness exercises **real game `T_Damage` in both
directions**, including player damage bookkeeping and free-only enemy death.
Generated model tests verify distinct idle/windup/strike geometry and skin
resolution. Standard build passes without new warnings. Live Windows/BSP,
latency and save/load round-trip acceptance remain unclaimed.
