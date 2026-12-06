# Shared, level-local world state

This optional map-authoring foundation records a shared boolean and checks it
before dispatching native targets. It does not implement a quest, NPC, dialogue,
reward, quest journal, campaign database, or any map geometry. It does not
change an existing map automatically. The host/server owns the state; players
share the same level entity rather than receiving personal flags.

## Entities

- `target_heathen_flag`: give it a **unique** `targetname`, initially unset.
  Native target use sets it permanently for the current level; repeating use
  does nothing further. It has no output, reward, art or collision. Its `count`
  is reserved and must start at zero. Use a globally unique name: native target
  dispatch will also use other entities with the same `targetname`.
- `target_heathen_gate`: give it its own `targetname`, `pathtarget` equal to
  the flag name, and `target` equal to the desired output entity name. When
  used, it dispatches the output only if exactly one matching flag exists and
  is set. Missing flags, duplicate flag names and invalid state fail closed.
  The gate is repeatable and does not consume or reset the flag. Dispatch can
  still fail or be refused by the target; the gate does not promise success.
  `message`, `delay`, and `killtarget` on the gate are unsupported. The
  activator must be an in-use entity. Recursive gate cycles are blocked and
  chains deeper than 16 gates fail closed.

Both entities are invisible, nonsolid point entities. Names are matched using
native case-insensitive target matching. A fresh level starts with all flags
unset. Flags, gate properties and callbacks survive a host save/load of the same
compiled level. They are **not** cross-map state, a hub database or a replacement
for choosing a future campaign persistence policy. Old saves do not acquire new
entities, and saves made with the new callbacks are not promised to load in an
older game DLL. Never load a save against a recompiled BSP.

## Illustrative wiring, not a prescribed story

1. Create a `target_heathen_flag` with `targetname` `example_flag`.
2. Create a `misc_heathen_action` with `target` `example_flag`. When a player
   deliberately activates it, its existing one-shot dispatch sets the flag.
3. Create a `target_heathen_gate` with `targetname` `example_gate`, `pathtarget`
   `example_flag`, and `target` matching an existing native target entity.
4. Link a **repeatable** `trigger_multiple` to `example_gate` and use an
   explicit `wait` of `1`. Before the flag is set, the gate does nothing. After
   it is set, each trigger activation can dispatch its target. If that target
   needs retry (for example, a dormant sentinel blocked by an occupant), the
   repeatable trigger can try again. One-shot action markers themselves are
   consumed on dispatch even if the target rejects it; don't use one as a gate
   probe when retry matters.

This example intentionally does not choose what the trigger controls or grant
anything. Map authors must avoid target-name collisions and cycles. Windows live
play, co-op and engine-level save/load behavior have not yet been accepted. Tests
exercise native dispatch, cyclic targets and the real entity-field save codec in
both game ABIs; the two new saved callbacks are appended after all prior pointer
ordinals. No save schema changes or generated map assets are introduced.
