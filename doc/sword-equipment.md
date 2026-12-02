# Select, hold and swing the imported sword

**Latest development batch:** [hostile co-op encounter + block/parry](sentinel-combat.md)
includes default mouse controls and the look-pitch fix, in one combined update.

**Current combined update:** use [stable grip + repeatable practice](sword-practice.md)
for the latest single Windows update/checkpoint. The original equipment instructions
below are retained as implementation history.

The user reports that their beginner sword is imported and visible in-game.
This milestone adds actual **per-player selection and a held sword**, rather
than only the earlier stationary art preview. It uses the exact same registered
`models/heathen_sword/model.md2` and skin. No re-export/reimport is needed if the
existing validated local pilot is still registered.

This is an opt-in equipment/combat prototype. No inventory item, pickup, XP,
permanent character loadout, player damage or general skeletal controller is
introduced. The mesh does not become a damage hitbox.

## Update and stage without losing your custom sword

Close both old game windows. In the normal Windows build prompt:

```bat
cd /d "C:\game projects\heathen" && git pull --ff-only && ninja -C build
```

Stop if that fails. The game has one additional C module but needs no new
external dependency or manual Meson option. Ninja handles the updated source list.

Keep your external `.blend`, PNG and exchange JSON backed up. Do not replace
player models or copy the sword over `players/male/weapon.md2`.

```bat
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-equip-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-equip-guest
```

**Check both staging outputs:** they should say

```text
Sword asset: registered custom pilot
```

That means the already registered import is validated and copied to the new
runtime. It is not modified or replaced in the source registry. The stage first
creates its own isolated fallback, then replaces only that staged copy with the
validated custom asset. The registry itself remains untouched.

If output says **generated fallback**, your import is not registered in this
checkout's `mygame\models\imported\sword_pilot`. A sword copied only into an old
runtime isn't automatically an import source. Keep that old runtime/art safe;
register from your original JSON/PNG using [the existing import instructions](blender-sword-to-game.md)
before staging another fresh suffix. No need to remodel the sword.

Both host and guest must use the same registered import. Existing snapshots are
never overwritten; if names exist, choose a new suffix for both stage and launch.
If the map receipt is stale, rebuild the saved map normally—no map edit is required
for equipment.

Launch host first:

```bat
start "" "C:\game projects\heathen\build-runtime-equip-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-equip-guest\launch-join.cmd"
```

## Enable on the host, select independently on each player

Host console:

```text
set g_swordequip 1
set g_meleetest 2
```

The first enables equipment, default off/unarchived. The second enables the
accepted timed **training-dummy-only** combat path. Merely selecting a sword
without mode 2 still lets you hold it; primary attack explains that timed mode
is required, instead of silently firing a stock weapon.

Close the console. Press **Escape → Equipment → Select sword → Resume**.
The other player chooses independently in their own menu. Console equivalents:

```text
cmd swordselect sword
cmd swordselect unarmed
cmd swordselect stock
```

The menu does not replace binds or camera preferences. It stays open after a
selection so you can choose Resume. The server prints the confirmed selection
in the console. Wait a moment for the acknowledged selection to reach the client
before clicking; an input made before acknowledgement isn't queued/replayed.

### Sword

- Hides the stock first-person gun and linked stock weapon while selected.
- Creates one non-solid, non-damageable held sword per player. It follows that
  player's placeholder right hand and aim-facing, not the feet's turn direction.
- Both players in the same visible area can see it. Each can select their own
  sword. The stationary `swordpreview` prop remains separate.
- With the normal **Mouse 1 / +attack** binding, each fresh press requests one
  camera-first timed swing. Holding doesn't auto-repeat. No rebinding is needed.
  If you replaced Mouse 1 in the past, use whichever key is bound to `+attack`;
  this code doesn't rewrite your bindings. `swordattack` is also a client console
  command that snapshots the applied camera preferences.
- Server validation remains authoritative: selected Sword, host gate, timed mode,
  living/connected player, strict bounded preferences, character path/reach,
  cooldown and active-window dedup. No supplied camera position/target/damage.
- Geometry follows the committed swing through windup, three active groups and
  recovery. It also follows the optional forward/return order and committed
  vertical aim. Turning the camera mid-swing doesn't redirect that attack.

### Unarmed

No held sword, stock gun display or stock firing. It does **not** add fists or a
punch attack yet. Existing inventory and stock weapon ownership remain intact.
This is a transient loadout override, not deleting the starting weapon.

### Stock weapon

Clears the held sword and restores the previous stock weapon display/thinking.
Release primary attack before switching back if you don't want a held button to
fire the restored stock weapon under its ordinary rules. Stock is always the
default, including when equipment is not enabled.

Selection is rejected while a timed swing is active, while a grenade is being
cooked, or while a stock weapon is in its firing state. Finish/release that
attack first; switching cannot be used to erase recovery or freeze a live grenade.

## Small new Windows checkpoint

Only the new selection/held-weapon behavior needs checking; do not repeat the
accepted camera/pose/front-guard baselines.

1. In third-person view, select Sword. Confirm it is **your imported sword** at
   roughly the right hand, not the stationary floating preview or grey fallback.
2. In the other player's view, confirm the first player also holds the sword.
3. Place a training dummy as before (`cmd meleetarget`), approach within reach,
   aim at it and press normal primary attack once. Expect visible sword motion
   and one timed hit, not a blaster shot. Initial HP 100 should become 75 when
   unguarded; a confirmed guard block preserves HP.
4. Select Unarmed: the sword should disappear and primary attack should not fire
   the stock gun. Select Stock weapon: the old stock display/behavior returns.

If the grip appears offset or the blade points the wrong way, show a side/front
screenshot of that **new held attachment**. The model isn't present in this
sandbox, so automated checks cannot determine the exact custom geometry fit.
Do not re-export at random or change collision/reach to fix a cosmetic offset.
The static lesson's expected origin is the grip center, blade +Z, width X,
thickness Y, with the exporter already multiplying source coordinates by 8.

Optional earlier combat features still work independently:

```text
set g_meleetestguard 1
set g_meleetestpush 1
set g_meleetestalternate 1
```

They are not needed to select/hold the sword and aren't silently enabled by it.

## Rendering and lifecycle limits

This is a **temporary transform attachment for the generated placeholder**,
not bone/socket skinning. The grip tracks the current server player origin and
upper aim yaw, with a crouched offset. Arms don't yet have a matching skeletal
swing animation. The single-frame sword is rotated through a sampled arc; it
isn't a sword vertex animation exported from Blender.

Authoritative damage remains the accepted 60-unit eye-origin collision fan,
not the visible tip. The temporary blade/arm pose can differ from that fan,
especially when aiming vertically. Optional collision lines remain the accurate
debug aid, not proof that the rendered blade itself is the hitbox. No camera,
foot-yaw, visual interpolation or imported-model size can extend damage reach.

The local third-person attachment gets only a cosmetic translation adjustment
for the existing predicted player position and uses the same body-fade factor.
No pmove/player prediction values are written. Remote players use ordinary
server entity interpolation. The owner's first-person sword mesh is deliberately
hidden: a proper first-person sword viewmodel is not implemented. Use accepted
third-person camera settings for the held-weapon check.

Death/spectator/invalid state, respawn, disconnect, map changes and load cleanup
remove the held attachment/reset transient selection. Saved stat markers restore
stock visuals during level load without saving equipment as inventory. Host
`set g_swordequip 0` also removes attachments, cancels selected melee and restores
stock at the next server update. Explicit `cmd swordselect stock` works with the
equipment gate off. Other players' attachments and art-preview props aren't
removed by your selection change.

## Implementation and verification

- `g_sword_equip.c`: selection, fixed-model attachment, transforms, cleanup,
  stock display restore and override predicate. No damage, collision or inventory
  mutation in this module.
- `g_cmds.c`: strict selection and equipped-attack commands; the latter delegates
  to the existing camera-first timed training-melee command.
- `p_weapon.c`: one opt-in early return prevents stock firing while overridden;
  the stock code path is unchanged when selection is Stock.
- Existing 32-slot player stats carry a private acknowledgement in slot 31 using
  magic values `0x4853`/`0x4855`. No new service opcode or packet layout. This is
  a private Heathen semantic extension, not generic stock-game equipment support.
- Client primary input only queues a preference request on a fresh press after
  Sword acknowledgement; ordinary button generation remains. The normal local
  command buffer is used, not the filtered server-stufftext buffer.
- Fixed-path held models use skinnum as an owner tag, stripped before drawing.
  An absent owner or local first-person child is hidden; ordinary skin/models
  and zero-tag art previews are untouched. Single-frame draws force frame 0.
- Menu/FGD document commands/runtime attachment rather than inventing a pickup
  or map-spawnable entity. Staging explicitly reports custom vs fallback.

Actual-C regressions cover selection/gates/arguments, stock suppression/restore,
right-hand/crouched anchors, independent players and yaw, committed forward/
return/pitched visuals, fresh primary edges, inactive/demo/repeat input, actual
camera request snapshots/validation, cleanup and renderer cosmetic translation.
Full suite/build/sanitizer results are recorded with the milestone. These do not
establish live Windows fit, latency, remote visibility or first-person support.

Verification for this milestone: **134 tests run, 133 passed, one optional Blender
API test skipped**. `ninja -C build` and the UI-disabled/variable-FPS build pass
without new compiler warnings. Selection/attachment/stock suppression, equipped
camera-validated attack, input/render and camera-snapshot harnesses pass ASan+UBSan.
The user's existing imported art is not available in this checkout and is not
modified or claimed as visually verified by these tests.

## Attachment follow-up (bundled update)

Screenshots 102–103/user report establish the imported sword is equipped and
visible to the second player. They do not establish a successful primary hit;
the user reported missing target-practice access and movement jitter.

The grip now uses the exact cached upper-body **render entity**, for local,
remote split and fallback body draws. Its origin/yaw and the generated right
arm's frame/backlerp offsets are evaluated together, rather than subtracting a
second interpolation of the parent from an independently interpolated child.
Idle blade yaw follows that same upper-body pose. Active blade angles retain
the committed server visual stroke; held frame 1 marks active, always rendered
as MD2 frame 0. The hand follows the current upper body while blade direction
remains committed. Per-pass cache invalidation prevents old POV/PVS/teleport
roots from being reused. No prediction, collision, damage or gait setting changes.

The Equipment menu now exposes repeatable practice start/reset and stop. These
are bundled with [the completed practice-loop milestone](sword-practice.md); no
intermediate Windows rebuild/checkpoint was requested. Automated regressions cover exact
cached roots, independent child-snapshot noise, torso yaw, smooth/stepped right
arm movement, crouch, remote owner presence and committed blade rotation.
Live movement-jitter resolution remains pending the combined update.

## Accepted movement / pitch and input follow-up

The user confirmed that the sword now follows the player normally and that the
practice checkpoint is fine. The shared launcher controls now bind MOUSE1 to
+attack by default. Split upper bodies retain the engine's normal one-third
look pitch; legs remain upright. The hand offset and idle blade share the exact
upper-body pitched basis, including remote interpolation. Active blade rotation
still follows the committed server stroke. No prediction or damage change is
made by the pitch fix; runtime re-staging picks up the default left-click bind.
