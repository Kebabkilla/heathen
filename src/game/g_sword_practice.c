/* Repeatable, opt-in dummy practice. GPL-2.0-or-later.
 * Cosmetic fixtures/session only: no inventory, XP or player damage.
 */
#include "g_local.h"

static bool Practice_Owned(const edict_t *dummy, const edict_t *ent)
{
    return dummy->inuse && dummy->classname &&
           !strcmp(dummy->classname, "misc_heathen_dummy") &&
           dummy->style == SWORD_PRACTICE_STYLE && dummy->activator == ent;
}

static bool Practice_ActivePlayer(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->health <= 0 || ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

void G_StopSwordPractice(edict_t *ent)
{
    if (!ent->client)
        return;
    memset(&ent->client->sword_practice, 0, sizeof(ent->client->sword_practice));
    // Sweep even without an active session: loaded fixtures must not survive
    // load cleanup or a reused client slot. Never clear another player's dummy.
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++)
        if (Practice_Owned(&g_edicts[i], ent))
            G_FreeEdict(&g_edicts[i]);
}

void G_StartSwordPractice(edict_t *ent)
{
    gclient_t *client = ent->client;
    sword_practice_t *practice;

    if (!Practice_ActivePlayer(ent))
        return;
    if (!g_swordequip->value || g_meleetest->value != 2) {
        gi.centerprintf(ent, "Practice needs host settings:\nset g_swordequip 1\nset g_meleetest 2\n");
        return;
    }
    if (!G_MeleeEquipped(client->sword_selection)) {
        gi.centerprintf(ent, "Select sword or axe in Equipment first.\nThen start practice.\n");
        return;
    }
    if (client->melee_attack.active || (client->melee_swung &&
        level.framenum >= client->melee_swing_frame &&
        level.framenum - client->melee_swing_frame < BASE_FRAMERATE * 3 / 5))
        return;
    client->melee_swung = true;
    client->melee_swing_frame = level.framenum;
    G_StopSwordPractice(ent);
    G_MeleeTestTarget(ent, false);
    // Reuse the established traced 96-unit placement. No second spawn path or
    // pointer retained across kills/edict reuse. Initial placement errors are
    // also visible without opening the console.
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *dummy = &g_edicts[i];

        if (!dummy->inuse || !dummy->classname ||
            strcmp(dummy->classname, "misc_heathen_dummy") || dummy->activator != ent)
            continue;
        dummy->style = SWORD_PRACTICE_STYLE;
        practice = &client->sword_practice;
        practice->active = true;
        practice->spawn_frame = client->respawn_framenum;
        VectorCopy(dummy->s.origin, practice->anchor);
        practice->yaw = dummy->s.angles[YAW];
        gi.centerprintf(ent, "Melee practice: target 100 HP\nApproach, aim, press primary attack.\nFour unblocked hits destroy it.\n");
        return;
    }
    gi.centerprintf(ent, "No clear practice placement.\nFace an open, level floor and retry.\n");
}

void G_UpdateSwordPractice(edict_t *ent)
{
    static const vec3_t mins = { -16, -16, -24 };
    static const vec3_t maxs = {  16,  16,  32 };
    sword_practice_t *practice = &ent->client->sword_practice;
    vec3_t top, down;
    trace_t clearance, floor;
    edict_t *dummy;

    if (!practice->active)
        return;
    if (!Practice_ActivePlayer(ent) || !g_swordequip->value || g_meleetest->value != 2 ||
        !G_MeleeEquipped(ent->client->sword_selection) ||
        ent->client->respawn_framenum != practice->spawn_frame ||
        ent->s.event == EV_PLAYER_TELEPORT || ent->s.event == EV_OTHER_TELEPORT ||
        (ent->client->ps.pmove.pm_flags & PMF_TIME_TELEPORT) ||
        !isfinite(practice->yaw) ||
        !isfinite(practice->anchor[0]) || !isfinite(practice->anchor[1]) || !isfinite(practice->anchor[2]) ||
        DistanceSquared(ent->s.origin, practice->anchor) > 512 * 512) {
        G_StopSwordPractice(ent);
        return;
    }
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++)
        if (Practice_Owned(&g_edicts[i], ent))
            return;
    if (!practice->waiting) {
        practice->waiting = true;
        practice->retry_frame = level.framenum + 2 * BASE_FRAMERATE;
        return;
    }
    if (level.framenum < practice->retry_frame)
        return;
    practice->retry_frame = level.framenum + BASE_FRAMERATE;
    // Do not exclude the requester: either player can occupy the old spot.
    // A clear full-size hull plus nearby walkable BSP support is required.
    VectorCopy(practice->anchor, top);
    top[2] += 2;
    VectorCopy(practice->anchor, down);
    down[2] -= 8;
    clearance = gi.trace(top, mins, maxs, top, NULL, MASK_PLAYERSOLID);
    floor = gi.trace(top, mins, maxs, down, NULL, MASK_PLAYERSOLID);
    if (clearance.startsolid || clearance.allsolid || clearance.fraction < 1 ||
        floor.startsolid || floor.allsolid || floor.fraction == 1 ||
        floor.plane.normal[2] < 0.7f || !floor.ent ||
        (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP)) {
        if (!practice->blocked_notice) {
            gi.centerprintf(ent, "Practice respawn waiting.\nClear the target spot; keep a solid floor.\n");
            practice->blocked_notice = true;
        }
        return;
    }
    dummy = G_Spawn();
    VectorCopy(floor.endpos, dummy->s.origin);
    dummy->s.angles[YAW] = practice->yaw;
    dummy->style = SWORD_PRACTICE_STYLE;
    dummy->activator = ent;
    SP_misc_heathen_dummy(dummy);
    practice->waiting = practice->blocked_notice = false;
    gi.centerprintf(ent, "Practice target ready: 100 HP\n");
}
