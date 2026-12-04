/* Heathen allowlisted melee prototype. GPL-2.0-or-later.
 * Character-origin collision, no client hit claims. Sword commitment is
 * carried by the bundled engine's shared/predicted movement type.
 */
#include "g_local.h"

#define MELEE_SAMPLES 9

// Existing save-registered, free-only die callback; no gibs/sounds/retail assets.
void debris_die(edict_t *self, edict_t *inflictor, edict_t *attacker, int damage, vec3_t point);

static bool MeleeTest_IsDummy(const edict_t *ent)
{
    return ent && ent->inuse && !ent->client && ent->classname &&
           !strcmp(ent->classname, "misc_heathen_dummy");
}

// Only the explicitly enabled original enemy joins the dummy allowlist.
// Players, arbitrary monsters and other damageable props remain blockers only.
static bool MeleeTest_IsSentinel(const edict_t *ent)
{
    return g_sentinels->value && g_meleetest->value == 2 && ent && ent->inuse && !ent->client && ent->classname &&
           !strcmp(ent->classname, "monster_heathen_sentinel");
}

// Training-only horizontal guard. Use the attacker eye, not camera position,
// chosen endpoint, leg yaw or which of the fan samples happened to touch first.
static bool MeleeTest_Guarded(const edict_t *target, const vec3_t eye)
{
    vec3_t angles = { 0 }, facing;
    float x, y, distance;

    if (!g_meleetestguard->value || !isfinite(target->s.angles[YAW]))
        return false;
    x = eye[0] - target->s.origin[0];
    y = eye[1] - target->s.origin[1];
    distance = sqrtf(x * x + y * y);
    if (!isfinite(distance) || distance <= 0.01f)
        return false; // No meaningful planar incoming direction.
    angles[YAW] = target->s.angles[YAW];
    AngleVectors(angles, facing, NULL, NULL);
    return (x * facing[0] + y * facing[1]) >= 0.5f * distance;
}

// Training-only grounded shove, independent of stock damage knockback/physics.
// MOVETYPE_NONE avoids gravity, water sounds or a newly saved think callback.
static void MeleeTest_Push(edict_t *target, const vec3_t eye)
{
    vec3_t away;
    float length;

    if (!g_meleetestpush->value || !MeleeTest_IsDummy(target) || target->health <= 0)
        return;
    VectorSubtract(target->s.origin, eye, away);
    away[2] = 0;
    length = VectorLength(away);
    if (!isfinite(length) || length < 0.01f)
        return;
    // Replace rather than add impulses: simultaneous hits cannot launch a prop.
    VectorScale(away, 120.0f / length, target->velocity);
}

void G_UpdateMeleeDummies(void)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *dummy = &g_edicts[i];
        vec3_t end, down;
        trace_t path, floor;
        float speed;
        bool valid = true;

        if (!MeleeTest_IsDummy(dummy))
            continue;
        for (int j = 0; j < 3; j++)
            if (!isfinite(dummy->s.origin[j]) || !isfinite(dummy->velocity[j]))
                valid = false;
        speed = VectorLength(dummy->velocity);
        if (!valid || !isfinite(speed) || !g_meleetestpush->value ||
            (g_meleetest->value != 1 && g_meleetest->value != 2) ||
            level.intermission_framenum || dummy->health <= 0 ||
            dummy->movetype != MOVETYPE_NONE || dummy->solid != SOLID_BBOX ||
            dummy->velocity[2] != 0 || speed > 120.01f) {
            VectorClear(dummy->velocity);
            continue;
        }
        if (!speed)
            continue;
        VectorMA(dummy->s.origin, FRAMETIME, dummy->velocity, end);
        path = gi.trace(dummy->s.origin, dummy->mins, dummy->maxs, end, dummy, MASK_PLAYERSOLID);
        // Conservative all-or-nothing steps. No sliding around or tunneling
        // through a blocker and no speculative movement to a partial endpoint.
        if (path.startsolid || path.allsolid || path.fraction < 1) {
            VectorClear(dummy->velocity);
            continue;
        }
        VectorCopy(end, down);
        down[2] -= 8;
        floor = gi.trace(end, dummy->mins, dummy->maxs, down, dummy, MASK_PLAYERSOLID);
        if (floor.startsolid || floor.allsolid || floor.fraction == 1 ||
            floor.plane.normal[2] < 0.7f || !floor.ent ||
            (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP)) {
            VectorClear(dummy->velocity);
            continue;
        }
        VectorCopy(floor.endpos, dummy->s.origin);
        gi.linkentity(dummy);
        // Linear damping at server tick rate: 12+9.6+7.2+4.8+2.4 = 36 units
        // maximum on an unobstructed level floor at the normal 10Hz game tick.
        if (speed <= 240 * FRAMETIME)
            VectorClear(dummy->velocity);
        else
            VectorScale(dummy->velocity, (speed - 240 * FRAMETIME) / speed, dummy->velocity);
    }
}

// Reuse the standard 100ms asset-free beam effect only as collision geometry.
// It is not a projectile, damage message, hit confirmation or a final weapon.
static void MeleeTest_DebugLine(const vec3_t start, const vec3_t end)
{
    if (!g_meleearcdebug->value)
        return;
    gi.WriteByte(svc_temp_entity);
    gi.WriteByte(TE_BFG_LASER);
    gi.WritePosition(start);
    gi.WritePosition(end);
    gi.multicast(start, MULTICAST_PVS);
}

static int MeleeTest_Sample(edict_t *ent, const vec3_t eye, const vec3_t forward,
                            int first, int samples, bool reverse, const melee_weapon_t *weapon,
                            int *hit_numbers, int *hit_count, int *blocked_count)
{
    static const vec3_t mins = { -2, -2, -2 };
    static const vec3_t maxs = {  2,  2,  2 };
    struct {
        edict_t *target;
        bool guarded;
        trace_t trace;
        vec3_t direction;
    } hits[MELEE_SAMPLES];
    int count = 0, damaged = 0;
    float length = VectorLength(forward);

    // Preserve the reach bound even if a future caller supplies a bad direction.
    if (!isfinite(length) || fabsf(length - 1) > 0.001f)
        return 0;
    for (int i = 0; i < 3; i++)
        if (!isfinite(eye[i]))
            return 0;

    // Collect before applying damage: killing the first blocker must not open
    // later samples onto another target during this same sample group.
    for (int i = first; i < first + samples; i++) {
        int sample = reverse ? MELEE_SAMPLES - 1 - i : i;
        float angle = DEG2RAD(-weapon->arc / 2 + sample * (weapon->arc / (MELEE_SAMPLES - 1)));
        float c = cosf(angle), s = sinf(angle);
        vec3_t direction, end;
        trace_t trace;
        int j;

        VectorSet(direction, forward[0] * c - forward[1] * s,
                  forward[0] * s + forward[1] * c, forward[2]);
        VectorMA(eye, weapon->reach, direction, end);
        trace = gi.trace(eye, mins, maxs, end, ent, MASK_SHOT);
        if (!trace.startsolid && !trace.allsolid)
            MeleeTest_DebugLine(eye, trace.fraction < 1 ? trace.endpos : end);
        if (trace.startsolid || trace.allsolid || trace.fraction >= 1 ||
            (!MeleeTest_IsDummy(trace.ent) && !MeleeTest_IsSentinel(trace.ent)) || trace.ent->health <= 0 ||
            !trace.ent->takedamage)
            continue;
        for (j = 0; j < *hit_count; j++)
            if (hit_numbers[j] == trace.ent - g_edicts)
                break;
        if (j < *hit_count || *hit_count >= MELEE_SAMPLES)
            continue;
        hit_numbers[(*hit_count)++] = trace.ent - g_edicts;
        hits[count].target = trace.ent;
        hits[count].guarded = MeleeTest_IsDummy(trace.ent) && MeleeTest_Guarded(trace.ent, eye);
        hits[count].trace = trace;
        VectorCopy(direction, hits[count].direction);
        count++;
    }
    for (int i = 0; i < count; i++) {
        edict_t *target = hits[i].target;
        int number = target - g_edicts;
        int old_health = target->health;

        if (hits[i].guarded) {
            (*blocked_count)++;
            gi.cprintf(ent, PRINT_HIGH, "MELEE dummy=%d guard blocked hp=%d\n", number, target->health);
            if (ent->client && G_MeleeEquipped(ent->client->sword_selection))
                gi.centerprintf(ent, "BLOCKED - target %d HP\nCircle to its side or rear.\n", target->health);
            continue;
        }
        damaged++;
        T_Damage(target, ent, ent, hits[i].direction, hits[i].trace.endpos,
                 hits[i].trace.plane.normal,
                 weapon->damage,
                 0, 0, MOD_HIT);
        if (target->inuse && target->health < old_health) {
            // Native transient event: no saved timer, damage prediction or shell
            // flags that could overwrite the sentinel's windup/stagger cues.
            target->s.event = EV_HEATHEN_MELEE_HIT;
            MeleeTest_Push(target, eye);
        }
        gi.cprintf(ent, PRINT_HIGH, "MELEE target=%d hp=%d\n", number,
                   target->inuse ? target->health : 0);
        if (ent->client && G_MeleeEquipped(ent->client->sword_selection)) {
            if (target->inuse && target->health > 0)
                gi.centerprintf(ent, "HIT - target %d HP\n", target->health);
            else
                gi.centerprintf(ent, "TARGET DESTROYED\n");
        }
    }
    return damaged;
}

// Keep the accepted mode-1 instantaneous query as a regression baseline.
int G_MeleeTestStrike(edict_t *ent, const vec3_t eye, const vec3_t forward)
{
    int hit_numbers[MELEE_SAMPLES], hit_count = 0, blocked_count = 0;

    if (ent->client)
        ent->client->melee_next_reverse = false;
    return MeleeTest_Sample(ent, eye, forward, 0, MELEE_SAMPLES, false, G_MeleeWeapon(SWORD_EQUIP_SWORD),
                            hit_numbers, &hit_count, &blocked_count);
}

void G_CancelMeleeTest(edict_t *ent)
{
    if (ent->client) {
        if (ent->client->ps.pmove.pm_type == PM_HEATHEN_ATTACK) {
            ent->client->ps.pmove.pm_type = PM_NORMAL;
            if (!(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND)))
                ent->client->ps.pmove.pm_time = 0;
        }
        memset(&ent->client->melee_attack, 0, sizeof(ent->client->melee_attack));
        ent->client->melee_next_reverse = false;
    }
}

static bool MeleeTest_ActivePlayer(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected || ent->health <= 0 ||
        ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

bool G_StartMeleeTest(edict_t *ent, const vec3_t forward)
{
    melee_test_attack_t *attack;
    const melee_weapon_t *weapon = G_MeleeWeapon(ent->client ? ent->client->sword_selection : 0);
    float length = VectorLength(forward);

    if (g_meleetest->value != 2 || !MeleeTest_ActivePlayer(ent) ||
        ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL ||
        ent->client->sword_guard.bash_until > level.framenum ||
        !isfinite(length) || fabsf(length - 1) > 0.001f || ent->client->melee_attack.active ||
        (G_MeleeEquipped(ent->client->sword_selection) &&
         ((ent->client->buttons & BUTTON_USE) ||
          (ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND)))))
        return false;
    // Keep defense cooldowns: attack/equipment toggling must not refresh them.
    // A physical roll must finish before any new attack can start.
    ent->client->sword_guard.evade_until = 0;
    attack = &ent->client->melee_attack;
    memset(attack, 0, sizeof(*attack));
    attack->active = true;
    attack->weapon_selection = ent->client->sword_selection;
    attack->alternating = g_meleetestalternate->value != 0;
    attack->reverse = attack->alternating && ent->client->melee_next_reverse;
    if (!attack->alternating)
        ent->client->melee_next_reverse = false;
    attack->start_frame = attack->last_frame = level.framenum;
    attack->spawn_frame = ent->client->respawn_framenum;
    VectorCopy(forward, attack->direction);
    VectorCopy(ent->s.origin, attack->origin);
    if (G_MeleeEquipped(ent->client->sword_selection) &&
        ent->client->ps.pmove.pm_type != PM_HEATHEN_ROLL &&
        !(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND))) {
        ent->client->ps.pmove.pm_type = PM_HEATHEN_ATTACK;
        ent->client->ps.pmove.pm_time = (weapon->complete * 100) >> PM_TIME_SHIFT;
        float length_xy = hypotf(forward[0], forward[1]);
        for (int i = 0; i < 2; i++) {
            ent->velocity[i] = length_xy > .001f ? forward[i] * weapon->step_speed / length_xy : 0;
            ent->client->ps.pmove.velocity[i] = COORD2SHORT(ent->velocity[i]);
        }
    }
    return true;
}

void G_UpdateMeleeTest(edict_t *ent)
{
    melee_test_attack_t *attack;
    vec3_t delta, eye;
    int age;
    const melee_weapon_t *weapon;

    if (!ent->client)
        return;
    if (!ent->client->melee_attack.active) {
        if (g_meleetest->value != 2 || !g_meleetestalternate->value || !MeleeTest_ActivePlayer(ent))
            ent->client->melee_next_reverse = false;
        return;
    }
    attack = &ent->client->melee_attack;
    weapon = G_MeleeWeapon(attack->weapon_selection);
    VectorSubtract(ent->s.origin, attack->origin, delta);
    // Never replay skipped active ticks or strike from an old spawn/teleport.
    if (g_meleetest->value != 2 || !MeleeTest_ActivePlayer(ent) ||
        level.framenum < attack->last_frame || level.framenum - attack->last_frame > 1 ||
        attack->spawn_frame != ent->client->respawn_framenum ||
        VectorLengthSquared(delta) > 128 * 128 ||
        ent->s.event == EV_PLAYER_TELEPORT || ent->s.event == EV_OTHER_TELEPORT ||
        (ent->client->ps.pmove.pm_flags & PMF_TIME_TELEPORT)) {
        G_CancelMeleeTest(ent);
        return;
    }
    if (level.framenum == attack->last_frame)
        return;
    attack->last_frame = level.framenum;
    VectorCopy(ent->s.origin, attack->origin);
    age = level.framenum - attack->start_frame;
    if (age >= weapon->complete) {
        bool next_reverse = attack->alternating && g_meleetestalternate->value && !attack->reverse;

        gi.cprintf(ent, PRINT_HIGH, "MELEE timed complete: dummy hits=%d blocked=%d (no sword friendly fire).\n",
                   attack->hit_count - attack->blocked_count, attack->blocked_count);
        if (!attack->hit_count && G_MeleeEquipped(ent->client->sword_selection))
            gi.centerprintf(ent, "MISS - approach and aim at the target.\n");
        G_CancelMeleeTest(ent);
        ent->client->melee_next_reverse = next_reverse;
        return;
    }
    if (G_MeleeEquipped(ent->client->sword_selection) &&
        ent->client->ps.pmove.pm_type != PM_HEATHEN_ROLL &&
        !(ent->client->ps.pmove.pm_flags & (PMF_TIME_TELEPORT | PMF_TIME_WATERJUMP | PMF_TIME_LAND))) {
        ent->client->ps.pmove.pm_type = PM_HEATHEN_ATTACK;
        ent->client->ps.pmove.pm_time = ((weapon->complete - age) * 100) >> PM_TIME_SHIFT;
    }
    if (age >= weapon->windup && age < weapon->contact_end) {
        // Aim is committed at request time, but reach follows the current
        // server eye. Ordinary movement never leaves a damaging ghost behind.
        VectorCopy(ent->s.origin, eye);
        eye[2] += ent->viewheight;
        MeleeTest_Sample(ent, eye, attack->direction, (age - weapon->windup) * 3, 3, attack->reverse, weapon,
                         attack->hit_numbers, &attack->hit_count, &attack->blocked_count);
    }
}

/*QUAKED misc_heathen_dummy (1 .6 0) (-16 -16 -24) (16 16 32)
Original placeholder training dummy. Fixed 100 HP; disappears when destroyed.
No AI, loot, XP, sounds or friendly fire. Optional g_meleetestpush ground shove.
Origin is player-height; stock damage knockback remains disabled.
*/
void SP_misc_heathen_dummy(edict_t *ent)
{
    ent->classname = "misc_heathen_dummy";
    ent->movetype = MOVETYPE_NONE;
    VectorClear(ent->velocity);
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

// Runtime fixtures belong to the requester slot, never to a map target group.
// Cleanup is independent of the attack gate and must not emit disconnect text.
void G_ClearMeleeTestTargets(edict_t *ent)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *dummy = &g_edicts[i];
        if (MeleeTest_IsDummy(dummy) && dummy->activator == ent)
            G_FreeEdict(dummy);
    }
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
    G_ClearMeleeTestTargets(ent);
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
