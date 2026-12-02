# First skill gameplay test: Defender and Acrobatics

This is a **free per-player test selection**, explicitly chosen by the user while
the trees are unfinished. It spends no XP, creates no final skill-point economy
and does not restore Might/Fortitude/Technique. Test choices reset on respawn,
map change, disconnect or load. Existing class/XP, Mage reserves and supplies keep
their established persistence. Save schema stays 11 / 0x103, reading 9 and 10 too.

## Review of the existing design notes

The [consolidated source notes](game-design.md#5-classes-and-resource-directions)
already list these Warrior candidates. Only the first small defense slice below
is implemented; the rest remain authored candidates, not promised tree slots.

| Previously mentioned | Current interpretation / open detail |
| --- | --- |
| Shield bash, upgraded into charging knockdown | New explicit direction: bash follows successful Parry; Shield Run also requires a Weapon Master skill, not yet named. |
| Berserk | Combat-built temporary dual wielding, increased damage and lifting/throwing objects; actual resource/gear/balance rules undecided. |
| Heretic war chant | Temporary weapon empowerment; original naming/effects needed. |
| War cry | A buff; party-support role is a recommendation, not an assigned effect. |
| Uppercut | Enemy launch, aerial attacks and downward slam; possible landing shockwave or riding the enemy into others. |
| Shield light and returning wall-bouncing throw | Equipment/ability candidates, not automatically assigned Defender nodes. |
| Throwable/retrievable spear, shockwave hammers, returning explosive chained weapon | Weapon-family candidates that may inform Weapon Master; prerequisites not assigned. |

The three new Warrior headings are **Defender / Weapon Master / Berserker**.
Defender starts with **Parry**, then **Shield Bash**. Shield Run is a cross-branch
connection requiring a still-undefined Weapon Master skill. Do not invent that
requirement. Rogue **Dodge** is an early Acrobatics unlock; deeper investment
passively improves charges and i-frame length. Final skills still descend from
basic at the top to advanced below; every three points in a given tree grants a
passive stat bonus. These test tiers do not establish which final point totals
unlock which charge/i-frame upgrades.

## Controls and provisional values

### Warrior

With progression enabled, the default Warrior has **block only**. Hold RMB to
block frontal sentinel attacks. There is no timed-parry stagger/counterattack
opening until Parry is selected in the test menu.

- **Parry:** preserve the existing 0.2-second fresh-raise window, one parry per
  raise, frontal cone and one-second rearm. A success staggers the sentinel for
  the existing 1.2-second counterattack opening; no arbitrary damage multiplier.
- **Shield Bash** includes Parry. After a successful parry, **keep RMB held and
  hold LMB for 0.2 seconds**. Begin inside the 0.6-second opportunity window.
  Do not hold LMB before the parry: release it and press again afterward.
- A bash resolves once, up to 64 units from the current server eye/facing.
  Walls, players and other first-hit obstacles block the trace. Only the original
  hostile sentinel can receive its **10 damage and at least one second of stun**
  (blue shell); no friendly damage, guard breaking, displacement or generic boss
  stun rules. Existing longer stagger is never shortened. Death uses the normal
  damage/XP/loot path. Missing still consumes the opportunity.
- Releasing block cancels an unused opportunity. Four ticks (0.4 seconds) after
  impact form bash recovery: no next melee attack or equipment/test change can
  bypass it. Normal movement/prediction is unchanged.
- The shield is an original, generated wood/metal placeholder at the left
  forearm, with raised/thrust poses. It is cosmetic, not inventory ownership, a
  shield socket/rig, a collision box or final animation. Sword/axe remain neutral
  starters. With progression disabled the older guard diagnostic stays intact.

### Rogue

Dodge starts **locked**. No passive random avoidance, Focus cost or Stamina pool.
Choose an Acrobatics test tier:

| Test tier | Maximum charges | Invulnerability at start of roll |
| --- | --- | --- |
| Dodge | 1 | 0.3 seconds |
| Deeper Acrobatics | 2 | 0.4 seconds |
| Deepest current test | 3 | 0.5 seconds |

Each spent charge refills in **1.2 seconds, sequentially**, beginning at first
spend. Further rolls do not restart the running refill. Two spent charges take
2.4 seconds to fully replace. A second roll can start when the physical first
roll finishes (0.6 seconds), if another charge is available, with a new RMB press.
Holding RMB never auto-repeats. Movement remains the existing 240-unit/second
shared-Pmove roll: WASD direction or backwards by default. No new movement mode,
origin teleport or prediction bypass is introduced.

The HUD shows authoritative current/max charges, active i-frames/recovery and the
refill interval. Invulnerability remains scoped to implemented sentinel melee,
not falling, lava, arbitrary projectiles or all incoming damage. Failed unsafe,
airborne, deep-water, locked or overlapping starts do not spend charges. Equipment
switching preserves recharge debt. Test selections require full refill and no
active attack/roll/guard/defense cooldown; changing tiers cannot refill mid-fight.

Mage repulsion and its Mana/Concentration rules are unchanged.

## One Windows gameplay session, when this PR is approved and merged

No routine guest launch, map rebuild or new installation is needed. Close the
main game, then use your usual build prompt:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-skill-trial
```

Stop on failure. Use a fresh suffix if that runtime name already exists. Staging
preserves your registered sword pilot and map/textures, and generates the original
shield in its isolated model slot. Launch `build-runtime-skill-trial\launch-test.cmd`.
Fresh launcher defaults already enable the existing combat/progression gates.

1. **Escape → Character → Choose Warrior**, before earning XP. Open **Skill
   Gameplay Test**. Start with **block only**, resume and use the existing
   Equipment → Start sentinel encounter on open floor. Confirm frontal block
   without the blue parry stagger.
2. Stop the encounter and lower block. Select **unlock Parry**, then retry.
   Fresh RMB just before impact should create the blue counterattack opening.
3. Stop/lower block and let rearm finish. Select **Parry → Shield Bash**. Parry,
   keep RMB down, then hold LMB briefly. Watch for a forward shield thrust,
   10 damage and blue stun. Try a miss or facing away too: no remote hit.
4. To try Rogue without resetting class progress, start a fresh test session
   (or choose Rogue before earning XP). In Skill Gameplay Test choose locked,
   then one/two/three-charge tiers. Try consecutive rolls with fresh RMB presses
   and watch charges return one at a time. Wait for full refill before changing
   tiers. This is not a class-lock bypass or a request to delete an existing save.

What matters for tuning: whether the bash input/window feels reliable, whether
it earns its place after Parry, and whether charge/i-frame tiers feel useful
without making sentinel attacks irrelevant. Automated regressions are not a
claim that you have already accepted this live gameplay or the placeholder art.

## Automated verification for this slice

- 214 tests run: 213 pass, one optional Blender integration skip.
- Standard client/server/game build and UI-disabled, variable-FPS, new-game-API
  build pass without compiler warnings in the sandbox configuration.
- 94 focused tests pass with 91 compiled AddressSanitizer/UndefinedBehaviorSanitizer
  runs, including existing Pmove replay variants, actual damage/death, charge
  boundaries, bash safety/recovery, cosmetic attachment, HUD and save/lifecycle.
- Original shield generation is deterministic, passes the actual renderer's MD2
  validator, and is included in isolated staging/manifest hashes. No generated
  binary assets or build products are committed. `git diff --check` passes.


## User gameplay confirmation

After PR #12 merged (`c2ff3f200d925e32d515a760bc7475fa5952d818`), the user
reported “everything feels great.” This accepts the current gameplay slice as
felt in their session. It does not separately claim new guest/packet-loss tests,
a finished tree economy or final character/shield art. Development now turns to
the [real hero-model handoff](hero-character-import.md) and
[seamless sky / parallax art preview](seamless-sky.md).
