/* Server-validated sword block/parry from normal usercmd input.
 * Opt-in Rogue evade shares the input/lifecycle, not the Warrior timing.
 * GPL-2.0-or-later. Roll movement is replayed by shared Pmove.
 */
#include "g_local.h"

static bool SwordGuard_Eligible(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected ||
        !g_swordequip->value || g_meleetest->value != 2 ||
        !G_MeleeEquipped(ent->client->sword_selection) || ent->health <= 0 ||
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

// Bounded class-defense slice. Resources are still separate from these timings.
// Movement direction enters snapshots as velocity; no client position/hit claim.
#define ROGUE_EVADE_FRAMES 3
#define ROGUE_EVADE_REARM 12

static void SwordGuard_Bash(edict_t *ent);

static int RogueRoll_Capacity(const edict_t *ent)
{
    return Q_clip(ent->client->skill_trial.acrobatics, 0, 3);
}

static void RogueRoll_Refill(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;
    int capacity = RogueRoll_Capacity(ent);

    if (!guard->dodge_initialized) {
        guard->dodge_initialized = true;
        guard->dodge_charges = capacity;
    }
    guard->dodge_charges = Q_clip(guard->dodge_charges, 0, capacity);
    while (guard->dodge_recharge_frame && level.framenum >= guard->dodge_recharge_frame) {
        guard->dodge_charges = min(capacity, guard->dodge_charges + 1);
        guard->dodge_recharge_frame = guard->dodge_charges < capacity ?
            guard->dodge_recharge_frame + ROGUE_EVADE_REARM : 0;
    }
    // Keep this deadline until ALL spent charges are back. Test-menu changes
    // cannot discard debt to refill via disable/enable or a tier change.
    guard->evade_ready_frame = guard->dodge_recharge_frame ?
        guard->dodge_recharge_frame + (capacity - guard->dodge_charges - 1) * ROGUE_EVADE_REARM : 0;
}

static bool RogueEvade_Mode(const edict_t *ent)
{
    return g_rogueevade->value && g_progression->value && ent->client &&
           ent->client->pers.character.class_id == 2;
}

static bool MageRepulse_Mode(const edict_t *ent)
{
    return g_magerepulse->value && g_progression->value && ent->client &&
           ent->client->pers.character.class_id == 3;
}

bool G_RogueRolling(const edict_t *ent)
{
    return SwordGuard_Eligible(ent) && RogueEvade_Mode(ent) &&
           !(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND)) &&
           level.framenum >= ent->client->sword_guard.evade_frame &&
           level.framenum < ent->client->sword_guard.roll_until;
}

static bool RogueRoll_CanStart(const edict_t *ent)
{
    return RogueRoll_Capacity(ent) > 0 && ent->client->sword_guard.dodge_charges > 0 &&
           level.framenum >= ent->client->sword_guard.roll_until &&
           ent->groundentity && ent->waterlevel < 2 &&
           !(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND));
}

static void RogueRoll_Start(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;
    float forward = (guard->input_forward > 0) - (guard->input_forward < 0);
    float side = (guard->input_side > 0) - (guard->input_side < 0);
    float yaw = DEG2RAD(ent->client->v_angle[YAW]);
    float x, y, length;

    if (!forward && !side)
        forward = -1;
    x = cosf(yaw) * forward + sinf(yaw) * side;
    y = sinf(yaw) * forward - cosf(yaw) * side;
    length = hypotf(x, y);
    guard->roll_yaw = RAD2DEG(atan2f(y, x));
    guard->evade_frame = level.framenum;
    guard->evade_until = level.framenum + ROGUE_EVADE_FRAMES + RogueRoll_Capacity(ent) - 1;
    guard->dodge_charges--;
    if (!guard->dodge_recharge_frame)
        guard->dodge_recharge_frame = level.framenum + ROGUE_EVADE_REARM;
    RogueRoll_Refill(ent);
    guard->roll_until = level.framenum + HEATHEN_ROLL_FRAMES;
    ent->velocity[0] = x * 240 / length;
    ent->velocity[1] = y * 240 / length;
    for (int i = 0; i < 2; i++)
        ent->client->ps.pmove.velocity[i] = COORD2SHORT(ent->velocity[i]);
    ent->client->ps.pmove.pm_type = PM_HEATHEN_ROLL;
    ent->client->ps.pmove.pm_time = 600 >> PM_TIME_SHIFT;
}

bool G_RogueEvading(const edict_t *ent)
{
    const sword_guard_t *guard;

    if (!SwordGuard_Eligible(ent) || !RogueEvade_Mode(ent) ||
        (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled))
        return false;
    guard = &ent->client->sword_guard;
    return G_RogueRolling(ent) && guard->evade_until > level.framenum && level.framenum >= guard->evade_frame;
}

void G_UpdateClassDefense(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;

    ent->client->ps.stats[STAT_HEATHEN_EVADE] = 0;
    ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = 0;
    ent->client->ps.stats[STAT_HEATHEN_SKILL_TRIAL] = 0;
    if (!SwordGuard_Eligible(ent)) {
        G_ClearSwordGuard(ent);
        return;
    }
    if (g_progression->value && ent->client->pers.character.class_id == 1) {
        int tier = Q_clip(ent->client->skill_trial.defender, 0, 2);
        SwordGuard_Bash(ent);
        ent->client->ps.stats[STAT_HEATHEN_SKILL_TRIAL] = HEATHEN_SKILL_TRIAL_BASE + tier;
    }
    if (!RogueEvade_Mode(ent) && !MageRepulse_Mode(ent)) {
        guard->evade_until = guard->roll_until = 0;
        return; // Never clear the Warrior's recorded hold/parry during HUD update.
    }
    if (MageRepulse_Mode(ent)) {
        int wait = Q_clip(guard->repulse_ready_frame - level.framenum, 0, 20);
        G_ValidateMageResources(&ent->client->pers.mage_resources);
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = wait ? HEATHEN_REPULSE_WAIT :
            ent->client->pers.mage_resources.concentration < MAGE_REPULSE_COST ? HEATHEN_REPULSE_EMPTY : HEATHEN_REPULSE_READY;
        ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = wait;
        return;
    }
    RogueRoll_Refill(ent);
    if (!RogueRoll_Capacity(ent)) {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_LOCKED;
        return;
    }
    if (G_RogueRolling(ent)) {
        ent->client->ps.pmove.pm_type = PM_HEATHEN_ROLL;
        ent->client->ps.pmove.pm_time = ((guard->roll_until - level.framenum) * 100) >> PM_TIME_SHIFT;
    } else if (ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL) {
        G_ClearSwordGuard(ent); // Preserve native timers on an interrupted roll.
    }
    ent->client->ps.stats[STAT_HEATHEN_SKILL_TRIAL] = HEATHEN_SKILL_TRIAL_BASE +
        16 + RogueRoll_Capacity(ent) * 4 + guard->dodge_charges;
    if (G_RogueEvading(ent)) {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_ACTIVE;
        ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = guard->evade_until - level.framenum;
    } else if (G_RogueRolling(ent) || !guard->dodge_charges) {
        ent->client->ps.stats[STAT_HEATHEN_EVADE] = HEATHEN_EVADE_RECOVER;
        ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = Q_clip(guard->dodge_recharge_frame - level.framenum, 0, ROGUE_EVADE_REARM);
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
    ent->client->sword_guard.bash_window_until = 0;
    ent->client->sword_guard.bash_hold_frame = 0;
    // Keep rearm time across equipment changes: menu toggling cannot provide
    // unlimited fresh parries. Map/spawn/load explicitly zero the full state.
    ent->client->sword_guard.raised_frame = 0;
    ent->client->sword_guard.evade_until = 0;
    ent->client->sword_guard.roll_until = 0;
    if (ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL) {
        ent->client->ps.pmove.pm_type = PM_NORMAL;
        if (!(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND))) {
            ent->client->ps.pmove.pm_time = 0;
            for (int i = 0; i < 2; i++) {
                ent->velocity[i] = 0;
                ent->client->ps.pmove.velocity[i] = 0;
            }
        }
    }
    ent->client->ps.stats[STAT_HEATHEN_EVADE] = 0;
    ent->client->ps.stats[STAT_HEATHEN_EVADE_WAIT] = 0;
    ent->client->ps.stats[STAT_HEATHEN_SKILL_TRIAL] = 0;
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
    if (RogueEvade_Mode(ent))
        RogueRoll_Refill(ent);
    if (guard->bash_until > level.framenum) {
        guard->held = (ent->client->buttons & BUTTON_USE) != 0;
        guard->parry_live = false;
        return;
    }
    if (MageRepulse_Mode(ent))
        G_ValidateMageResources(&ent->client->pers.mage_resources);
    // A fresh defense can cut the recovery animation, never windup/contact.
    // Keep the accepted weapon budget: no early walking/faster next attack.
    // A ready Rogue roll may replace commitment, never renew sword contacts.
    if (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled &&
        (ent->client->buttons & BUTTON_USE) && !(ent->client->oldbuttons & BUTTON_USE)) {
        int age = level.framenum - ent->client->melee_attack.start_frame;
        const melee_weapon_t *weapon = G_MeleeWeapon(ent->client->melee_attack.weapon_selection);
        if (age >= weapon->contact_end && age < weapon->complete &&
            (!RogueEvade_Mode(ent) || RogueRoll_CanStart(ent)) &&
            (!MageRepulse_Mode(ent) || (level.framenum >= guard->repulse_ready_frame &&
             ent->client->pers.mage_resources.concentration >= MAGE_REPULSE_COST)))
            ent->client->melee_attack.defense_cancelled = true;
    }
    if (MageRepulse_Mode(ent)) {
        guard->held = guard->parry_live = false;
        if ((!ent->client->melee_attack.active || ent->client->melee_attack.defense_cancelled) &&
            (ent->client->buttons & BUTTON_USE) && !(ent->client->oldbuttons & BUTTON_USE) &&
            level.framenum >= guard->repulse_ready_frame) {
            mage_resources_t *resources = &ent->client->pers.mage_resources;
            if (resources->concentration < MAGE_REPULSE_COST) {
                gi.centerprintf(ent, "REPULSE needs %d Concentration.\nBoth pools restore passively up to 10.\n", MAGE_REPULSE_COST);
                return;
            }
            guard->repulse_ready_frame = level.framenum + 20;
            if (G_RepelSentinel(ent))
                resources->concentration -= MAGE_REPULSE_COST;
        }
        return;
    }
    if (RogueEvade_Mode(ent)) {
        guard->held = guard->parry_live = false;
        guard->raised_frame = 0;
        if (ent->client->melee_attack.active && !ent->client->melee_attack.defense_cancelled) {
            guard->evade_until = 0;
            return;
        }
        if ((ent->client->buttons & BUTTON_USE) && !(ent->client->oldbuttons & BUTTON_USE) &&
            RogueRoll_CanStart(ent)) {
            RogueRoll_Start(ent);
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
        guard->parry_live = (!g_progression->value || ent->client->pers.character.class_id != 1 ||
                            ent->client->skill_trial.defender >= 1) &&
                            (!ent->client->melee_attack.active || ent->client->melee_attack.defense_cancelled) &&
                            level.framenum >= guard->ready_frame;
        guard->raised_frame = level.framenum;
        if (guard->parry_live)
            guard->ready_frame = level.framenum + BASE_FRAMERATE;
    }
}

sword_defense_t G_CheckSwordGuard(edict_t *ent, const vec3_t attacker)
{
    sword_guard_t *guard;
    vec3_t delta, angles = { 0 }, forward;
    float length;
    int age;

    if (!SwordGuard_Eligible(ent) || RogueEvade_Mode(ent) || MageRepulse_Mode(ent) || !(ent->client->buttons & BUTTON_USE) ||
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
        if (g_progression->value && ent->client->pers.character.class_id == 1 &&
            ent->client->skill_trial.defender >= 2) {
            guard->bash_window_until = level.framenum + 6;
            guard->bash_hold_frame = 0;
            guard->bash_attack_released = !(ent->client->buttons & BUTTON_ATTACK);
        }
        return SWORD_DEFENSE_PARRY;
    }
    return SWORD_DEFENSE_BLOCK;
}

// Hold attack AFTER a confirmed parry, while keeping block raised. Resolve once
// from the current server eye; no client target, damage or retained enemy pointer.
static void SwordGuard_Bash(edict_t *ent)
{
    sword_guard_t *guard = &ent->client->sword_guard;
    trace_t hit;
    vec3_t eye, end, forward, angles = { 0 };
    edict_t *target;

    if (!guard->bash_window_until || level.framenum >= guard->bash_window_until ||
        ent->client->skill_trial.defender < 2 || !guard->held ||
        !(ent->client->buttons & BUTTON_USE) || ent->client->melee_attack.active ||
        (ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND))) {
        guard->bash_window_until = guard->bash_hold_frame = 0;
        return;
    }
    if (!(ent->client->buttons & BUTTON_ATTACK)) {
        guard->bash_attack_released = true;
        guard->bash_hold_frame = 0;
        return;
    }
    if (!guard->bash_attack_released)
        return;
    if (!guard->bash_hold_frame) {
        guard->bash_hold_frame = level.framenum;
        return;
    }
    if (level.framenum - guard->bash_hold_frame < 2)
        return;
    guard->bash_window_until = guard->bash_hold_frame = 0;
    guard->bash_until = level.framenum + 4;
    guard->parry_live = false;
    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    VectorCopy(ent->s.origin, eye);
    eye[2] += ent->viewheight;
    VectorMA(eye, 64, forward, end);
    hit = gi.trace(eye, NULL, NULL, end, ent, MASK_SHOT);
    target = hit.ent;
    if (hit.startsolid || hit.allsolid || !target || !target->inuse || target->health <= 0 ||
        !target->classname || strcmp(target->classname, "monster_heathen_sentinel") ||
        !g_sentinels->value) {
        gi.centerprintf(ent, "SHIELD BASH - missed or blocked.\n");
        return;
    }
    int old_health = target->health;
    T_Damage(target, ent, ent, forward, hit.endpos, hit.plane.normal, 10, 0, 0, MOD_HIT);
    if (target->inuse && target->health < old_health)
        target->s.event = EV_HEATHEN_MELEE_HIT;
    if (target->inuse && target->health > 0) {
        target->sentinel.phase = SENTINEL_STAGGER;
        target->sentinel.phase_frame = max(target->sentinel.phase_frame, level.framenum + 10);
        target->s.effects = EF_COLOR_SHELL;
        target->s.renderfx = RF_SHELL_BLUE;
    }
    gi.centerprintf(ent, "SHIELD BASH - 10 damage, stunned!\n");
}
