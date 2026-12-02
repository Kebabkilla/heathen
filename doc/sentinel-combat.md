# First hostile co-op combat encounter

> **Latest skill behavior:** see [Skill Gameplay Test](skill-gameplay-test.md).
> With progression enabled, Warrior Parry and Rogue Dodge now require explicit
> free test selections. This older guide records the earlier combat foundation.

**Accepted:** the user reports “everything is good - both host and client”
after this combined checkpoint (screenshots 104–105). PR #10 was authorized
and merged as `d53597d77d117918a23ee9eadaee0d07689acacb`. The screenshots show
the in-game scene, sword and health/control strip; the user's report supplies
the host/client acceptance. This is not a packet-loss or save/load acceptance.

**Next development:** [server-owned character progression](character-progression.md).
The instructions below remain the accepted combat baseline.

The user accepted the stable held-sword movement and reports the previous
checkpoint is fine. This development batch adds default left-click, pitched
upper-body/hand follow, and the first original hostile combat opponent. It is
bundled with active defense as one larger combat checkpoint, not a series of
intermediate Windows rebuild requests.

## One combined Windows update

Close both games. In your normal build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-combat-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-combat-guest
```

Stop if a command fails. Both staging outputs should say **Sword asset:
registered custom pilot**. This uses your existing import unchanged; no Blender
re-export or map edit is required. Keep old art/runtimes safe if staging instead
reports a generated fallback. If the folder names exist, pick a fresh suffix
for both staging and launching. Handle any stale map receipt using the existing
map-build workflow before staging, not by discarding your map source.

```bat
start "" "C:\game projects\heathen\build-runtime-combat-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-combat-guest\launch-join.cmd"
```

The update needs **both** the new executable and game DLL; use fresh staging,
not just a DLL copied over an old executable. No new external dependency or
manual Meson option is needed. The launch configs now provide **left-click
attack** and **right-click guard** on both players by default. Existing old
staged copies are snapshots and do not update themselves.

Host console, once per server launch:

```text
set g_swordequip 1
set g_meleetest 2
set g_sentinels 1
```

Then **Escape → Equipment → Select sword → Start sentinel encounter → Resume**.
Face a sufficiently large, flat open floor before starting. The sentinel is
placed 192 units ahead; it approaches after a short initial pause. The passive
practice target remains available separately in the same menu.

### Controls and combat

- **Left-click:** one timed sword swing per press; six damaging contacts defeat
  the 150-HP sentinel. You need to approach within real sword reach.
- **Right-click held:** raise the sword and block frontal sentinel strikes.
  Your server aim yaw, not camera orbit or leg facing, determines the front.
- **Fresh right-click shortly before impact:** a 0.2-second server-timed parry
  window prevents the hit and staggers the enemy in blue for 1.2 seconds.
  Red is its windup; blue is your counterattack opening.
- **Release right-click before attacking.** A committed swing cannot also block;
  raising guard during a swing does not bank a free parry after recovery.
- Move away, sideways or behind its committed attack to **dodge**. It does not
  steer the strike after windup. Walls and other players can block it.
- A small **health and controls strip** remains visible while you wield the
  sword even though the older test config hides the stock HUD. Center messages
  report actual hits, blocks, parries and remaining target/player health.

Parry can be consumed only once per raise and has a 1-second rearm cooldown.
Repeated taps, duplicate input packets, or equipment toggling do not continuously
refresh it. Holding guard afterward still blocks the front. There is currently
no stamina cost or guard-break system: this is the first defense implementation,
not the final combat balance. Timing is based on input reaching the server;
there is no rewind/lag compensation added in this step.

The other co-op player can also select a sword and fight the same opponent.
The enemy can choose either visible live player; sword friendly fire stays off.
Each player may optionally start one encounter; **Stop sentinel encounter**
removes only that player's runtime enemy, without healing anyone or removing
map enemies. Console equivalents:

```text
cmd sentinel start
cmd sentinel stop
```

No intermediate rebuild/check was requested. The focused new live checkpoint is:
**left-click and look pitch**, then **fight / dodge / block / parry / defeat one
sentinel**, optionally together with the second player. Previously accepted
sword travel and practice behavior are not being reopened as failed tests.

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

142 regression tests run: 141 passed, one optional Blender integration skipped.
Actual C AI/melee tests cover pursuit, support/wall rejection, nearest visible
co-op target, committed windup/recovery, dodge/height/occlusion, no skipped-tick
replay, disabled gates, runtime ownership/cleanup, friendly-fire exclusion and
six-hit death. A separate harness exercises **real game `T_Damage` in both
directions**, including player damage bookkeeping and free-only enemy death.
Generated model tests verify distinct idle/windup/strike geometry and skin
resolution. Defense tests cover front/rear, held block, fresh and consumed
parries, window expiry, cooldown through repeated packets/equipment clearing,
swing exclusion and lifecycle eligibility. The actual HUD helper is tested
against authoritative health/equipment/spectator stats.

Standard and UI-disabled variable-FPS builds pass without new warnings. Eight
actual-C harnesses pass ASan + UBSan: server equipment, equipped attack,
client attachment/input, camera snapshot, repeatable practice, sentinel
AI/defense, real two-way damage, and health strip. `git diff --check` passes.
No generated models, binaries or build directories are committed.

The user has since accepted this checkpoint on host and client (see the note
above). No separate latency, packet-loss or save/load round-trip acceptance is
claimed. Automated mocks and screenshots alone are not proof of those cases.
