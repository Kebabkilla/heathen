# Committed sword attacks, defense cancels and launcher defaults

> **Accepted:** the user subsequently reported everything working. No repeat
> guest launch is requested. The [roll and repulsion update](roll-and-repulse.md)
> now lets ready grounded Rogue defense replace recovery with committed roll
> movement, adds Mage repulsion, and contains the current main-launcher guide.

The user accepted Rogue evasion (report and screenshot 113) and requested a
forward attack step, post-damage defense cancels and fewer console commands.
This checkpoint implements those changes. It supersedes the manual-enable
instructions in earlier combat/progression/evade guides for **fresh staged
Heathen launchers**. It does not merge PR11. The later user acceptance is recorded above.

## Attack commitment

The accepted 0.8-second sword attack keeps its existing hit timing:

| Base game ticks | Phase | Movement | Fresh secondary input |
| --- | --- | --- | --- |
| 0–1 | Windup | Small forward step, grounded only | Cannot cancel into defense |
| 2–4 | Damaging sweep | Committed, no ordinary walking/jumping | Cannot cancel into defense |
| 5–7 | Recovery | Still committed | Can cancel animation into guard/parry or ready Rogue evade |
| 8 | Complete | Ordinary movement returns | Normal defense rules |

The step starts with a horizontal velocity of 60 units/second along the accepted
attack direction, for at most about 0.2 seconds (roughly 12 units before collision
and fixed-point quantization). Looking around does not reverse the step. Normal
player-hull sweeps handle walls, slopes, steps and blocking players; there are no
direct origin teleports. The existing movement-driven legs provide the small step
while the sword plays its procedural swing; this is not a newly imported bespoke
root-motion animation.

Back/strafe/jump input cannot override commitment. Existing horizontal running
momentum is replaced at attack acceptance. Airborne attacks still fall normally,
but gain no horizontal flying lunge; deep-water attacks do not gain a grounded
step. Attacks cannot start over a native teleport, waterjump or landing timer.
No special protection against falling, lava, drowning or ordinary damage is added.

This does **not** mean enemies gain guaranteed hits. You can avoid an attack by
moving before committing, positioning out of range, or using valid defense.
The change removes free backpedaling during the sword swing, not all tactical
movement from combat.

### Prediction contract

The bundled engine and game share a new `PM_HEATHEN_ATTACK` movement type. Existing
movement-type numeric values and packet/structure layouts are unchanged. The
existing movement timer carries the remaining commitment. Both actual Pmove
implementations process it, including the new API's extended timer units.
Snapshots contain the authoritative type, timer and velocity; prediction replays
the same movement instead of applying a server-only stop or disabling prediction.

Commitment begins when the server accepts the attack, not from an unvalidated
local camera/hit claim. Normal request/acknowledgement latency still exists; the
headless replay tests are not proof of zero corrections under live packet loss.
Update **host and guest together**: older executables do not understand the new
movement type. Do not mix this game DLL with an old engine or join arbitrary
servers expecting this behavior.

## Defense animation cancel

After the **entire damaging phase** (from tick 5), a fresh right-click may cut the
remaining sword animation into defense. A press during windup/contact is not
buffered: release and press again in recovery. Holding does not generate fresh
parries or repeated evades.

- Warrior retains its accepted frontal block and timed parry. A valid fresh
  recovery cancel can parry and stagger the sentinel.
- Rogue can cancel into its active evade only when its normal cooldown permits.
  The window/cooldown remain 0.3 / 1.2 seconds. An unavailable evade does not
  cancel the swing or grant a fallback block.
- Mage still uses shared prototype sword guard pending its separate repulsion
  implementation; it can use the same recovery-cancel rule.

**Canceling the animation does not end movement commitment or permit another
sword attack early.** Both wait until the original tick 8. This makes defense
available sooner than walking without creating a block-cancel/backpedal exploit.
The hit deduplication and attack budget remain intact; canceled recovery does not
replay contacts or reset defense cooldowns. The sword switches immediately from
swing presentation to guard/rest as appropriate. Rogue's finished animated roll
remains future work; this update does not pretend to add one.

## Tested systems now enabled by the launcher

The isolated host config enables sword equipment, timed/alternating attacks,
sentinels, progression, Rogue evasion, automatic sword selection and remote pose
broadcast. Shared client config enables the accepted body-turn/split-body/gait
presentation while keeping prediction on. It does not force stored camera values
or change the user's stepped-animation preference.

Automatic private pose subscription requires all of: launcher opt-in, a live
non-demo connection, `mygame`, and a valid Heathen class acknowledgement. It is
not sent indiscriminately to other mods/servers. The explicit `posefollow` command
remains available. Remote pose fault/codec checks remain in the regression suite.

The first valid equipment update selects the sword automatically on fresh spawn,
respawn and after load. An explicit **Unarmed** or **Restore stock weapon** choice
suppresses automatic selection for that life/session state; it is not immediately
overridden every frame. No enemy/practice target is spawned automatically.

Global engine/game diagnostic cvar defaults remain off for other launch paths;
the new normal defaults belong to the isolated Heathen host/client configs.
Debug overlays, target lines, damage cheats and unrelated test modes stay off.

## Save/load

Save schema remains **9 / 0x101**. This build can load the previous progression
saves without resetting class, XP or ranks. No new character or inventory fields
are added. Transient attack/cancel/equipment state is not serialized as a new
field. Map/load setup clears the attack movement type and its combat timer;
existing native movement timers are preserved where applicable. New default
launchers then reselect the sword automatically. Explicit equipment choices are
not yet persistent loadout records.

Keep older runtimes/saves as backups. Compatibility here means the **updated
build reads the earlier progression saves**; do not downgrade a new save into an
old engine which does not recognize the movement type. Host-only saving and
session-slot identity limitations are unchanged.

## One Windows update

Close both games. Use the same build prompt as before:

```bat
cd /d "C:\game projects\heathen"
git pull --ff-only
ninja -C build
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-commit-host
python tools\stage_runtime.py --map tpp_sandbox --name build-runtime-commit-guest
```

Stop on a failure. Confirm **registered custom pilot** in both stage outputs.
Choose fresh suffixes if names exist; do not delete a working runtime. No map or
sword re-export is required.

Optional: copy your named host save from the runtime that actually contains it.
For example:

```bat
xcopy "build-runtime-evade-host\mygame\save\character01" "build-runtime-commit-host\mygame\save\character01\" /E /I
```

Substitute the real source/save name if different. Do not copy old executables
or DLLs. The guest needs no save copy.

```bat
start "" "C:\game projects\heathen\build-runtime-commit-host\launch-test.cmd"
start "" "C:\game projects\heathen\build-runtime-commit-guest\launch-join.cmd"
```

**No enable-command list is needed.** Both players receive the sword and body
presentation automatically. Use **Escape → Equipment → Start sentinel encounter**
or **Start/reset sword practice**. Use **Escape → Character** for status, class
choice and skills. A fresh class can be chosen only before earning XP, as before.

If continuing a transferred save, the only necessary console command is on the
host: `load character01` (or your save name). Equipment reselects automatically;
you do not need to re-enter the enable commands. There is no new reset/progression
cheat to work around saved class locks.

### Focused live check

1. Hold backward or strafe and attack: see the brief step in the committed attack
   direction, then recovery without free backpedaling. Normal movement returns
   after the swing. Face a wall and confirm the step cannot pass through it.
2. Try right-click during windup/contact: no early defense. Release and tap after
   the damaging sweep: sword animation cuts into guard or ready Rogue evade.
3. Continue holding backward after that cancel: it must not restore walking early.
   Another sword attack must also wait for the original recovery to finish.
4. Try on both host and guest. Look for unexpected snapping, sticking or delayed
   movement release. These live prediction checks remain pending; automated
   snapshot replay does not substitute for them.
5. Confirm new launchers need no gate/animation/equip commands. Encounters remain
   a deliberate menu action. Optional host save/load should preserve character
   state without resuming an attack lock.

## Automated verification

Actual-C tests cover all eight pre-completion cancel ages for Warrior and Rogue,
unavailable-evade rejection, no buffered early cancel, native timer preservation,
no early next attack/walking, real sentinel defense and contact deduplication,
automatic equipment choices and canceled sword pose. Actual old/new/extended
Pmove tests cover backward/strafe/jump suppression, direction commitment despite
view changes, wall sweeps, gravity, recovery expiration and snapshot-command replay.
Existing progression/save, remote-pose and combat regressions still run.

Verification: **161 tests run, 160 passed, one optional Blender integration skipped**.
Standard build and UI-disabled / variable-FPS / new-game-API build both pass
without warnings. **23 actual-C groups / 26 compiled ASan + UBSan runs pass**,
including all three Pmove variants and both save-codec layouts. Diff check passes.
The user subsequently reported this movement/cancel slice working. The newer
roll/repulsion slice has separate verification and is not yet claimed live-tested.
