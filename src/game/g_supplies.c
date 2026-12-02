/* Bounded original loot/consumable loop. GPL-2.0-or-later.
 * Shared world bag, single authoritative claim; no client item/amount/target IDs.
 * No map spawn entry or callback pointers: saved bags use existing entity fields.
 */
#include "g_local.h"

#define SUPPLY_BAG_CLASS "heathen_loot_bag"
#define SUPPLY_BAG_LIMIT 32
#define SUPPLY_TAKE_RANGE 80
#define SUPPLY_HEAL 25

static bool Supplies_Player(const edict_t *ent)
{
    if (!ent || !ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->client->resp.spectator || ent->health <= 0 || ent->deadflag ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]))
            return false;
    return true;
}

static bool Supplies_Bag(const edict_t *bag)
{
    return bag->inuse && !bag->client && bag->classname &&
           !strcmp(bag->classname, SUPPLY_BAG_CLASS);
}

static bool Supplies_ValidBag(const edict_t *bag)
{
    if (bag->count != 1 || bag->solid != SOLID_NOT || bag->movetype != MOVETYPE_NONE)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(bag->s.origin[i]))
            return false;
    return true;
}

void G_DropSentinelLoot(edict_t *target)
{
    static const vec3_t mins = { -7, -7, 0 }, maxs = { 7, 7, 12 };
    int bags = 0;
    bool free_slot = globals.num_edicts < game.maxentities;
    edict_t *bag;
    vec3_t down;
    trace_t floor;

    // Called only after the central sentinel death receipt. No live/fake enemy
    // or ordinary map prop can invoke a client-accessible drop command.
    if (!g_lootbags->value || !target || !target->inuse || target->client ||
        !target->classname || strcmp(target->classname, "monster_heathen_sentinel") ||
        target->health > 0 || target->count != 1)
        return;
    for (int i = 0; i < 3; i++)
        if (!isfinite(target->s.origin[i]))
            return;
    target->count = 2; // Consume this death's one loot attempt before allocation.
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *slot = &g_edicts[i];
        if (Supplies_Bag(slot))
            bags++;
        if (!slot->inuse && (slot->freetime < 2 || level.time - slot->freetime > .5f))
            free_slot = true;
    }
    if (bags >= SUPPLY_BAG_LIMIT || !free_slot)
        return; // Optional loot must never exhaust the engine's edict allocator.
    VectorCopy(target->s.origin, down);
    down[2] -= 48;
    floor = gi.trace(target->s.origin, mins, maxs, down, target, MASK_SOLID);
    if (floor.startsolid || floor.allsolid || floor.fraction == 1 || !floor.ent ||
        floor.plane.normal[2] < .7f || (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP))
        return;
    bag = G_Spawn();
    bag->classname = SUPPLY_BAG_CLASS;
    bag->movetype = MOVETYPE_NONE;
    bag->solid = SOLID_NOT;
    bag->count = 1;
    VectorCopy(floor.endpos, bag->s.origin);
    bag->s.origin[2] += 1;
    bag->s.modelindex = gi.modelindex("models/heathen_loot/model.md2");
    bag->s.effects = EF_COLOR_SHELL;
    bag->s.renderfx = RF_SHELL_GREEN;
    gi.linkentity(bag);
}

void G_UpdateSupplies(void)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *bag = &g_edicts[i];
        if (Supplies_Bag(bag) && !Supplies_ValidBag(bag))
            G_FreeEdict(bag);
    }
}

static edict_t *Supplies_Nearest(edict_t *ent)
{
    edict_t *nearest = NULL;
    float distance = SUPPLY_TAKE_RANGE * SUPPLY_TAKE_RANGE;
    vec3_t eye;

    VectorCopy(ent->s.origin, eye);
    eye[2] += ent->viewheight;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *bag = &g_edicts[i];
        vec3_t point;
        float d;
        trace_t sight;

        if (!Supplies_Bag(bag) || !Supplies_ValidBag(bag))
            continue;
        VectorCopy(bag->s.origin, point);
        point[2] += 6;
        d = DistanceSquared(ent->s.origin, point);
        if (!isfinite(d) || d > distance)
            continue;
        sight = gi.trace(eye, NULL, NULL, point, ent, MASK_SOLID);
        if (sight.startsolid || sight.allsolid || sight.fraction < 1)
            continue;
        nearest = bag;
        distance = d;
    }
    return nearest;
}

static void Supplies_Take(edict_t *ent, edict_t *bag)
{
    if (ent->client->pers.healing_draughts >= HEATHEN_DRAUGHT_CAP) {
        gi.centerprintf(ent, "Healing draughts full (%d).\nLoot stays for your companion.\n", HEATHEN_DRAUGHT_CAP);
        return;
    }
    // Commands execute serially. Remove the shared contents in this transaction,
    // before another player's request can claim the same bag/edict slot.
    bag->count = 0;
    ent->client->pers.healing_draughts++;
    G_FreeEdict(bag);
    gi.centerprintf(ent, "Collected 1 healing draught.\nInventory: %d / %d\n", ent->client->pers.healing_draughts, HEATHEN_DRAUGHT_CAP);
}

void G_SuppliesCommand(edict_t *ent)
{
    const char *action = gi.argv(1);
    int *quantity;

    if (!ent->client || !ent->client->pers.connected)
        return;
    if (gi.argc() != 2 || (strcmp(action, "status") && strcmp(action, "inspect") &&
        strcmp(action, "take") && strcmp(action, "use"))) {
        gi.cprintf(ent, PRINT_HIGH, "Usage: cmd supplies status|inspect|take|use\n");
        return;
    }
    quantity = &ent->client->pers.healing_draughts;
    *quantity = Q_clip(*quantity, 0, HEATHEN_DRAUGHT_CAP);
    if (!strcmp(action, "status")) {
        gi.centerprintf(ent, "INVENTORY\nHealing draughts: %d / %d\n"
                        "Use: restore up to 25 HP, never above maximum.\n"
                        "Take: nearest visible shared bag within 80 units.\n", *quantity, HEATHEN_DRAUGHT_CAP);
        return;
    }
    if (!g_lootbags->value || !Supplies_Player(ent))
        return;
    if (!strcmp(action, "take") || !strcmp(action, "inspect")) {
        edict_t *bag = Supplies_Nearest(ent);
        if (!bag)
            gi.centerprintf(ent, "No visible loot within 80 units.\nApproach a green loot bag and retry.\n");
        else if (!strcmp(action, "inspect"))
            gi.centerprintf(ent, "SHARED LOOT BAG\n1 healing draught (up to 25 HP).\nInventory > Take nearby loot to collect.\n");
        else
            Supplies_Take(ent, bag);
        return;
    }
    if (ent->client->melee_attack.active || ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL ||
        (ent->client->buttons & BUTTON_USE) || ent->client->grenade_framenum ||
        ent->client->weaponstate == WEAPON_FIRING) {
        gi.centerprintf(ent, "Finish recovery and lower defense before using a draught.\n");
        return;
    }
    if (!*quantity || ent->health >= ent->max_health) {
        gi.centerprintf(ent, !*quantity ? "No healing draughts.\n" : "Health already full; draught not consumed.\n");
        return;
    }
    (*quantity)--;
    ent->health += min(SUPPLY_HEAL, ent->max_health - ent->health);
    ent->client->pers.health = ent->health;
    gi.centerprintf(ent, "Healing draught used.\nHealth %d / %d | draughts %d\n", ent->health, ent->max_health, *quantity);
}
