# Heathen's Fate — consolidated game design

Status: consolidated from the user's mixed Polish/English draft and subsequent
explicit corrections. All player-facing design terminology here is English.
This is a design baseline, **not a statement that the listed features exist**.
Later explicit user decisions override earlier draft alternatives. Recommendations
below are labeled; unresolved choices are not silently treated as approved.

## 1. Identity and boundaries

A third-person fantasy action-adventure/RPG for standalone play and cooperative
play. Explore hand-authored, layered floating continents; return to changing
settlements; discover secrets; develop distinct Warrior, Rogue and Mage
characters. Physical combat, traversal, readable attacks and a late-1990s visual
language matter as much as character statistics. Existing camera-first targeting,
independent body/aim work, nearest-filtered textures, colored lighting, and
accepted co-op movement remain foundations, not systems to discard.

Influences describe intentions, not permission to import assets: Heretic II's
fantasy action and resource distinctions; Tomb Raider's traversal; Morrowind's
unfamiliar ecology and inhabited settlements; Xen-like alien geometry; Arkham-like
combat continuity for the proposed Rogue combo system. All shipped art must have
appropriate provenance. The chained explosive weapon's final name is undecided.

## 2. Decision ledger

| Subject | Current decision | Supersedes / qualification |
| --- | --- | --- |
| Classes | Warrior, Rogue, Mage | Ranger is an obsolete name for Rogue, not a fourth class. |
| Mentor | First encountered later in the desert | Not an early companion immediately after the opening cave incident. |
| Transmutation | Enemies become frogs only | Chicken transformation is discarded. Frog legs remain an alchemy idea. |
| Warrior defense | Block by default; Parry is the first Defender unlock, then Shield Bash | Latest decision gates the accepted timed-parry mechanic behind a skill. Shield Run also needs a Weapon Master skill, not yet defined. |
| Rogue defense | Early Acrobatics Dodge unlock; cooldown-refilled charges and longer i-frames deeper in the path | No passive random avoidance, Focus cost or separate Stamina pool. |
| Explosive Warrior weapons | Include both shockwave hammers and the returning chained explosive morgenstern | They are separate families, not mutually exclusive alternatives. |
| Starter weapons | Include variants, such as starting sword and axe | Hammer is also an original candidate; final roster/balance is not fixed. |
| Secret cross-class items | Super-secret, granting specific abilities | No entire trees, class armor or class weapons unless individually and explicitly authorized. |
| Grappling hook | Eventually available to every class | Originally Rogue-exclusive; class-specific interactions are proposals, not final kits. |
| Resources | Distinct class economies, possibly two per class | Latest Warrior/Rogue directions replace earlier Rest/Warmup assumptions; final numbers and progression undecided. |
| Portal | Book placed on the ground raises a stone portal showing an imitation of its destination | Library-only return versus wider destination access remains undecided. |
| Vessels | Boat early, airship later; always easy to reach | Do not make a convenient return portal eliminate the reason to use vessels. |
| Working language | English | Polish notes are source material, not the output language. |

No unanswered design question should be implemented as an irreversible campaign
or progression rule merely because the prototype needs a test constant.

## 3. Story, theme and endings

The world consists of floating plates/continents above a planetary core. The
power maintaining their relationship is weakening; they drift apart. The opening
vision foreshadows a figure directing fire/energy toward a flaming sphere, with
fragmentary words and chanting. A cave incident gives the protagonist a clearer
vision of the world's collapse. Whether this incident also inflicts a literal
curse remains unspecified. The protagonist's apparent gift is eventually framed
as being a chosen one; what that means mechanically is not yet defined.

The antagonist is an ancient demigod, once worshipped, whose hunger for power
alienated humanity. Imprisoned in the lowest layer, it corrupts the mind of a
servant into releasing it. That servant learns forbidden arts and corrupts
artifacts. Mutation creates obedient forces for conquest; destabilizing the
world enables revenge and destruction. Its former prison becomes a fortress.
Near the core, its ritual destabilizes the plates. The demigod claims to have
shed all weakness, but fears losing power.

### Mentor arc

The desert hermit appears to have reached the highest spiritual attainment,
supposedly by eliminating every flaw. The player sees meditation repeatedly and
occasionally apparent intoxication. The mentor explains dizziness as an effect
of deep meditation. Persistent investigation uncovers a dependence on smoked,
powdered mushrooms. These clues should be sporadic, discoverable and internally
consistent rather than a single mandatory confession.

The player's investigation brings the mentor down from a pedestal. Recognizing
that claimed perfection can conceal weakness helps reveal the demigod's fear of
losing power, creating a final-combat advantage. Exact combat expression and
number/order of clues are not specified.

- **Good ending, authored intent:** sufficient discovery unlocks the antagonist's
  weakness and genuine restoration of balance. The mentor survives, relinquishes
  the title/status of master, abandons the addiction and reaches genuine spiritual
  peace rather than merely maintaining the appearance of perfection.
- **Bad ending, authored intent:** apparent victory does not restore true balance.
  The mentor's excessive drug use leaves them disconnected from reality and
  incoherent; this is a psychological collapse, not a confirmed physical death.

**Recommendations:** make the causal bridge explicit through dialogue and the
mentor's changing actions, not an unexplained hidden clue counter. Offer redundant
clue routes and fair opportunities before the finale. Portray addiction as a
human vulnerability rather than proof that a person is worthless; recovery should
have narrative steps, not be automatically caused by humiliation. These are
writing recommendations, not changes to the requested endings.

## 4. Campaign and revisits

The draft contains an opening overview and a more detailed village opening.
They are consolidated below, not counted as two starting villages or campaigns.
Episode boundaries and the final map count are not fixed.

### A. Home, village, jungle and the cave

The protagonist is an orphan with vague memories of their parents, living in a
cottage with a fantastical dog ("Etna" is a candidate name). Wake from the dream,
pet the dog, take a starter weapon and hurry toward fighting at a neighbor's farm.
The route teaches walking, running, jumping and crouching; giant cockroaches teach
combat. Some yield legs, later useful in alchemy. A home chest stores possessions.

The neighbor is irritated but grateful, pays the player, suggests asking around
about the dream and buying food/potions, and agrees to care for the dog with an
established-friendship response: "Yeah, yeah, like always!" Follow the infestation
toward its nest and investigate the vision.

The idyllic settlement has greenery, a port and substantial town architecture.
Beyond it lie branching jungle routes, trees, a ravine and occasional caves.
Enemies include melee bugs, spitters, and bandits with short swords, daggers and
crossbows. A great cave/pit ends the opening journey with the world-collapse
revelation. The desert mentor is **not** introduced here.

### B. Sea journey and continental city

A boat level includes sea attacks and several ports, leading toward increasingly
exotic terrain and the continent's largest city. Travel to the lower, wealthier,
more industrialized plates is restricted; earn the city's help/access. A sewer
mission deals with bandits, exposes views beneath the plate and introduces
people mutating through strange magic.

A temple-library safeguards knowledge. Its warden directs the player to the
master in the desert of a lower plate. Exact order of city tasks and the first
library audience remains a quest-layout detail.

### C. Airship and desert landing hub

The large zeppelin supports passenger conversations, secrets and optional theft
of a valuable artifact. Later deception may let the player keep it without the
immediate punishment, but a future cost must remain (a magnate refusing help is
a candidate, not a finalized consequence).

The desert port/camp becomes a new hub. The warden grants the portal book at a
story milestone; its exact handover scene and permitted destination are open.
Vessels remain accessible. Hub states visibly change as the campaign advances;
authored map variants are the proposed approach, not an implemented state system.

### D. Desert mentor and trials

Ruins tempt the player across apparently open dunes toward the hermit. The mentor
recognizes a gift but requires trials before explaining it.

1. Find a desert flower while exploring. The mentor prepares a drink. A vision
   shows the antagonist performing a ritual inside a red sandstorm. Awakening
   grants a class-special ability; which ability is not yet decided. The mentor
   remains thoughtful and insists on finishing the trials.
2. Retrieve a knowledge pyramid from the home plate. Return to a changed village:
   cracks, separated terrain and floating stepping islands reveal new paths.
   Occasional earthquakes signal separation. A new rock opening leads through
   glowing roots, oversized mushrooms and mutated beasts gathered around the
   small pyramid. The mentor identifies intentional artifact corruption behind
   mutations; the antagonist's army-building purpose is a later revelation.
3. Confront fear in a tower beyond swamps and gray, fog-heavy wastes. The mentor
   travels to the library to investigate the pyramid with the warden.

### E. Fear wastes and sealed tower

Ambushes emerge from fog. The intended sequence makes every direction feel as
if it leads deeper; fog thickens and darkens, then silence and total darkness.
The protagonist hears footsteps, speaks, is struck, and wakes imprisoned.
Escape the cell, recover equipment and fight upward. How the directional illusion
works technically is not decided; do not literally rewrite player input without
a prototype and comfort/readability review.

The tower's miniboss is the demigod's corrupted servant. During a multi-phase
fight it reveals the antagonist's identity/purpose, summons servants, creates
rotating beams, and launches homing frog-transmutation attacks. A Mage gains the
frog spell after victory; other classes do not automatically gain that spell.

Take a revelation/light artifact that dispels darkness and fog, exposes the
otherwise doorless tower's exit, and later reveals hidden paths (including a
cliffside secret back home). A cutscene returns the player to the library using
the portal. There the player may trade/explore the city. The sages have purified
the pyramid and made it a cleansing catalyst. Keep the **revelation artifact**
and **purified pyramid** distinct unless a later explicit decision merges them.

### F. Third layer, corruption and prisoners

Fly to an uncorrupted landing zone in a strange fungal world. Corrupted regions
have psychedelic colors, distorted plants, animals and geometry. Repel a raid
soon after arrival; the airship captain's daughter is abducted. Rescuing her is
an optional objective with consequences, not an assumed success.

Further inland, distorted geometry hides pocket worlds containing cultists.
Use the revelation artifact to find entrances/exits. In the first pocket world,
a floating crystal sphere relays the demigod's orders. Fight magic-skilled
cultists and free prisoners who describe mutation and overheard plans. The
sphere can secretly be broken; its consequences are not finalized.

The landscape turns increasingly red. A cult convoy carries a leader in a
carriage and a multi-pedestal chained sphere showing the demigod. The antagonist
recognizes the chosen one and claims that even its death cannot undo collapse.
Fight cultists and a corrupted former local general, deceived by promises of
invincibility and power. Dying, the general reveals the remaining two prison
pocket-world entrances (one holds the captain's daughter) and the corruption
source's location: underwater beneath the landing town, because its influence
cannot originate from a different dimension.

Rescue prisoners or leave them. Explore flooded caves with mutated crocodiles,
mermaid-like creatures, goblins and fish people. Use the cleansing pyramid at the
source to stop further corruption. Whether existing mutations reverse, survive
or require individual treatment remains unspecified; do not assume mass healing.

### G. Revelation and industrial depths

Return to the sages for the demigod's history and the discovery that its fortress
is near the core. Mentor clues should already have appeared several times.
Saving the captain's daughter unlocks free airship travel. The draft also proposes
her affection and gifts of food, ingredients or jewelry.

**Recommendation:** gratitude and optional relationship development should be
separate; rescue must not purchase automatic romance. Age/characterization and
co-op recipient rules need definition before writing that subplot.

The lowest layer contains a heavily industrialized dwarf-like society using lava
technology and protective suits, subject to the demigod. The port is neutral but
warns that the wastes are hostile. Slow, heavy, hard-hitting enemies carry lava
projectors and machinery. A mountain with periodic flashes is a persistent
navigation landmark. Recover technology from a factory; a port inventor can then
sell powerful equipment. Do not require an unaffordable purchase to finish the
main quest without a fallback route.

Pocket-dimension shortcuts mix earlier biomes and connect back to the port. A
single port rift returns to the route just used; this needs explicit party-aware
travel state rather than a globally overwritten player destination.

### H. Inverted mountain and finale

Near the mountain, pulses toward the core cause intermittent quakes. The
revelation artifact exposes an entrance showing an inverted scene. Crossing
places the player on the underside of the lowest plate, where a mirrored peak
touches the core and the demigod floats nearby. Climb through a platforming
challenge and corrupted variants of earlier enemies to reach the final battle.

The design requires the experience of an inverted world, not necessarily a
runtime arbitrary-gravity solver. An authored mirrored map with ordinary gravity
is a **recommended prototype**, to preserve existing movement prediction.

## 5. Classes and resource directions

### Warrior

Broad melee repertoire, physical armor emphasis, magical defense obtained partly
through trinkets. Latest tree headings: **Defender / Weapon Master / Berserker**.
Basic block is free; Defender starts with **Parry**, expanding to **Shield Bash**
by holding attack after a successful parry while still blocking. **Shield Run**
also requires a still-unnamed Weapon Master skill. Remaining nodes are undecided.
The first free gameplay test uses an original cosmetic shield, not final equipment
ownership or a finished shield animation rig.

**Latest resource direction:** Rage builds in combat; Stamina is spent and recovers
in a more conventional manner. Earlier Adrenaline/Rest wording is superseded as
the default proposal, not silently retained as four separate meters.

Authored ability candidates:
- Heretic war chant: a temporary weapon empowerment with the feel of a tome of
  power, but needing original naming/effects/art.
- Berserk: charged by fighting/dealing/taking damage; temporary dual wielding,
  increased damage, lifting and throwing barrels/chairs/crates. "Any weapon"
  requires feasibility and class-access rules; it must not accidentally grant
  forbidden class gear through this wording.
- Shield bash, upgraded into a charge knocking enemies down. The requested
  collision bypass must be bounded: no passing through world geometry or players
  indefinitely.
- War cry: a buff whose role is not fixed.
- Uppercut: launch an enemy, follow with aerial attacks and a downward slam;
  upgrades propose a landing shockwave or riding the enemy into other enemies.

Weapon families: starter sword/axe variants and a hammer candidate; slow wide-arc
broadsword; quick single-target spear throwable and retrievable; lobbed shockwave
hammers with radius/airburst sub-hammer upgrades; chained explosive morgenstern
that bursts into needles and magically returns. Shield upgrades propose light
emission and a returning wall-bouncing throw.

### Rogue

Stealth, daggers, bows/crossbows and increased mobility. No innate physical or
magical resistance. **Active dodge with deterministic i-frames**, not random
evasion. The user subsequently confirmed that the current roll remains
**cooldown-only**, without a Focus cost or a separate Stamina pool. Dodge is an
early Acrobatics unlock; deeper progress passively grants more dodge charges and
longer i-frames. Test tiers and recharge values are provisional, not final nodes.

**Latest resource direction:** Focus pays for entering stealth, precision/sniper
shots and selected abilities; it does not regenerate in combat. A possible Combo
system replaces a conventional Stamina meter: continuous fighting builds toward
special moves. Earlier Warmup-from-running and Stamina concepts are historical
alternatives, not final simultaneous resource requirements.

Authored ability candidates:
- Stealth reduces detection and footstep noise; assassination requires remaining
  undetected, with armored-target upgrades.
- Acrobatics unlock wall-running/wall-jumping; later attacks from those moves
  gain damage. Shared ledge grabbing/shimmying is a separate traversal proposal.
- Guided projectile possession, initially slow steering, later more responsive
  control, durability and damage. Clarify what happens to the unattended player
  body and co-op input/camera before implementation.
- Head-stomp mastery reduces received fall damage and can increase critical or
  finishing damage against enemies. Falling onto a target is not unrestricted
  immunity to world hazards.

Weapons: a dagger extending into a staff in combat while remaining a dagger in
stealth; crossbow with five-projectile repeating and flat-spread modes; elemental
magic bow, storm barriers/traps and explosive phoenix arrows; mines; leg-aimed
bola/net-ball that trips and exposes a target to increased damage, later upgrading
to a wider multi-target net with longer immobilization.

### Mage

Magic emphasis, natural magical resistance and physical vulnerability; equipment
includes element-unlocking staves. Exact resistance values are unchosen.

**Original resource direction retained as provisional:** Mana for offense and
Concentration for support/buffs, with distinct names/roles from the Rogue's Focus.
The draft's floor regeneration begins at about 10% and Knowledge ranks propose
20%/30%; potions or meditation are needed above the floor. The user subsequently
confirmed that the 10% passive-restoration ceiling applies to **both pools**, and
that **repulsion spends Concentration**. The first prototype uses 100-point pools,
a 10-point successful-push cost and +1/second restoration below 10; those numbers
remain tuning, not approval of the entire resource/Knowledge progression.

Authored ability candidates:
- Push defense; later knockdown and multi-target repulsion.
- Knowledge: increases the automatic mana-restoration floor.
- Slow-time bubble affecting enemies/projectiles inside, not global co-op time.
- Suspend/lift one enemy, later multiple, with directed throwing.
- Orbiting sparks attack nearby threats; later intercept projectiles.
- Frog transmutation only; defeated frogs can yield alchemical frog legs.
- Charged healing: single target, then wave, then protective bubble at high rank.

Staves: firebolt upgrading to a rolling, igniting, exploding magma ball; rapid ice
bolts that slow, with an alternate freeze mode encasing the target from the feet
up (a struggling exposed head is an animation idea); precise thunder shot,
chain-lightning and stun effects. A late skill proposes teleporting into an enemy
and bursting it apart: eligibility, boss immunity and safe exit placement need
strict rules, not unrestricted teleport kills.

### Resource recommendations, not approved balance

| Class | Spendable pool | Earned combat mechanic | Suggested purpose |
| --- | --- | --- | --- |
| Warrior | Stamina | Rage | Stamina limits repeated physical specials; Rage funds bursts earned under pressure. Do not retroactively charge the accepted basic guard before a separate balance test. |
| Rogue | Focus | Combo tiers | Focus supports preparation/precision; successful varied actions build finishers. No passive combat Focus regeneration. |
| Mage | Mana | Concentration as a second spendable pool | Offense and support compete within their own budgets; avoid making essential co-op healing dependent on killing blows. |

Do not require every class to have the same "two mana bars" behavior. Combo tiers
are not another potion-refilled meter. Recommend combat exit grace periods to
prevent doorway farming, bounded Rage gain from real enemy threats (not friendly
hits or self-damage), and Combo rules that reward defense without punishing
unavoidable cutscenes, lag or shared kills. Exact caps/costs/regen and whether a
miss breaks a combo stay provisional. The table alone does not implement those
systems; only the bounded Mage spending/floor slice below is currently coded.

## 6. Equipment, secrets and grappling

Neutral enemy weapons (sticks, swords, clubs) and single-use spell scrolls can
have class preferences without being hard locked. Specialist armor/weapons keep
explicit class restrictions. Proposed loot includes searchable enemy bags in
the spirit of a dropped backpack, not automatic permanent corpse inventories.

The spike shoes/cape, tome and giant-strength gauntlets remain **super-secret
ability exceptions**. Their earlier promise of whole-class weapon access is
superseded. Specific permitted abilities must be named on each item's definition.
No class armor, shield or staff access is inferred automatically.

**Recommended bounded versions (not approved unlock lists):**
- Shoes/cape: a limited wall-jump or safe head-stomp, not the Rogue stealth tree.
- Tome: one explicitly selected utility spell, not all Mage staves/spells.
- Gauntlets: limited prop lifting/throwing, not Warrior weapons or heavy armor.

A future grappling hook is universal. Suggested class interactions from the user:
Rogue aerial acrobatics and reeling toward an attached enemy for a strike; Warrior
pulling an enemy toward the player; Mage electrically imbuing the line with arcs
to nearby enemies. These extensions are **candidates**, not settled unlocks.
All need range, visibility, mass/boss resistance, break conditions and collision
checks. No pulling another co-op player without an explicit consent rule.

## 7. Hubs, travel and discovery

Home/village storage and evolving hubs support revisits. Before completing the
game, returning to earlier content is intended to use whole episodes, rather
than arbitrary level selection. Post-completion replay rules remain undefined.
Secret totals are hidden: incomplete display uses an unknown total (`2/???` is a
recommended presentation), revealing an exact result such as `4/4` only when all
are found. The draft's `???` could also mean hiding both values; exact UI is open.

The portable book raises a stone portal with a destination imitation. A live
cross-map rendered view is **not** implied: an original authored image/scene can
provide the imitation. Candidate policy:

- **Recommended first implementation:** return to the library sanctuary only,
  unlocked by the warden; boats and airships provide onward/home travel.
- **Alternative still under consideration:** selected unlocked hub destinations,
  including home. Do not implement a destination selector before deciding this.

Recommendation: safe-ground placement, no portals during combat, party-aware
confirmation before a level transition, and a clearly defined return route.
None of those recommendations is an approved travel mechanic yet.

## 8. Additional systems and technical boundaries

- Ledge grabs, vaulting and shimmying need shared prediction-aware movement work.
- Armored bodies sink; stripped bodies float, using a dedicated float pose.
- Heavy, restrained ragdoll-like deaths settle after a few seconds instead of
  flying around. This is an aesthetic target, not a requirement to import a
  physics dependency; authored settling can be prototyped first.
- Carry/move bodies; bind stunned/unconscious enemies. Define consciousness,
  recovery and quest safety before allowing permanent immobilization.
- A bounded healing-supply inventory and shared loot-bag loop now exist; storage,
  alchemy, shops, general equipment ownership, dialogue and quest flags remain
  future systems. Slot-based host-save persistence is not an account system or
  a complete inventory/quest implementation.

Host authority remains in `src/game/` for HP, XP, resources, inventory and damage.
Client rendering is presentation; it must not declare hits, evades, item ownership
or story outcomes. Preserve cooperative movement prediction. Prefer bounded,
compilable checkpoints; update FGD runtime notes with entity changes. No retail
assets, generated build outputs or external runtime dependencies are added by
this design.

## 9. Recommendations for consequences and readability

These fill gaps without becoming approved story facts:

1. **Crystal sphere:** breaking it interrupts local cult communication, reducing
   a later ambush, but destroys optional intelligence and visibly alerts surviving
   cultists. Signal that the object reacts to damage; do not require an opaque
   action for the good ending.
2. **Airship theft:** record theft, deception and witnesses separately. Retaining
   the artifact can close the magnate's optional assistance while preserving a
   viable main-quest route. No irreversible campaign softlock.
3. **Captive rescue:** show urgency narratively before using real timers. Travel,
   menus and another player's cutscene should not silently kill captives.
4. **Weapon variants:** give starter axe/sword/hammer distinct reach, recovery and
   stagger roles before multiplying raw damage tiers. Keep telegraphs readable.
5. **Berserk:** avoid an unqualified double-damage plus double-hit implementation
   that accidentally quadruples damage. Specify whether dual wielding changes
   cadence, hit count or total multiplier.
6. **Crowd control:** bosses use bounded stagger/resistance rules rather than
   permanent chain-lightning locks, net loops or unconditional frog conversion.
7. **Co-op choices:** recommend host-owned shared world flags with per-character
   combat builds, clear party transition consent and shared quest credit. Exact
   dialogue/ending voting policy is unresolved, not assumed host choice.

### Equipment and ability differentiation proposals

These are additions for consideration, not new approved inventory or skill trees:

| Proposal | Gameplay purpose | Constraint / trade-off |
| --- | --- | --- |
| Starter sword | Forgiving recovery, reliable single-target timing | Lower stagger than a hammer; do not make the axe a strict damage upgrade. |
| Starter axe | Committed cleaving attacks with greater guard pressure | Longer recovery; guard-pressure behavior requires a real enemy defense system first. |
| Starter hammer | Interrupt susceptible enemies through measured stagger | Shorter reach/slower commitment; no infinite boss stun loops. |
| Ashglass charm | Warrior-accessible protection against a selected magical hazard | A trinket slot competes with offensive utility; no blanket magical immunity. |
| Quietweave mantle | Helps a Rogue manage movement noise | Does not make visible players invisible or grant passive dodge chance. |
| Braced casting sash | Gives a Mage limited physical protection | Competes with spell-support equipment rather than removing the class weakness entirely. |
| Spear tether fitting | Improves retrieval of the existing throwable spear concept | Not a replacement for the later universal traversal hook. |
| Lantern shield upgrade | Makes the planned shield-light function useful in exploration | No automatic revelation-artifact powers; light and secret detection remain distinct. |

Recommend keeping war chant as **personal weapon empowerment**, war cry as
**short-range party support**, and Berserk as **a high-commitment combat state**.
That gives the three proposed Warrior buffs different jobs. For Rogue combos,
consider counting a well-timed evade or successful wall attack as continuity,
not only rapid hits; this is a design candidate, not implemented combo logic.
For Mage, distinguish a protective healing bubble from a slow-time bubble by
purpose and readable color/shape; avoid two visually identical spheres with
opposite tactical meanings. Resource-cap upgrades can gate expensive specials,
but should not be mandatory taxes on basic attacks or essential progression.

## 10. Development roadmap and milestone status

### Existing, verified foundations

Accepted camera/body/aim work and cooperative basic movement; sword melee,
sentinel chase/telegraph, frontal guard/parry; server-owned class labels, shared
sentinel XP and derived levels; host save/location restore
and visible post-load Character status (user screenshots 111–112).
The user has explicitly retired Might/Fortitude/Technique. Their storage,
spending controls and bonuses are removed, without refunds or replacement points.
Supported saves discard the three old rank slots and write zeros in their place.

### Accepted milestone: Rogue evasion timing foundation

An opt-in, host-owned active evade against the existing sentinel melee, with a
short deterministic i-frame window, rearm delay, authoritative status, edge-trigger
input and lifecycle tests. No random dodge, forced displacement, complete roll
animation, final resource cost, projectile immunity or global damage immunity.
Warrior block/parry stays unchanged. Mage defense remains the shared prototype
until a separate repulsion slice. See [Rogue evade](rogue-evade.md).

### Accepted milestone: commitment and defense recovery cancels

Following user acceptance of evasion (screenshot 113), sword attacks gain a small
collision-swept forward step and predicted movement commitment. A fresh defense
can cancel the visual recovery only after the damaging phase, while movement
and next-attack lock remain until the original end. Fresh staged launchers enable
the tested systems and auto-equip the sword; encounters remain menu actions.
See [attack commitment](attack-commitment.md). The user subsequently reported
that everything works; no routine guest launch/retest is required.

### Merged milestone: directional Rogue roll and Mage repulsion

The timing-only Rogue defense is now a grounded directional roll: no movement
input defaults backward, held WASD chooses cardinal/normalized diagonal travel.
Shared Pmove owns the collision-swept 0.6-second movement; the existing
0.3-second i-frame window and 1.2-second rearm remain separate. The placeholder
body tumbles without spinning the camera or changing the hull. A ready grounded
roll deliberately replaces sword recovery movement from tick 5, without allowing
an early next attack.

Mage receives the next planned slice: one visible frontal sentinel within
112 units can be pushed up to 64 units onto safe floor, interrupting its attack
for 0.6 seconds. Cast attempts have a 2-second cooldown; no player shove,
damage/XP, general immunity or finalized resource cost. Warrior mechanics remain
unchanged. Prototype constants are tunable, not settled class balance. See
[roll and repulsion](roll-and-repulse.md) for limits and verification.

PR11 was merged with explicit user approval. This records the integration
checkpoint, not a new claim of live acceptance of every added ability.

### Current milestone: explicit starter weapon definitions and axe

The sword's accepted values and behavior are preserved. A neutral axe has its own
original generated model/texture, shorter reach (52 vs 60), wider sweep (110 vs
90 degrees), higher base damage (32 vs 25), later contact (tick 3 vs 2), longer
recovery, and a 1-second attack with no initial step. Its fresh recovery defense
starts at tick 6, never during damage. Both neutral starters use the current class
defense, authority and prediction paths; no specialist gear access, guard-break
mechanic or final resource cost is inferred. Selection stays transient, not saved
inventory ownership. See [starter weapons](starter-weapons.md).

### Current resource slice: Mage Concentration and both restoration floors

Following explicit user choices, repulsion spends Concentration and both Mage
pools restore passively only up to 10%. The initial tunable prototype uses
100-point caps, 10 Concentration per successful push and +1 per active second
below 10; missed pushes consume cooldown but not points. Empty reserves do not
provide a free defense cancel. Pool amounts survive respawn and new-schema saves;
version 9 / 0x101 saves migrate to 10 / 0x102 without changing class/XP. Historical rank slots are now discarded.
No costs were applied to basic melee, Warrior guard or Rogue roll. See
[Mage resources](mage-resources.md) for tested rules and save boundaries.

### Current inventory slice: shared loot and healing supplies

The independent first inventory loop is implemented: one eligible sentinel death
can drop one original generated bag; players inspect/collect a nearby visible
shared bag and carry up to nine healing draughts. Each restores up to 25 HP,
without exceeding maximum health or canceling attacks/rolls. Shared contents are
claimed once; full inventories leave the bag for a companion. This is a bounded
prototype policy, not final rare-loot allocation or crafting balance. Per-player
supplies and level bag contents persist in schema 11 / 0x103, with readers for
both 9 / 0x101 and 10 / 0x102. See [loot and supplies](loot-and-supplies.md).

### Proposed subsequent order (recommendation)

1. Remaining per-class resource prototypes with measured costs/regen and saved-state
   policy, alongside user-designed class skill trees and passive stat bonuses.
2. Extend the initial loot/consumable loop into storage and ingredient/crafting
   interactions; do not pretend the current single-item supply count is a full
   equipment/inventory grid or final shop economy.
3. Opening-village vertical slice: home, dog interaction, neighbor quest, farm
   bugs, tutorial, chest and a return path, with shared co-op quest credit.
4. Dialogue/quest state and evolving hub persistence, then vessel travel and a
   portal-book visual prototype independent of final destination policy.
5. Prediction-aware traversal/grapple prototype; one approved class interaction
   at a time. Later class skills, biomes and bosses grow from these tested pieces.

The Mage pool/restoration questions are resolved and implemented above. The user
also resolved Rogue roll spending: **cooldown-only**, no Focus charge and no new
Stamina bar. Focus remains assigned to future stealth/precision; Combo is still
a candidate earned-combat system rather than a finalized class tree. Might/Fortitude/Technique are removed, not migrated to another budget.
Future skill menus put basic skills at the top and advanced skills below. Every
three points spent in a given tree grants a passive character-stat bonus. Health
or resource maxima, regeneration and damage are possible examples only: the user
will design actual trees, point acquisition and bonus values. No final stat system
or playable tree is implied by the current read-only menu plan.


### Current skill gameplay trial (not permanent progression)

The user selected **free per-player test selections**, not XP purchases or a
one-point-per-level policy. [Skill Gameplay Test](skill-gameplay-test.md) now
exercises Warrior block-only / Parry / Parry-to-Shield-Bash and Rogue locked /
1–3 charge Acrobatics tiers. The user approved provisional 1.2s sequential charge
refill, 0.3/0.4/0.5s i-frames and 10-damage/1s-stun bash for testing. Selections
are unsaved and reset on respawn/map/load. No Shield Run, complete tree, new
resource pool or final three-point passive mapping is implied.


### Accepted skill slice and next art foundation

PR #12 is merged and the user reports the gameplay feels great. No new guest or
packet-loss acceptance is inferred. Keep the current combat/prediction baseline.
The next real character candidate is the user's locally imported PS1-style hero;
mesh/rig/texture/license inspection precedes player-two shirt and enemy variants.
See [hero handoff](hero-character-import.md). The [seamless sky foundation](seamless-sky.md)
adds panorama projection and a default-off animated finite-layer cloud/parallax
preview, not an approved final sky palette, weather system or finished character
animation adapter.


### Final art authorship and temporary character boundary

The user explicitly requires final-game models, textures and sounds to be
hand-made by them. Their current learning work does not block code development.
The selected vinrax Sketchfab humanoid is **local test-only**, including any
shirt/enemy variations derived from it. Never silently promote it into final
art, commit its binaries, or bundle its separate custom torch animation. Its
listing carries Free Standard and NoAI; retain license evidence locally and
use deterministic local tooling rather than uploading the asset to AI services.
See [confirmed source and next local step](hero-character-import.md).


### Isolated character appearance milestone

The user verified armature deformation, direct Base Color image assignment and
packed/saved the local test character. A dedicated deterministic Blender pose
exporter, one-frame MD3 converter and explicit test-only staging now precede any
player replacement. `character_preview [clear]` is a non-solid client-only art
audition, not a server entity, attack target or animation controller. It leaves
accepted co-op movement/prediction, combat, inventory and saves unchanged. See
[the exact local workflow](character-pose-preview.md). The real local scene export and overall in-game single-pose appearance are now
user-accepted after the approved PR #13 merge. The noted small chest protrusion
is nonblocking and stays unchanged; its cause is unverified. The later
single-animation pilot, full player adaptation and skin variants remain pending.


### Rig-animation pilot implementation boundary

After the accepted static audition and a close-up, the user explicitly requested
no model edits and continuation. The next isolated slice adds local 24 FPS clip
sampling (2–48 frames), fixed first-frame normalization/topology, multi-frame MD3
validation/staging and client-only play/pause/rewind. It changes no game authority,
movement prediction, accepted poses, damage, inventory, saves or player/enemy
identity. The starter lesson is a one-second arm bend on a separate Blender copy,
not an imported torch clip or full animation-library requirement. Keep the chest
unchanged. Real clip-export and live playback acceptance remain pending. See
[exact beginner steps](character-animation-preview.md).


### Accepted clip pilot; authored sky/earth/exterior priority

The user accepted actual local clip export and in-game animation/control preview
after the approved PR #14 merge. Do not expand character work or edit the chest.
Two original 256x256, five-color Material Maker cloud PNGs are now supplied:
stormy and sunny. A deterministic stereographic cloud-cap projection turns square
art into continuous direction-sampled cube faces with a quiet source-color
horizon. It is not a true panorama or animated authored layer; optional procedural
wind/parallax remains separate and needs visual judgement. Sunny is requested for
the user's current local level, stormy remains selectable. Use explicit configs
first, then local worldspawn persistence after acceptance; no remote geometry
replacement or sunlight claim. Next: original low-repetition brown-earth texture
set, then a small sealed exterior blockout in TrenchBroom/ericw -q2bsp. Exact
[workflow and verification](sunny-stormy-sky.md).


### Sky correction after first Windows audition

The user saw no cube seams, but rejected excessive pixelation, horizon dots,
stationary appearance and unchanged sunny/stormy selection. No final sky acceptance
is inferred. Fix the shared default-cubemap image-cache upload bug on explicit
sky selections. Add optional versioned smooth sampling/continuous horizon blend,
with intermediate colors only in sky exports; retain original PNGs, reproducible
v1 assets and all wall/model filtering. Clarify TrenchBroom worldspawn/SURF_SKY vs
engine projection, and distinguish static authored background from explicitly
enabled procedural wind/parallax. Do not rebuild geometry, alter lighting or ask
for a guest to diagnose this. Ground/exteriors follow the corrected visual check.
See [correction workflow](sky-preview-corrections.md).


### Second sky audition: diagnose labels, then distinct layered motion

After approved PR #16, the user reports sunny/stormy appear reversed. The user
likes the observed cloud/parallax prototype but wants more visible independent
layer rates, describing Quake-1-like motion when moving. Wind is barely visible.
No final sky acceptance; no assumption of a fixed cache path or swapped source
without evidence. A standalone read-only source/receipt/staged-runtime/config/
executable audit distinguishes those cases without another art/import/rebuild
loop. Ask for exact restart-error text; renderer restart/map-sky restoration
alone is intentional. The already visible overlay needs no repeated enable/restart
hypothesis. Keep the liked prototype, then develop distinct layered presentation;
static painted PNG features are not already animated. Ground/exteriors remain
next; keep character geometry unchanged. See [audit steps](sky-variant-audit.md).

### Authored-cloud motion follow-up

The user likes the stronger visible procedural clouds (Windows images 144/145),
but requests that the authored clouds themselves scroll, Quake-1-style, instead
of remaining a fixed skybox behind the effect. Added opt-in authored-layer mode
reusing a mirrored central patch of the registered dome at independent rates,
over its uniform sky-color base, followed by the liked procedural overlay.
No new source imports or edits; mirrored repetition/estimated coverage remain
preview trade-offs, not final acceptance. Requested near plane is now 2048,
far 4096, applied by `heathen-sky-animated.cfg` after the local day config.
See [authored sky preview](animated-authored-sky.md) for exact in-place Windows
update, controls, limitations and comparison. Do not resume old runtime-snapshot
proliferation or change accepted character work.


### Evolving authored cloud preview

After PR #18 the user calls the motion nearly perfect; asks to soften the
procedural clouds, notes low-resolution art, and wants shape animation beyond
scrolling. The next preview config uses strength 0.65 and sky animation mode 2:
bounded non-rigid time-varying deformation of the existing authored samples.
Mode 1 preserves scroll-only comparison. Height stays 2048/4096. No claim to
solve source detail or exactly reproduce the linked video's unseen playback.
No source edits or new art import required; visual acceptance pending.

### Accepted evolving sky; native-resolution follow-up

The user reports PR #19 works in-game. Keep the softer 0.65 procedural overlay,
evolving authored mode 2 and heights 2048/4096. Next add native 1024 PNG/source
and face support to the deterministic dome importer, preserving every existing
projection mode/import. No renderer, art, character or ground changes in this
step. Higher resolution must be exported from the graph, not an enlarged 256
PNG; visual improvement remains to be checked. See [native 1024 preview](sky-1024-preview.md)
for exact source paths, sunny-first import, existing-runtime copy/selection and
rollback. Ground/exterior work follows finishing this sky-detail step.

### Smaller authored-sky pattern

User's HD screenshots show oversized jagged cloud outlines; requested zooming
out the pattern. Added authored-only scale control (engine default 1, animated
preview 0.5), preserving procedural scale, heights, opacity and deformation.
No source edits or additional imports. Smaller projected features can reduce
the prominence of coarse outlines but do not invent detail or guarantee smooth
minification. User/GPU appearance acceptance pending; current map/gameplay is
not inferred accepted from screenshots alone.

### Daylight from sky surfaces

User approved PR #21 (merged) and asks for emissive-looking sky lighting to
avoid manually filling every outdoor area with lights. Use existing ericw
baked directional sun plus upper-hemisphere skylight, not a real-time sky-image
emission claim. Added optional `build_test_map.py --daylight` preset and compiler
worldspawn fields in game.fgd; source maps untouched, no gameplay/character or
renderer-light changes. No global minimum light; enclosed areas retain contrast
and can still need lamps. Sky animation does not animate baked shadows/colors.
Starting sun160/sky45 settings require local GPU evaluation, not acceptance.
See [outdoor daylight](outdoor-daylight.md) for exact existing-runtime update,
editor persistence/tuning and reversible trial. Screenshot's black strip is
unresolved: inspect geometry/sky flags, do not delete sealed shell or assume
shader failure. Ground/exterior art remains next after sky/daylight trial.

### Original crate pilot before brown-earth ground

User confirms screenshot black strip was an unlit wall; no shader/map-shell fix
needed. PR #22 merged with approval. User created a textured Blender crate and
requests import, then explicitly returns to the previously requested seamless,
non-repetitive brown-earth ground. Added isolated local static-crate exporter /
validated MD2+TGA registry, optional staging and misc_heathen_crate editor/entity
support. Fixed 32-unit solid cube, bottom-center origin; no loot/destruction or
physics/character detour. Mesh/PNG stay local; actual texture provenance required.
See [crate import](crate-import.md) for exact Blender 5.3 keys, source/export paths,
one-line import, editor placement and existing-runtime updates including game
DLL/daylight BSP. Pending actual local export and Windows texture/UV/collision
check; don't claim screenshot alone imported. Ground follows this one-crate pilot:
quiet earth + sparse pebble/root + worn path, native128 Material Maker/no PBR;
seamless alone does not prevent repetition and TrenchBroom has no auto-randomizer.

### Crate adjusted-color export

PR #23 merged with user approval. User's Blender material has an image feeding
Brightness/Contrast (-0.020 / 0.100) before Principled Base Color, and wants that
adjusted result. Save-source-image is insufficient: use temporary Cycles Emit
bake of adjusted color to a separate opaque sRGB PNG, without baking lighting
or applying view transform twice. Preserve saved original blend/material and
source image; restore the saved blend after saving bake. No runtime fullbright.
Source is named crate1_64.png (actual dimensions not confirmed). Crate-only
importer now accepts 64 alongside larger sizes, avoiding forced upscale; sword
default limits unchanged. Guide: [baked crate color](crate-baked-color.md).
Actual Blender bake/mesh export and local crate placement remain pending. Ground
remains next after this one prop, not a character or general material detour.

### Crate import failure and scalable editor placement

User's import reports generic finite-vector rejection; actual JSON values are
not yet available. Added standalone read-only field-range audit and contextual
triangle/corner/field errors without modifying or silently clamping UVs. Do not
assume the cause or demand another bake/export until audit evidence.

User explicitly wants scatterable placeable TrenchBroom objects and scaling.
The existing crate entity is now model-preview enabled; derived editor files
must be copied into its fixed asset path. Add crate_scale choices 0.5..4 in half
steps with matching network model/collider scale and conservative yaw boxes.
Only static uniform scaling; no general arbitrary model loader, nonuniform
stretching, breakability, auto-scatter or movement prediction detour. Save/load
restores visual scale from existing saved collider height before relinking;
no save format change. Legacy nonextended protocols retain scale1 for visual/
collision agreement. Actual failed mesh and editor/gameplay checks pending.
See [crate placement/audit](crate-placement-and-audit.md). Ground remains next.

### Crate audit confirms repeat-UV importer mismatch

Image158: 12 triangles, correct base bounds, UV U about -0.984..1.984 and V
-1.971..1.987; former atlas-only audit reports18UVfailures. Treat as real repeated
tiles, not float epsilon or bad artwork. Existing Blender source uses Repeat;
engine IT_SKIN already uses GL_REPEAT. Extend crate-only validation/encoding to
bounded +/-8 UVs preserving signed tile offsets; never modulo/clamp individual
corners. Retain old 0..1 output bytes and sword default limits. Same local JSON
and baked PNG can be retried after approved update, no re-bake/export/cleanup.
Local six-face bake appearance and Windows import/scaling still pending. PR25
contains this diagnosed fix along with scaling/editor preview; no new PR needed.


### Crate accepted; brown-earth ground preparation

PR #26 merged after explicit approval. The user confirmed runtime crate scale,
collision and texture appearance after enabling game protocol extensions in the
isolated host configuration. Preserve the accepted crate art/placements and
character. The mirrored-looking sky report is noted separately, not silently
addressed by the ground milestone.

Next is a quiet original 128x128 Material Maker 1.8 brown-earth base, followed
by compatible restrained pebble/root and worn variants. The new read-only
`tools/audit_ground.py` previews self-repetition and every ordered cross-join
for up to three native-resolution opaque PNGs. Edge deltas are diagnostics,
not seamlessness or art-quality approval. No source recoloring, palette change,
renderer feature or automatic map/variant distribution is introduced. The
existing verified WAL/TGA importer and runtime staging remain the delivery path.
No actual user earth graph/PNG is present in this checkout; final artwork and
Windows ground acceptance remain pending. See [brown-earth ground](brown-earth-ground.md)
for the beginner recipe, audit/import commands, small floor-patch test and rollback.


### Darker earth source selected as v1

The user supplied `earth_base_v1.png`, choosing the darker clump/grain version
as v1 and explicitly scrapping the earlier lighter attempt. Do not name the
selected material v2. Keep `imported/earth_base_v1` as the intended import name.
The supplied image is opaque native 128x128; mean self-wrap RGB jumps are 3.93
horizontal / 5.68 vertical versus interior means 4.96 / 4.96. These diagnostics
are comparable to internal grain, not automatic seamlessness approval. No
source repaint, palette or engine change. The actual editable graph was not
supplied, and in-game floor-patch appearance remains pending. The ground guide
now records the darker instructed recipe, source hash and exact next local
import/test steps. No binary/source image is committed.


### Opt-in anti-repetition ground prototype

After fixing the floor material assignment, the user confirms earth is present
but requests less uniform/cartoonish repetition and finer features, and is
experimenting with their own ground photographs. Add default-off GLSL sampling
for one exact material name on opaque upward static-world surfaces only. Four
smoothly blended offset/quarter-turn samples, explicit rotated mip gradients,
world XY projection and bounded broad value variation disrupt obvious repeats.
No mirrored sampling, source repaint, palette, sky, character, crate, gameplay
or collision changes. Original UV rendering remains the immediate rollback.

The first preview selects `imported/earth_base_v1` only through an explicit cfg;
newly staged runtimes include but do not auto-execute it. Photos use separate
versioned imports, diffuse/even lighting, self-tileable edits and area-downsampled
128px exports; keep original camera files. This cannot create missing image
detail, guarantee zero repetition, or compensate for baked photo shadows. Four
texture reads and blend softening need visual/performance acceptance on Windows.
See [ground prototype](ground-antitile.md) for exact update/A-B/rollback commands.
Diagonal static-prop collision is a noted separate future milestone.


### Accepted ground scale and dirt_2 comparison

The user reports the anti-repetition effect working well, accepts scale .75,
and requests automatic startup plus a new `dirt_2` texture before photo work.
The supplied PNG is opaque 64x64 (not 128); preserve its native size and import
as `imported/dirt_2` without overwriting earth v1. Edge diagnostics are comparable
to internal grain, not a guarantee of finished art. The new source looks less
strongly patterned, but its own in-game appearance is not yet accepted.

The isolated shared client config now executes the ground preset at startup
for an exact whitespace-separated list of both earth_base_v1 and dirt_2. Generic
engine enable/name defaults remain 0/empty; accepted numeric scale and nonfinite
fallback become .75. No wildcard/prefix selection, source upscale, palette,
photo, sky, character, prop or collision changes. Existing runtimes can add a
single exec line without replacing their local controls/host config. See
[dirt_2 comparison](dirt-2-test.md) for native import/editor/compile/copy steps.


### dirt_2 ground appearance accepted

The user confirms the new dirt_2 looks much better with anti-repetition enabled
and likes the texture a lot (screenshots 180–181). Preserve the native 64px source,
enabled effect, accepted .75 scale and unchanged .12 macro preset. Do not replace
it with photos or keep retuning the accepted look unsolicited. Original earth v1
remains available. This is local visual acceptance, not a new remote-co-op,
quantitative performance, motion-shimmer or independent startup test claim.
The next identified technical milestone is angled static-prop collision before
detailed exterior prop placement; accepted sky and character remain untouched.

### Compiled static crate hull and tighter player-contact checkpoint

PR #29 was merged with approval. Opted-in `misc_heathen_crate` entities now bake
matching yawed static solid/nodraw world brushes into a disposable compiler map;
the stamped visual entity is explicitly nonsolid, with no remaining entity AABB.
Original editor source, artwork, scale and ordinary mode-0 crates stay unchanged.
The user reports improved collision (screenshots 183–186), but wants closer
contact. These images do not establish full collision/save/remote acceptance.

The approved follow-up reduces the extended player footprint from 32x32 to 24x24,
sharing policy across server spawn/load and both movement/prediction APIs. It
keeps all vertical/view/camera dimensions, combat timers, art and accepted ground/
sky unchanged. Nonextended sessions retain 32x32. This is still a world-aligned
box, not mesh/capsule collision. The user authorizes merging this next verified
milestone without asking again, then testing the combined changes locally.
See [full update and test commands](player-collision.md); **both EXE and DLL**
need updating. Windows feel/visual and live remote acceptance remain pending.

### Player contact accepted; tiny crate tolerance and melee readability

After PR #30 the user says the player is OK, tolerating the placeholder model's
slight mesh overlap (screenshots 187–189). Preserve the 24x24 extended footprint;
do not shrink it again or alter the player art/camera. This is not blanket
jump/save/remote acceptance. The user requests only a tiny crate reduction and
clearer combat feedback before further development.

The follow-up insets compiled crate XY faces by .5 world units per side at every
scale, retaining bottom/top Z and source/model transforms. Generator version 2
forces receipt revalidation/recompilation. Legacy mode-0 crate boxes stay as-is.
A client-only pale blade swoosh follows the final hand-attached draw of the
fixed sword/axe slot; it is motion feedback, not a hitbox. A native server event
emitted only after actual HP loss triggers a fading 150ms white target overlay.
Existing red windup/blue stagger cues, allowlisted server damage/XP and attack
rules stay authoritative and unchanged. No new textures/models, source upload,
resource/stat rules, shader tuning or ground/sky changes. See the complete
[update and combined local test commands](melee-feedback.md). Visual strength,
edge feel, save/load and live remote acceptance remain to be checked locally.

### Feedback accepted; separate exterior slice

The user reports that the current result is perfect and requests continued
development. PR #31 is merged following acceptance; preserve the current crate
inset/player footprint, blade swoosh and hit pulse. Do not infer new remote,
performance or comprehensive save acceptance.

The next isolated checkpoint returns to exterior mapping: an original editable
`tpp_exterior.map`, not a replacement for the user's sandbox or a campaign rule.
It combines the existing accepted dirt/sky/crate slots with simple original rock
terraces, two broad 16-unit-step traversal routes, four co-op-ready spawn markers,
an optional overlook and an open manual combat clearing. No new gameplay logic,
auto enemy encounter, progression, camera or art changes. A read-only local art
preflight avoids silently substituting missing ignored assets. See the complete
[exterior slice update and test guide](exterior-slice.md). Local visuals, route
feel, camera clearance and live co-op remain acceptance boundaries.

### Exterior accepted; isolated authored encounter

The user says “everything is fine” after the exterior slice, then asks to
continue. PR #32 is merged following that acceptance. Preserve the quiet
`tpp_exterior` and all previously accepted camera/art/contact/feedback settings;
do not infer comprehensive save, performance or remote co-op acceptance.

The next small milestone is a separate `tpp_encounter.map`: unchanged exterior
world/starts/crates plus one silent upper-clearing volume and one dormant shared
sentinel. Crossing either stair arrival activates that preauthored entity only
when its supported destination is clear, with safe retries instead of a
telefrag. Activation is one-shot, does not refill health or reset progression
receipts, and adds no campaign/wave/reward/skill/tuning rules. Existing damage,
XP, loot and party-save policy remain server-owned. Saved callbacks append to
the ordinal table without shifting any old index. See the complete
[Windows authored encounter update and checkpoint](authored-encounter.md).
Local appearance, encounter feel and live save behavior await user testing;
no additional guest launch is requested for this checkpoint.

### Authored encounter accepted; safer map delivery

The user reports “everything is perfect,” requests autonomous continuation and
authorizes the next verified PR merge. PR #33 is merged; preserve the reported
local encounter result without extrapolating comprehensive remote/performance
acceptance. The immediate follow-up is map-only delivery tooling: shared build
receipt validation and atomic installation into the existing runtime, with a
read-only check mode. It never changes gameplay, art/configs or runtime binaries.
See [complete Windows commands and failure recovery](verified-map-install.md).

### Verified delivery merged; independent sheltered exploration route

PR #34 (atomic receipt-verified map installation) is merged under the user's
explicit next-PR authorization. Continued development adds a new independent
`tpp_exploration.map`: the accepted encounter's original world brushes/entities
plus 22 original brushes forming a sheltered third approach and raised eastern
viewpoint. Only this variant widens its one activation volume to include the
third landing; it still wakes the same single guard. No accepted map is edited,
no encounter reward/gate/quest/resource/class policy is added, and no art,
camera, collision or damage tuning changes. See [complete exploration update,
verified install and route commands](exploration-slice.md). New sheltered-space
camera/readability and local route feel remain a visual acceptance boundary;
future final art and class-tree values remain user-authored decisions.

### Exploration accepted; move from routes to a playable return loop

The user reports the exploration result is fine (screenshot 190), asks what we
are building, requests a plan and continued implementation, and authorizes the
next PR merge if needed. PR #35 is merged following acceptance. Preserve the
accepted camera/readability/route appearance and do not infer exhaustive live
save/network/performance acceptance from this local report.

The current sequence is **existing traversal/combat/loot → persistent camp
storage → reusable world interactions/shared quest state → home/farm/return
opening slice**. Final art remains user-authored; unresolved recipes, economy,
class trees and passive values are not silently filled in. The test maps are
isolated integration checkpoints, not separate finished campaign levels.

The next bounded inventory foundation is an empty map-authored shared healing-
draught chest, using the existing crate as a temporary unedited visual. One-item
server transactions conserve existing supplies, respect carried capacity and
nearby visibility, never heal/award/refill, and retain both carried/stored counts
in the existing party/level save codec. Storage is local to a saved level, not
a new cross-map hub database or final rare-item ownership policy. `tpp_camp.map`
adds one empty chest to the accepted layout without changing an accepted source
map or any route/combat/sky/ground tuning. See the full [plan, Windows update and
storage checkpoint](camp-storage.md). Live menu/save/transfer behavior remains
the local checkpoint for this newly added feature, without a guest launch demand.

### Camp transfers work; live save/load failure blocks acceptance

The user confirms deposit/retrieval worked but reports zero draughts after a
post-deposit save/load, including after restarting (screenshots 191–193). Do not
accept/merge PR #36 or advance to interactions/quests on that basis. Preserve the
named save; do not overwrite it, fabricate replacement goods or alter accepted
art/collision/UI placement to disguise a persistence issue.

The complete native engine restores storage with default flags. A reproduced
failure path is `sv_noreload 1`: explicit load silently bypassed ReadLevel and
left fresh world contents alongside restored player state. The engine now
requires world restoration for normal loads regardless of that revisit flag,
and fails clearly if the archive is missing. Ordinary revisit/level-start policy
is retained. This path matches the symptom but the user's Windows flag/file
contents are not yet confirmed. A read-only named-save inspector and full
engine save/load/process-restart regressions replace reliance on field-codec
tests alone. See [preservation, exact update/recovery commands and limits](storage-save-recovery.md).
