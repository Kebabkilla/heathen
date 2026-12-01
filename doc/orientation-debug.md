# Orientation diagnostic: foundation for independent aim/body/legs

## Scope

`cl_orientdebug 1` enables an unsaved client-local text overlay, default off.
It does not turn the player differently or implement independent legs yet.
No attacks, damage, server/game, prediction, input or protocol changes.

- **CLIENT AIM YAW**: pre-shoulder local view yaw (`playerEntityAngles[YAW]`),
  not final camera orbit/framing and not a claim about current server aim.
- **DRAW BODY YAW**: yaw captured from the local player model entity after its
  render angles have been assigned. If no suitable entity is processed, reports
  unavailable rather than reusing old values. Reset every scene construction.
- **BODY-AIM**: signed body yaw minus aim yaw, wrapped to [-180,180).
- **SNAP MOVE / SPEED**: horizontal direction/speed from the current server
  snapshot's pmove velocity (1/8-unit conversion), not key presses or predicted
  input intent. It can lag visible predicted movement. Vertical velocity is ignored.
- **MOVE-AIM**: signed movement yaw minus client aim, wrapped to [-180,180).
  Under 5 horizontal units/sec, movement direction is explicitly unavailable.

Snapshot velocity was chosen deliberately for a labeled stable baseline, not
mixed silently with predicted transforms. Landing pushes, knockback and external
motion can also affect velocity; this isn't a leg-animation selector yet.

The overlay remains visible with stock HUD off, separate from the yellow eye
marker. Numeric text avoids hiding diagnostics behind a wall or suggesting a
world ray is an attack. It appears near top-left; console/menu can cover it.
No per-frame messages, traces, allocations, network sends or cvar writes.

## Live checks (baseline accepted on Windows)

Build the latest client (`git pull --ff-only`, then `ninja -C build`), stage a
fresh snapshot and launch it. No Meson reconfiguration. If you also modify sky
faces/map keys, save and recompile the map before staging, following
`sky-study-test.md`. Old runtime executables don't update automatically.

In the game console:

```text
cl_orientdebug 1
```

1. Stand still: SNAP MOVE says stationary; aim/body should normally agree in
   this milestone, since independent turning has not been implemented.
2. Turn without walking: aim/body yaw change together and wrap through 0/360.
3. Walk forward: MOVE-AIM normally near 0 once snapshot velocity settles.
4. Strafe right/left: normally near -90/+90 respectively with Q2 yaw convention.
5. Backpedal: near -180 (equivalent to +180). Diagonal movement is intermediate.
6. Jump while moving: readout remains horizontal. Stationary vertical jumps
   must not invent a horizontal direction.
7. Stop: it must return to stationary, not keep the previous movement heading.
8. F6 camera side/range/height changes must not themselves alter reported yaw
   at fixed input/position. In first person body may be unavailable/hidden;
   the tool does not force a model to be drawn.
9. Guest enable/disable is independent of host; motion/gameplay must stay unchanged.

Disable with `cl_orientdebug 0`. No preference is saved. Windows screenshots
confirmed matching stationary yaw and the user confirmed movement values change
as expected. That accepts the baseline, not networked pose/independent legs.
The [body-turn preview](body-turn-preview.md) is the next opt-in visual experiment;
with it enabled, BODY-AIM can intentionally be nonzero.

## Verification

Actual C math is extracted and run with cardinal directions, speed threshold,
vertical-only/nonfinite inputs and angle wrap cases. Source checks cover default,
HUD lifecycle, capture ordering/local player selection, reset and no camera-yaw
substitution. Local baseline rendering/movement readout is user-confirmed;
remote co-op/network behavior and subsequent body-turn preview remain separate checks.
FGD/map additions in this batch are for the separate sky study, not orientation.
