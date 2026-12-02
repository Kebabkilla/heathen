/* Server-validated sword block/parry from normal usercmd input.
 * Opt-in Rogue evade shares the input/lifecycle, not the Warrior timing.
 * GPL-2.0-or-later. No client hit claim or movement/prediction modification.
 */
#include "g_local.h"

static bool SwordGuard_Eligible(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected ||
        !g_swordequip->value || g_meleetest->value != 2 ||
        ent->client->sword_selection != SWORD_EQUIP_SWORD || ent->health <= 0 ||
        ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum ||
        ent->s.event == EV_PLAYER_TELEPORT || ent->s.event == EV_OTHER_TELEPORT ||
        (ent->client->ps.pmove.pm_flags & PMF_TIME_TELEPORT))
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

// Prototype timing only. Final class resources and dodge movement are separate
// milestones; this never teleports, accelerates or rolls a client-predicted body.
#define ROGUE_EVADE_FRAMES 3
#define ROGUE_EVADE_REARM 12

static bool RogueEvade_Mode(const edict_t *ent)
{
    return g_rogueevade->value && g_progression->value && ent->client &&
           ent->client->pers.character.class_id == 2;
}

bool G_RogueEvading(const edict_t *ent)
{
    const sword_guard_t *guard;

    if (!SwordGuard_Eligible(ent) || !RogueEvade_Mode(ent) ||
        (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled))
        return false;
    guard = &ent->client->sword_guard;
    return guard->evade_until > level.framenum && level.framenum >= guard->evade_frame;
}

void G_UpdateRogueEvade(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;

    ent->client->ps.stats[STAT_HEATHEN_EVADE] = 0;
    ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = 0;
    if (!SwordGuard_Eligible(ent) || !RogueEvade_Mode(ent)) {
        guard->evade_until = 0;
        return;
    }
    if (G_RogueEvading(ent)) {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_ACTIVE;
        ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = guard->evade_until - level.framenum;
    } else if (level.framenum < guard->evade_ready_frame) {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_RECOVER;
        ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = min(ROGUE_EVADE_REARM, guard->evade_ready_frame - level.framenum);
    } else {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_READY;
    }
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
    ent->client->sword_guard.evade_until = 0;
    ent->client->ps.stats[STAT_HEATHEN_EVADE] = 0;
    ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = 0;
}

// Called after buttons/oldbuttons are assigned for every accepted usercmd.
// This records an input transition, never a client-provided time or attacker.
void G_RecordSwordGuard(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;

    if (!SwordGuard_Eligible(ent)) {
        G_ClearSwordGuard(ent);
        return;
    }
    // A fresh defense can cut the recovery animation, never windup/contact.
    // Keep active until tick 8: no early walking or a faster next sword attack.
    if (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled &&
        (ent->client->buttons & BUTTON_USE) && !(ent->client->oldbuttons & BUTTON_USE)) {
        int age = level.framenum - ent->client->melee_attack.start_frame;
        if (age >= 5 && age < 8 && (!RogueEvade_Mode(ent) || level.framenum >= guard->evade_ready_frame))
            ent->client->melee_attack.defense_cancelled = true;
    }
    if (RogueEvade_Mode(ent)) {
        guard->held = guard->parry_live = false;
        guard->raised_frame = 0;
        if (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled) {
            guard->evade_until = 0;
            return;
        }
        if ((ent->client->buttons & BUTTON_USE) && !(ent->client->oldbuttons & BUTTON_USE) &&
            level.framenum >= guard->evade_ready_frame) {
            guard->evade_frame = level.framenum;
            guard->evade_until = level.framenum + ROGUE_EVADE_FRAMES;
            guard->evade_ready_frame = level.framenum + ROGUE_EVADE_REARM;
        }
        return; // Releasing does not cancel the window; holding never repeats it.
    }
    guard->evade_until = 0;
    if (!(ent->client->buttons & BUTTON_USE)) {
        G_ClearSwordGuard(ent);
        return;
    }
    guard->held = true;
    if (!(ent->client->oldbuttons & BUTTON_USE)) {
        guard->parry_live = (!ent->client->melee_attack.active || ent->client->melee_attack.defense_cancelled) &&
                            level.framenum >= guard->ready_frame;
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

    if (!SwordGuard_Eligible(ent) || RogueEvade_Mode(ent) || !(ent->client->buttons & BUTTON_USE) ||
        !ent->client->sword_guard.held || (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled))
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
