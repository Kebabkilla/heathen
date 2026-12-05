# heathen
code for the heretic 2 game inpsired in id tech engine - with more rpg elements

## Development baseline

Q2PRO engine and bundled game sources are now included. See [UPSTREAM.md](UPSTREAM.md)
for the pinned source revision, Windows build steps, verification limits, and
camera architecture notes. The original upstream README is preserved in
[README.q2pro.md](README.q2pro.md); upstream build prerequisites are in
[BUILDING.md](BUILDING.md).

This is currently an unmodified engine/game baseline, not yet an asset-independent
standalone game. No Quake II retail assets are included. See [LICENSE](LICENSE)
for the engine/game license.

## Level editor

Start with the [Windows TrenchBroom guide](doc/trenchbroom.md). The repository
includes a minimal [game.fgd](game.fgd) and an original
[test-room source](mygame/maps/tpp_test.map). Then follow the
[original blockout assets and map compilation guide](doc/map-compilation.md)
to generate the texture/palette and build the room with ericw-tools. Generated
assets and compiler output are ignored; only their source tools are tracked.
For the next diagnostic step, see [First standalone Windows launch](doc/first-launch.md):
original font/player placeholders and a fresh ignored runtime staging folder.
The user has verified Windows startup, camera preferences and basic local
two-client co-op, including reconnect and a same-map transition. This is still
a diagnostic runtime, not production art, complete co-op gameplay or RPG persistence.
After the first launch, follow the [shoulder-camera diagnostic](doc/shoulder-camera.md)
to test the client-only lateral camera offset. It does not implement combat aim
reconciliation or animated player art. The selected 80/20/16 defaults and archived
per-player preferences are recorded in [Camera options](doc/camera-options.md).
The first translucent live-preview slider menu is now implemented; follow the
[Camera menu build and Windows acceptance guide](doc/camera-menu.md) to test it.
The user verified Windows sliders, Apply/Cancel, saving and co-op menu isolation;
held-input release and basic wall/column/extreme-setting checks also passed. The
[camera collision checkpoint](doc/camera-collision.md) adds actual sweep-helper
regression coverage and a short manual wall/column checklist without changing
camera behavior. New runtime snapshots also include an
[original crouched placeholder pose and small locomotion cycles](doc/player-poses.md).
The crouch/pole correction and locomotion cycles passed Windows checks. The next
[stepped player-animation preference](doc/player-animation.md) passed the Windows
visual comparison: pose smoothness changes, while travel speed/motion stay the
same. It does not disable network movement interpolation. The next
[eye-ray aiming diagnostic](doc/aim-debug.md) is opt-in, client-only and non-firing;
it distinguishes player-eye direction from camera framing. The user confirmed
basic Windows world/perspective response; detailed obstruction/local-toggle
checks remain. Combat clips and final character art remain future work.
To author your own test area, follow the [sandbox map workflow](doc/sandbox-map.md):
Save As a separate map and compile/stage it with `--map`, preserving the baseline.
An [original starter texture set](doc/starter-textures.md) adds eight generated
64x64 grayscale materials, plus instructions for fixing missing stair materials
and preparing pixel-style photo/generated art. Fresh snapshots use a plain
player skin instead of the checker placeholder; Camera Escape/Cancel now returns
directly to gameplay, discarding unapplied edits. The user reports the updated
map/materials working. The black player was traced to the renderer's paletted-skin
background flood fill: a [minimal generated-skin fix](doc/player-skin-fix.md)
preserves gray through the actual cleanup function; the user confirmed the black
silhouette is fixed on Windows (final shading remains unfinished).
The [Material Maker sky guide](doc/sky-art.md) focuses on a cloud/noise/color graph,
starting with a 128x128 art study, then panorama/cube export and the separate
staging/FGD work needed before opening sky views.
The next [server aim check](doc/server-aim-check.md) is host-gated and non-firing:
it reports authoritative eye intent and fixed sample-muzzle clearance without
changing weapons, damage or prediction. User screenshots confirm the basic
Windows clear and near-wall blocked cases; remaining live checks are documented.
A [PNG texture importer](doc/custom-textures.md) now produces low-resolution
WAL/color-TGA pairs and receipt-validated staging without changing the shared
palette or source image. The user confirmed the first square import's in-game
color (grayscale editor preview is expected). The importer now also preserves
1:2/1:4 tall or wide aspect ratios: `--size` selects the short edge, e.g. 64x256
for a 1:4 cliff. The supplied mossy square and packed-square cliff art were
exported at 128x128 / 128x512 respectively; the latter uses the new explicit
`--aspect 1:4` override. Default imports never change source aspect. These new
materials still need Windows visual acceptance; existing imports remain usable.
The newer native-128 mossy source is also exported separately as
`imported/mossy_stone_native128`; its color TGA preserves every source RGB pixel.
The guide includes the pending side-by-side test and explains silent filtering
assignments versus querying `gl_texturemode`.
Use the [two-client co-op smoke test](doc/coop-smoke-test.md) to check a
local host and join-only guest with separate saved camera settings. Optional
[FPS/ping diagnostics](doc/performance-diagnostics.md) help separate two-window
rendering load from remote-movement/snapshot behavior without changing netcode.

Next development diagnostic: [orientation readout](doc/orientation-debug.md)
(`cl_orientdebug 1`) compares pre-camera client aim, captured body yaw and
horizontal snapshot movement without altering turning or prediction. The
[sky-study test](doc/sky-study-test.md) adds explicit six-identical-face registration,
validated staging, FGD sky keys and a sky marker; seams are expected, final sky
art is not claimed. Windows screenshots confirm sky loading and stationary
orientation; the user also confirmed the movement readout responds as expected.

Next opt-in experiment: [local body-turn preview](doc/body-turn-preview.md)
(`cl_bodyturnpreview 1`) adds a soft idle yaw cone and bounded catch-up turn
without changing aim, camera, physics or remote-player poses. Default remains
off; whole placeholder mesh only, not split torso/legs. The user confirmed the
local turn behavior and debug values work on Windows. Remote synchronized pose
and final player lighting are not claimed.

For the remaining bright-player investigation, use the
[one-shot player lighting report](doc/player-light-debug.md)
(`gl_playerlightdebug 1`) in a solo third-person test: capture shadow and bright
positions without changing lighting settings. It reports existing sampled/base
RGB, selected skin and relevant settings; no lighting fix or global tuning is
applied. Windows bright/shadow reports were received. The resulting
[placeholder hard-edge normal correction](doc/placeholder-normals.md) fixes
all-up vertex normals without changing skin albedo or global lighting. The user
confirmed correct face shading on Windows; bright-room saturation remains visible
and is not claimed fixed.

Next opt-in visual prototype: [yaw-only split body](doc/split-body-preview.md).
With `cl_bodyturnpreview 1` and `cl_splitbodypreview 1`, the local generated
placeholder's torso follows aim while legs use the accepted turn controller.
This is a disposable MD2 draw adapter, not the required format for final custom
characters. Turn logic is reusable; final rigs/animation mapping still need
asset-specific authoring and a production animation path. The user accepted the
local preview on Windows; remote synchronization and production rig support
remain outside this prototype.

The next default-off experiment is [four-way leg motion](doc/leg-motion-preview.md)
(`cl_legmotionpreview 1`, in addition to both body/split toggles). Grounded snapshot
velocity selects forward/back/left/right lower pose banks with hysteresis and
bounded leg-facing adjustment; torso remains aim-facing. No input/prediction or
remote-pose changes. The user confirmed the requested local movement checks
are correct on Windows; remote synchronization and production animation quality
are not inferred from that acceptance.

Co-op foundation after merged PR #7: [server-owned pose baseline](doc/server-pose-baseline.md).
Host `g_posecheck 1` enables private per-player pose planning from actual server
inputs; `cmd posecheck` reports connected slots to the requester. Shared turn math
preserves the accepted client preview. This does **not** transmit/render remote
split poses by itself, and does not repurpose aim-facing network angles. Windows
host/guest reports confirm separate slots and moving-player isolation. The
separate transport/remote draw milestone is described below.

The next opt-in step is [live remote split rendering](doc/remote-pose-preview.md):
host `g_posebroadcast 1`, updated observer `posefollow 1`. A versioned, bounded,
unreliable private side-channel supplies server leg yaw/bank; ordinary entity
angles remain aim-facing. No traffic to unsubscribed clients, no movement changes.
This is generated-placeholder/live-only (not standard demo/MVD support or a final
character protocol). The user accepted the basic Windows local/remote preview
behavior after confirming the separate controls. For your own character,
`bodypreview 1` now enables all three local preview switches together;
`bodypreview 0` disables them, and `bodypreview` reports individual states. This
local-only shortcut does not subscribe to remote poses or change the host gate.

## Camera-first combat direction

The selected gameplay aim contract is now **camera-first**: the center ray chooses
intent, while the game DLL must validate attacks from the character with normal
obstruction and reach rules. Independent leg facing does not redirect attacks.
The [camera-first targeting checkpoint](doc/camera-first-targeting.md) adds a
host-gated, non-firing `cameraaimcheck` and an optional `cl_cameraaimdebug 1` cyan
center marker. The server reconstructs the camera from bounded preferences and
current authoritative state; clients do not submit camera positions/hits/targets.
This is not playable melee yet and does not change existing stock weapons.
Windows close-target and pillar-obstruction checks passed: the camera can see an
entity while the separate character path remains blocked by the pillar. This
does not yet establish damage or melee reach; accepted pose checks need not be
repeated.

The next [dummy-only melee test](doc/melee-test.md) adds host `g_meleetest 1`,
`cmd meleetarget` for bounded runtime fixture placement, and updated-client
`meleetest` for a short character-origin sampled swing toward camera intent.
Fixed 25 damage / 0.6-second cooldown, once per dummy per swing, through the game
DLL's existing damage path. Players/monsters/props are ineligible; walls and
players still block samples. No map edit, shipped attack binding, weapon art,
melee animation, XP or final combat balance is included. The user accepted the
basic Windows dummy test: initial misses, 75 HP after an in-range hit, visible
impact particles and disappearance after further hits. Full latency/save-load/
production-combat coverage is not inferred; the earlier targeting check remains
accepted.

After merged PR #9, [timed melee mode 2](doc/timed-melee-test.md) adds server-tick
windup/active/recovery and whole-swing deduplication while preserving the accepted
mode-1 test. It commits camera-converged direction at request time, traces from
the current character eye on each active tick, and cancels on discontinuities.
Host `g_meleetest 2` is explicitly experimental; no movement lock or final weapon
animation is added.

For the timed test, host `g_meleearcdebug 1` optionally draws short-lived,
server-clipped sample centerlines using the engine's existing asset-free beam
effect. Default off; geometry only, not weapon art or hit confirmation. The user
accepted basic Windows mode-2 sample-line visibility and a single 25-damage hit
across the timed window; mode 1 remains accepted.

## Model authoring/import direction

See [custom models and Blender workflow](doc/custom-models.md) before replacing
placeholder art. The engine loads MD2/optional MD3 and has an MD5 skeletal
replacement path, but not a direct Blender/FBX/glTF importer or a finished layered
character controller. Keep a licensed, editable Blender master and validate one
small isolated export before producing a full animation set. Arbitrary models
are not currently registered/staged automatically; do not overwrite the reserved
generated player/split meshes.

Blender **5.3** is the user's reported authoring version. Modeling instructions
must be complete-beginner, texture-guide style: exact shortcuts/menu actions,
plain definitions, expected results and undo steps. Start with the
[first sword exercise](doc/blender-first-sword.md), without installing exporters
or changing game assets. Art practice is optional and does not block development.

Training-fixture cleanup now also works after the host disables the melee gate
(`cmd meleetarget clear`, after the current attack/cooldown). Disconnect removes
only that player's runtime dummy, keeping other players' and map-authored
fixtures. Attack/damage behavior is unchanged.

The next defensive foundation is an opt-in [dummy frontal guard](doc/dummy-guard-test.md).
Host `g_meleetestguard 1` blocks training-swing contacts within +/-60 degrees of
the dummy's facing; side/rear contacts remain damageable. Blocked contacts are
consumed once per swing and reported separately, without calling the damage
path. Defaults off; no player blocking/damage or movement changes. Basic Windows
front/rear guard behavior is accepted: damaging contacts reduced HP to 75/50,
then a confirmed front block preserved HP 50 (`hits=0 blocked=1`). Prior
unguarded melee remains accepted; no repeat baseline or guard check is needed.

## Static sword art pipeline and game preview

The [complete beginner sword follow-up](doc/blender-sword-to-game.md) now covers
UVs, pixel painting, saving the image, export, import, staging and viewing the
actual textured mesh in-game. `tools/blender_export_sword.py` exports selected
static Blender meshes to bounded JSON; `tools/static_model.py` converts/registers
one MD2/TGA sword pilot with source hashes and author/license notes. No third-party
Blender add-on or game dependency is required. Blender 5.3 UI/export remains
unverified here (the optional Blender API smoke check lacks sandbox system libs).

Fresh staged runtimes include an original fallback sword, or explicitly stage
the validated custom pilot at `models/heathen_sword/`. Host `g_swordpreview 1`
enables `cmd swordpreview` and `cmd swordpreview clear`. This creates a replicated
non-solid art prop, one per requester, cleaned up on disconnect. No held weapon,
pickup, animation, damage or change to player/split models is implied. See the
[code/preview checkpoint](doc/sword-preview-test.md); no art completion or repeat
of accepted guard/melee tests is needed before further development.

## Grounded training knockback

Host `g_meleetestpush 1` optionally gives surviving, actually damaged dummies a
bounded ground shove (120 units/s initial speed, 36 units maximum on level clear
floor). Full-box sweeps stop at blockers and require walkable world/brush support;
no player motion, stock physics/weapon change, launch, sound or new asset. Guarded
contacts produce no new impulse. Default off; see [rules and automated coverage](doc/dummy-push-test.md).
Development does not wait for this optional Windows smoke check.

Host `g_meleetestalternate 1` optionally alternates successive completed timed
attacks between forward and return sample order. It snapshots the choice per
attack, preserves the same nine directions/reach/timing, resets on cancellation
and keeps player sequences independent. Default off, no automatic attacks or
animation/damage bonus. See [alternating sweep rules/tests](doc/alternating-melee-test.md).

## Selectable imported sword (equipped prototype)

The user reports their original Blender sword is now imported/visible. The
[next equipment milestone](doc/sword-equipment.md) adds **Escape → Equipment →
Select sword / Unarmed / Restore stock weapon**, per player. Host
`g_swordequip 1` enables the option; `g_meleetest 2` enables its primary-attack
timed training swings. The registered sword is held at a temporary placeholder
hand anchor and visibly sweeps; normal +attack binds need no replacement.
Unarmed suppresses stock firing; Stock restores the previous weapon. No persistent
inventory/pickup or player damage is added. This is not skeletal animation or
mesh-driven collision, and held first-person rendering remains deferred.

Fresh staging explicitly prints `registered custom pilot` or `generated fallback`;
check it before launching so the user's existing sword is used. No re-export
is required for an already registered pilot. The new held attachment/primary
routing now have user-confirmed local/remote sword visibility; prior guard/pose
baselines remain accepted.

## Stable grip and repeatable sword practice

The [combined practice update](doc/sword-practice.md) anchors the sword to the
exact rendered upper body/hand instead of independently interpolating the held
prop. **Escape → Equipment → Start/reset sword practice** places an owned target,
shows hit/block/miss and remaining-HP feedback, and safely restores a destroyed
target after a short delay. Each player can start/stop their own session; host
`g_swordequip 1` and `g_meleetest 2` remain required. The guest menu never changes
server cvars. Movement prediction, authoritative reach/damage and existing art
are unchanged. The guide provides **one** Windows update and combined live check
for both the reported movement jitter and the completed practice-loop milestone.


## First hostile co-op encounter and active sword defense

The [combined combat update](doc/sentinel-combat.md) adds default **left-click
attack**, a sword grip/upper body that follows look pitch, and an original
150-HP **sentinel**. Enable host `g_sentinels 1` alongside equipment and timed
melee, then use **Equipment → Start sentinel encounter**. It approaches visible
live players, telegraphs a committed strike in red, and can be dodged, blocked
with **right-click**, or briefly staggered by a fresh timed **parry**. Either
co-op player can defeat it with six sword contacts; sword friendly fire remains
excluded. A minimal health/control strip works with the old test HUD hidden.

This is a bounded open-floor combat slice, not navigation AI, final animation,
stamina balance, loot or persistent progression. The guide bundles one Windows
update/checkpoint; the user has already accepted stable held-sword movement.


## Character progression foundation

PR #10's combat checkpoint is user-accepted on host and client and merged.
The [next character milestone](doc/character-progression.md) adds host-owned
Warrior/Rogue/Mage identity, shared nearby sentinel XP and derived levels.
Might/Fortitude/Technique and their temporary point budget have been removed. Host `g_progression 1` opts in; **Escape →
Character** shows status and choices. Character identity is groundwork: distinct
class ability kits and persistent account/inventory systems are not claimed.
Progress survives co-op respawn, map travel and host saves, not unauthenticated
slot reuse. **The save format changes: start a fresh snapshot rather than
loading a pre-progression save.** Accepted controls/art/prediction remain unchanged.


## Consolidated game design and Rogue evasion

The [English design baseline](doc/game-design.md) consolidates the campaign,
mentor/ending arc, classes, equipment, traversal and the user's explicit
corrections. It separates decided requirements from optional recommendations and
open resource/portal questions; the roadmap does not claim future systems exist.

The [Rogue evade milestone](doc/rogue-evade.md) adds host-opt-in `g_rogueevade 1`
(with progression enabled): a fresh right-click gives a short, deterministic
sentinel-melee evade window with a cooldown and server-acknowledged HUD. Warrior
block/parry is unchanged. This was the timing groundwork; the current directional
roll and Mage repulsion update below extends it, without adding a final resource
economy or general damage immunity. Progression saves
remain compatible at version 9 / 0x101. The guide includes one Windows update and
save-transfer procedure.


## Current combat launcher defaults and attack commitment

The [commitment update](doc/attack-commitment.md) makes a sword swing step slightly
forward and commit movement through recovery, using shared server/client Pmove
rather than a server-only freeze. After the damaging phase, a fresh secondary
input can cut the animation into block/parry or ready Rogue evade, but cannot
restore walking or permit another attack before the original swing ends.

Fresh staged launchers now enable the accepted combat/progression/body-animation
systems and equip the sword automatically. Encounters are deliberate menu actions;
no enable-command checklist or automatic enemy spawning. Stored camera settings
are untouched. Use matching updated engine/game builds for participants; no
routine guest launch is required. The guide covers save transfer and compatibility.

## Directional roll and Mage repulsion

The [current class-defense update](doc/roll-and-repulse.md) makes the Rogue tumble
and move in held WASD directions, defaulting backward with no movement input.
The body rolls without spinning the camera; shared Pmove preserves collision
and prediction. The 0.6-second roll retains only the original 0.3-second evade
window and 1.2-second cooldown. A ready grounded roll can replace late sword
recovery, but cannot enable an early next attack.

Mage right-click now repels one nearby visible sentinel with collision-safe,
floor-supported displacement and a short attack interrupt. Its 2-second cooldown
does not grant damage immunity or Warrior block. Fresh launchers enable both
class defenses; no new map entity, asset import or console setup is needed.
The linked guide uses the main launcher only and records tests and prototype
limits. Full class kits and resource costs remain future work.


## Neutral starter weapon variants

PR11 is merged. The next [starter-weapon milestone](doc/starter-weapons.md) adds
explicit server-owned definitions and an original generated **axe**, selectable
from Equipment. Sword behavior is preserved. Axe has a shorter reach, wider fan,
later contact, longer recovery and no initial forward step; the HUD names the
selected weapon. Neither weapon gains player damage or guard breaking.

Both neutral starters retain the current class defense and predicted movement
commitment. Specialist class equipment is not unlocked. Staging adds axe art in
an isolated model/skin slot without modifying the user's custom sword or map.
Equipment remains transient across spawn/map/load; saved character progress is
unchanged. The linked guide contains the main-launcher-only update procedure,
prototype balance and automated verification. Resource costs remain undecided.


## Mage resource prototype

The user-approved [Mage-resource update](doc/mage-resources.md) makes repulsion
spend **Concentration**, with **both Mana and Concentration** restoring passively
only up to 10% capacity. Initial tuning: 100-point pools, 10 points per successful
push, +1/second below 10. Misses retain cooldown without spending points; empty
pools do not grant a free recovery cancel. Melee, Warrior guard and Rogue roll
remain resource-free. Mana is a saved/displayed reserve for future offense.

Save schema is now **10 / 0x102**, with explicit readers for the immediately
previous **9 / 0x101** progression saves. New saves preserve zero/partial reserves;
respawn does not refill from an old co-op snapshot. Back up old runtimes/saves and
do not downgrade new saves. The guide records limits, tests and the usual
main-launcher-only update. No guest launch or map rebuild is required.


## Shared loot and healing supplies

The [first inventory loop](doc/loot-and-supplies.md) adds original sentinel loot
bags and **Escape → Inventory** actions to inspect, collect and use healing
draughts. Shared bag contents can only be claimed once. Each player carries up
to nine draughts; one restores up to 25 HP without exceeding maximum health or
canceling attack/roll recovery. Drops and pickup are floor/range/visibility checked.

Supplies persist per player; bag contents persist in saved levels. Current saves
are **11 / 0x103**, with readers for both **9 / 0x101** and **10 / 0x102**.
The original character data and exact Mage reserves are preserved. Old runtimes
and saves should remain backups; do not downgrade new saves. The generated bag
uses an isolated runtime model/skin slot; no map rebuild or guest launch is needed.
This is not yet crafting, shops, storage, an equipment grid or online accounts.

The user also confirmed: **Rogue rolling stays cooldown-only**. No Focus charge
or separate Rogue Stamina pool was added. Shared prototype ranks are now retired;
the [progression guide](doc/character-progression.md) records the future descending
skill-tree layout and passive bonus every three points in a tree. No replacement
stats, spendable points or invented trees have been implemented.


## Free skill gameplay test: Defender and Acrobatics

[Review and main-window gameplay guide](doc/skill-gameplay-test.md): Warrior starts
with block only; free per-player test selections unlock Parry and then a short
hold-attack-after-parry Shield Bash. Rogue Dodge is an early Acrobatics unlock,
with test tiers of 1/2/3 sequentially recharging charges and longer i-frames. The
original generated shield is cosmetic. No XP is spent, no permanent skill economy
is invented, and test choices reset on respawn/map/load. Shield Run awaits its
Weapon Master prerequisite; the full Defender/Weapon Master/Berserker trees
remain user-designed work in progress. Live gameplay acceptance is not claimed.


## Hero-model handoff and seamless sky work

The user accepted the first skill gameplay slice after PR #12 merged. The local
PS1-style hero is the next character candidate, not an imported runtime asset yet:
[exact Blender copy/report/file steps](doc/hero-character-import.md). The new
non-destructive report identifies rig, materials, textures and existing clips
before choosing a real player/two-player-shirt/enemy/animation adapter.

[Seamless sky guide](doc/seamless-sky.md): proper panorama projection, validated
per-face staging, and an opt-in two-layer animated cloud/parallax shader preview.
Normal launchers keep the existing look. Original panorama/character files,
licenses and live art/GPU acceptance remain separate from source/build tests.


### Local single-pose character audition

[Blender export → test-only MD3 preview](doc/character-pose-preview.md) now supplies
one deterministic local pose export and explicit `--character-preview` staging.
`character_preview` / `character_preview clear` draw/remove one local non-solid
appearance model; no player/enemy replacement or gameplay state is changed.
Borrowed test art stays external and is excluded by default. Final models,
textures and sounds must be hand-made by the user. Actual Blender-scene export
and Windows/GPU appearance acceptance remain pending, not inferred from tests.


[Next local rig-animation pilot](doc/character-animation-preview.md): create a
short arm-bend loop on a separate Blender copy, export fixed-scale frames, and
use `character_preview play`, `pause` or `rewind`. This stays a non-solid test-only
audition, not a playable character replacement or runtime skeletal controller.
The accepted character geometry/texture, including the chest, stays unchanged.


### Current art priority: sunny/stormy sky, then earth and exteriors

The user accepted the local animated character preview; keep that model unchanged
and pause character expansion. The [sunny/stormy sky guide](doc/sunny-stormy-sky.md)
uses the user's two original square cloud PNGs with a deterministic dome importer,
not six repeated faces or a stretched panorama. It retains source colors, verifies
regenerated assets during staging, and provides explicit sunny/stormy preview
configs. The user's local map will choose sunny after visual acceptance. No local
map geometry or normal launch defaults are silently replaced. Brown-earth ground
variants and a small sealed exterior blockout are next.


[Sky preview correction](doc/sky-preview-corrections.md): restore cached legacy
face pixels when switching a shared cubemap; optional `--smooth` v2 dome exports
remove ordered horizon stipple and soften source edges without altering originals
or wall/model filtering. V1 remains reproducible. Background comparison is static;
procedural wind/parallax must be explicitly enabled and is not animation of the
painted PNG. The user's sky is not accepted yet; brown-earth/exteriors remain next.

### Accepted exterior / authored encounter checkpoints

The separate quiet `tpp_exterior` and one-guard `tpp_encounter` slices are
user-accepted. See [the encounter guide](doc/authored-encounter.md) and the
[receipt-verified, map-only Windows update workflow](doc/verified-map-install.md).
These do not replace the sandbox or the accepted art/camera/contact settings.

The subsequent [sheltered exploration variant](doc/exploration-slice.md) adds an
optional third approach and raised eastern viewpoint on a new map name. It is
an independent local visual/route checkpoint, not a replacement for either
accepted slice or a new quest/reward system.

### Current playable-loop step: camp storage

After the exploration checkpoint was accepted and PR #35 merged, development
moves from route blockouts toward a return-to-camp loop. The
[plan and shared camp-storage guide](doc/camp-storage.md) covers empty storage,
server-owned one-draught transfers, existing party/level saves, and complete
Windows update/menu/test commands. `tpp_camp` adds one chest without changing the
accepted routes or art; this is not a cross-map hub database or final chest mesh.

PR #36 is merged and the user accepted the Windows load/retrieval check. The
original `camp_storage_v1` saved zero draughts; the subsequent
`camp_storage_probe_01` saved one and loaded/retrieved correctly. The exact cause
of the original zero count remains unknown. The historical
[save preservation and engine restore guide](doc/storage-save-recovery.md)
describes the reproduced explicit-load bypass and safeguard, not proof of that
original cause. Do not overwrite the old slot or invent replacement items.

### User-authored cobble test

The [cobble and masonry guide](doc/cobble-test.md) covers the user's native
128x128 art and the existing local import workflow; no user artwork is committed.
Windows appearance is pending, and the Material Maker graph has not been
inspected. The opt-in [surface and sandbox encounter guide](doc/sandbox-surface-and-encounter.md)
describes UV-based wall/floor anti-repetition, a read-only runtime preflight,
and placing existing guard, trigger and storage entities in the user's sandbox.
