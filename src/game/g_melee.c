/* Heathen dummy-only melee prototype. GPL-2.0-or-later.
 * Character-origin collision, no client hit claims or movement changes.
 */
#include "g_local.h"

#define MELEE_SAMPLES 9
#define MELEE_LENGTH  60.0f
#define MELEE_DAMAGE  25

// Existing save-registered, free-only die callback; no gibs/sounds/retail assets.
void debris_die(edict_t *self, edict_t *inflictor, edict_t *attacker, int damage, vec3_t point);

static bool MeleeTest_IsDummy(const edict_t *ent)
{
    return ent && ent->inuse && !ent->client && ent->classname &&
           !strcmp(ent->classname, "misc_heathen_dummy");
}

int G_MeleeTestStrike(edict_t *ent, const vec3_t eye, const vec3_t forward)
{
    static const vec3_t mins = { -2, -2, -2 };
    static const vec3_t maxs = {  2,  2,  2 };
    struct {
        edict_t *target;
        trace_t trace;
        vec3_t direction;
    } hits[MELEE_SAMPLES];
    int count = 0;
    float length = VectorLength(forward);

    // Preserve the reach bound even if a future caller supplies a bad direction.
    if (!isfinite(length) || fabsf(length - 1) > 0.001f)
        return 0;
    for (int i = 0; i < 3; i++)
        if (!isfinite(eye[i]))
            return 0;

    // Collect before applying damage: killing the first blocker must not open
    // later samples onto another target during this same instantaneous swing.
    for (int i = 0; i < MELEE_SAMPLES; i++) {
        float angle = DEG2RAD(-45.0f + i * (90.0f / (MELEE_SAMPLES - 1)));
        float c = cosf(angle), s = sinf(angle);
        vec3_t direction, end;
        trace_t trace;
        int j;

        VectorSet(direction, forward[0] * c - forward[1] * s,
                  forward[0] * s + forward[1] * c, forward[2]);
        VectorMA(eye, MELEE_LENGTH, direction, end);
        trace = gi.trace(eye, mins, maxs, end, ent, MASK_SHOT);
        if (trace.startsolid || trace.allsolid || trace.fraction >= 1 ||
            !MeleeTest_IsDummy(trace.ent) || trace.ent->health <= 0 ||
            !trace.ent->takedamage)
            continue;
        for (j = 0; j < count; j++)
            if (hits[j].target == trace.ent)
                break;
        if (j < count)
            continue;
        hits[count].target = trace.ent;
        hits[count].trace = trace;
        VectorCopy(direction, hits[count].direction);
        count++;
    }
    for (int i = 0; i < count; i++) {
        edict_t *target = hits[i].target;
        int number = target - g_edicts;

        T_Damage(target, ent, ent, hits[i].direction, hits[i].trace.endpos,
                 hits[i].trace.plane.normal, MELEE_DAMAGE, 0, 0, MOD_HIT);
        gi.cprintf(ent, PRINT_HIGH, "MELEE dummy=%d hp=%d\n", number,
                   target->inuse ? target->health : 0);
    }
    return count;
}

/*QUAKED misc_heathen_dummy (1 .6 0) (-16 -16 -24) (16 16 32)
Original placeholder training dummy. Fixed 100 HP; disappears when destroyed.
No AI, loot, XP, sounds, knockback or friendly-fire behavior. Origin is player-height.
*/
void SP_misc_heathen_dummy(edict_t *ent)
{
    ent->classname = "misc_heathen_dummy";
    ent->movetype = MOVETYPE_NONE;
    ent->solid = SOLID_BBOX;
    VectorSet(ent->mins, -16, -16, -24);
    VectorSet(ent->maxs, 16, 16, 32);
    ent->s.modelindex = gi.modelindex("players/male/tris.md2");
    ent->s.frame = 0;
    ent->health = ent->max_health = 100;
    ent->takedamage = DAMAGE_YES;
    ent->flags |= FL_NO_KNOCKBACK;
    ent->die = debris_die;
    gi.linkentity(ent);
}

void G_MeleeTestTarget(edict_t *ent, bool clear)
{
    static const vec3_t mins = { -16, -16, -24 };
    static const vec3_t maxs = {  16,  16,  32 };
    vec3_t angles = { 0 }, forward, wanted, down;
    trace_t clearance, floor;
    edict_t *dummy;

    // Bound runtime placements to one per requester slot, alive or loaded.
    // activator, NOT owner: engine traces intentionally ignore owned entities.
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        dummy = &g_edicts[i];
        if (MeleeTest_IsDummy(dummy) && dummy->activator == ent)
            G_FreeEdict(dummy);
    }
    if (clear) {
        gi.cprintf(ent, PRINT_HIGH, "Your runtime melee dummy cleared.\n");
        return;
    }
    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    VectorMA(ent->s.origin, 96, forward, wanted);
    clearance = gi.trace(ent->s.origin, mins, maxs, wanted, ent, MASK_PLAYERSOLID);
    if (clearance.startsolid || clearance.allsolid || clearance.fraction < 1) {
        gi.cprintf(ent, PRINT_HIGH, "Dummy placement blocked; use an open floor area.\n");
        return;
    }
    VectorCopy(wanted, down);
    down[2] -= 128;
    floor = gi.trace(wanted, mins, maxs, down, ent, MASK_PLAYERSOLID);
    if (floor.startsolid || floor.allsolid || floor.fraction == 1 || floor.plane.normal[2] < 0.7f ||
        !floor.ent || (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP)) {
        gi.cprintf(ent, PRINT_HIGH, "Dummy placement needs a nearby walkable world/brush floor.\n");
        return;
    }
    dummy = G_Spawn();
    VectorCopy(floor.endpos, dummy->s.origin);
    dummy->s.angles[YAW] = angles[YAW] + 180;
    dummy->activator = ent;
    SP_misc_heathen_dummy(dummy);
    gi.cprintf(ent, PRINT_HIGH, "Melee dummy placed: 100 HP, 96 units ahead. Approach before swinging.\n");
}
