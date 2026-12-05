/* Original shared camp storage prototype. GPL-2.0-or-later.
 * Only existing healing draughts; no rewards, client amounts/IDs or ownership.
 * Map contents use saved count; no new schema or saved callback pointers.
 */
#include "g_local.h"

#define STORAGE_CLASS "misc_heathen_storage"
#define STORAGE_RANGE 80

static bool Storage_Player(const edict_t *ent)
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

static bool Storage_Chest(const edict_t *ent)
{
    static const vec3_t mins = { -16, -16, 0 }, maxs = { 16, 16, 32 };

    if (!ent->inuse || ent->client || !ent->classname || strcmp(ent->classname, STORAGE_CLASS) ||
        (ent->svflags & SVF_NOCLIENT) || ent->count < 0 ||
        ent->solid != SOLID_BBOX || ent->movetype != MOVETYPE_NONE ||
        ent->takedamage != DAMAGE_NO || !VectorCompare(ent->mins, mins) || !VectorCompare(ent->maxs, maxs))
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]))
            return false;
    return true;
}

/*QUAKED misc_heathen_storage (0.4 0.8 0.8) (-16 -16 0) (16 16 32)
Empty shared healing-draught storage. Existing crate is a temporary visual only.
Fixed axis-aligned size/facing; place origin at floor height. No initial items.
Inventory menu -> Camp storage. Host g_lootbags must be enabled for access.
*/
void SP_misc_heathen_storage(edict_t *ent)
{
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i])) {
            gi.dprintf("Invalid camp storage origin; removed.\n");
            G_FreeEdict(ent);
            return;
        }
    ent->classname = STORAGE_CLASS;
    ent->count = 0; // Ignore any map count: storage never grants starter goods.
    ent->movetype = MOVETYPE_NONE;
    ent->solid = SOLID_BBOX;
    ent->takedamage = DAMAGE_NO;
    VectorClear(ent->s.angles);
    VectorSet(ent->mins, -16, -16, 0);
    VectorSet(ent->maxs, 16, 16, 32);
    ent->x.scale = 1;
    ent->s.modelindex = gi.modelindex("models/heathen_crate/model.md2");
    gi.linkentity(ent);
}

static edict_t *Storage_Nearest(edict_t *ent)
{
    edict_t *nearest = NULL;
    float distance = STORAGE_RANGE * STORAGE_RANGE;
    vec3_t eye;

    VectorCopy(ent->s.origin, eye);
    eye[2] += ent->viewheight;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *chest = &g_edicts[i];
        vec3_t point;
        trace_t sight;
        float d;

        if (!Storage_Chest(chest))
            continue;
        VectorCopy(chest->s.origin, point);
        point[2] += 16;
        d = DistanceSquared(ent->s.origin, point);
        if (!isfinite(d) || d > distance)
            continue;
        // The chest is solid: hitting it is visible, hitting an intervening
        // wall/player/prop is not. No camera- or client-selected target ID.
        sight = gi.trace(eye, NULL, NULL, point, ent, MASK_SHOT);
        if (sight.startsolid || sight.allsolid || (sight.fraction < 1 && sight.ent != chest))
            continue;
        nearest = chest;
        distance = d;
    }
    return nearest;
}

void G_StorageCommand(edict_t *ent)
{
    const char *action = gi.argv(1);
    edict_t *chest;
    int *quantity;

    if (!ent || !ent->client || !ent->client->pers.connected)
        return;
    if (gi.argc() != 2 || (strcmp(action, "inspect") && strcmp(action, "deposit") && strcmp(action, "take"))) {
        gi.cprintf(ent, PRINT_HIGH, "Usage: cmd storage inspect|deposit|take\n");
        return;
    }
    if (!Storage_Player(ent))
        return;
    if (!g_lootbags->value) {
        gi.centerprintf(ent, "Camp storage needs host g_lootbags 1.\nSaved contents are unchanged.\n");
        return;
    }
    chest = Storage_Nearest(ent);
    if (!chest) {
        gi.centerprintf(ent, "No visible camp storage within 80 units.\nApproach the camp chest and retry.\n");
        return;
    }
    quantity = &ent->client->pers.healing_draughts;
    if (*quantity < 0 || *quantity > HEATHEN_DRAUGHT_CAP) {
        gi.centerprintf(ent, "Invalid supply inventory; storage unchanged.\n");
        return;
    }
    if (!strcmp(action, "inspect")) {
        gi.centerprintf(ent, "CAMP STORAGE - shared\nHealing draughts stored: %d\n"
                        "You carry: %d / %d\nDeposit / take moves ONE existing draught.\n",
                        chest->count, *quantity, HEATHEN_DRAUGHT_CAP);
        return;
    }
    if (ent->client->melee_attack.active || ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL ||
        (ent->client->buttons & BUTTON_USE) || ent->client->grenade_framenum ||
        ent->client->weaponstate == WEAPON_FIRING) {
        gi.centerprintf(ent, "Finish recovery and lower defense before moving supplies.\n");
        return;
    }
    if (!strcmp(action, "deposit")) {
        if (!*quantity || chest->count == INT_MAX) {
            gi.centerprintf(ent, !*quantity ? "No carried draughts to deposit.\n" : "Storage cannot accept more supplies.\n");
            return;
        }
        // Server commands execute serially: both sides change in one request,
        // without entity allocation, healing, rewards or a delayed callback.
        (*quantity)--;
        chest->count++;
    } else {
        if (!chest->count || *quantity == HEATHEN_DRAUGHT_CAP) {
            gi.centerprintf(ent, !chest->count ? "Camp storage is empty.\n" : "Carried draughts full; stored supplies unchanged.\n");
            return;
        }
        chest->count--;
        (*quantity)++;
    }
    gi.centerprintf(ent, "%s 1 healing draught.\nStored: %d | you carry: %d / %d\n",
                    !strcmp(action, "deposit") ? "Deposited" : "Took", chest->count, *quantity, HEATHEN_DRAUGHT_CAP);
}
