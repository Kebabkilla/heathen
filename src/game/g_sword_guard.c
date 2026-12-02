/* Server-validated sword block/parry from normal usercmd input.
 * GPL-2.0-or-later. No client hit claim or movement/prediction modification.
 */
#include "g_local.h"

static bool SwordGuard_Eligible(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected ||
        !g_swordequip->value || g_meleetest->value != 2 ||
        ent->client->sword_selection != SWORD_EQUIP_SWORD || ent->health <= 0 ||
        ent->deadflag || ent->client->resp.spectator ||
        ent->client->ps.pmove.pm_type != PM_NORMAL || level.intermission_framenum ||
        ent->s.event == EV_PLAYER_TELEPORT || ent->s.event == EV_OTHER_TELEPORT ||
        (ent->client->ps.pmove.pm_flags & PMF_TIME_TELEPORT))
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

void G_ClearSwordGuard(edict_t *ent)
{
    if (!ent->client)
        return;
    ent->client->sword_guard.held = false;
    ent->client->sword_guard.parry_live = false;
    // Keep rearm time across equipment changes: menu toggling cannot provide
    // unlimited fresh parries. Map/spawn/load explicitly zero the full state.
    ent->client->sword_guard.raised_frame = 0;
}

// Called after buttons/oldbuttons are assigned for every accepted usercmd.
// This records an input transition, never a client-provided time or attacker.
void G_RecordSwordGuard(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;

    if (!SwordGuard_Eligible(ent) || !(ent->client->buttons & BUTTON_USE)) {
        G_ClearSwordGuard(ent);
        return;
    }
    guard->held = true;
    if (!(ent->client->oldbuttons & BUTTON_USE)) {
        guard->parry_live = !ent->client->melee_attack.active && level.framenum >= guard->ready_frame;
        guard->raised_frame = level.framenum;
        if (guard->parry_live)
            guard->ready_frame = level.framenum + G_CharacterParryFrames(ent);
    }
}

sword_defense_t G_CheckSwordGuard(edict_t *ent, const vec3_t attacker)
{
    sword_guard_t *guard;
    vec3_t delta, angles = { 0 }, forward;
    float length;
    int age;

    if (!SwordGuard_Eligible(ent) || !(ent->client->buttons & BUTTON_USE) ||
        !ent->client->sword_guard.held || ent->client->melee_attack.active)
        return SWORD_DEFENSE_NONE;
    VectorSubtract(attacker, ent->s.origin, delta);
    delta[2] = 0;
    length = VectorLength(delta);
    if (!isfinite(length) || length < .01f)
        return SWORD_DEFENSE_NONE;
    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    if (DotProduct(delta, forward) < .5f * length)
        return SWORD_DEFENSE_NONE;
    guard = &ent->client->sword_guard;
    age = level.framenum - guard->raised_frame;
    if (guard->parry_live && age >= 0 && age < 2) {
        guard->parry_live = false; // One parry per raise, even for two enemies.
        return SWORD_DEFENSE_PARRY;
    }
    return SWORD_DEFENSE_BLOCK;
}
