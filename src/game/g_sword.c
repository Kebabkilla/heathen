/* Isolated static sword art preview, GPL-2.0-or-later.
 * Not a pickup, equipped weapon, attack socket or damage source.
 */
#include "g_local.h"

void G_ClearSwordPreview(edict_t *ent)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *prop = &g_edicts[i];
        if (prop->inuse && prop->classname &&
            !strcmp(prop->classname, "heathen_sword_preview") && prop->activator == ent)
            G_FreeEdict(prop);
    }
}

void G_SwordPreview(edict_t *ent)
{
    vec3_t angles = { 0 }, forward, end;
    trace_t trace;
    edict_t *prop;

    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    VectorMA(ent->s.origin, 64, forward, end);
    // Eye-height grip origin keeps this upright preview above a level floor.
    // This trace is placement only, never a melee reach or damage query.
    end[2] += ent->viewheight;
    trace = gi.trace(ent->s.origin, NULL, NULL, end, ent, MASK_SOLID);
    if (trace.startsolid || trace.allsolid || trace.fraction < 1) {
        gi.cprintf(ent, PRINT_HIGH, "Sword preview placement blocked; use open floor.\n");
        return;
    }
    G_ClearSwordPreview(ent);
    prop = G_Spawn();
    prop->classname = "heathen_sword_preview";
    prop->activator = ent;
    prop->movetype = MOVETYPE_NONE;
    prop->solid = SOLID_NOT;
    prop->s.modelindex = gi.modelindex("models/heathen_sword/model.md2");
    VectorCopy(end, prop->s.origin);
    prop->s.angles[YAW] = angles[YAW];
    gi.linkentity(prop);
    gi.cprintf(ent, PRINT_HIGH, "Sword art preview placed (non-solid; no attack/pickup).\n");
}
