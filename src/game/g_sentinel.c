/* Original bounded co-op melee enemy. GPL-2.0-or-later.
 * Central server AI, not stock monster assets, callbacks or client hit claims.
 */
#include "g_local.h"

void debris_die(edict_t *self, edict_t *inflictor, edict_t *attacker, int damage, vec3_t point);

static bool Sentinel_Is(const edict_t *ent)
{
    return ent && ent->inuse && !ent->client && ent->classname &&
           !strcmp(ent->classname, "monster_heathen_sentinel");
}

static bool Sentinel_Player(const edict_t *ent)
{
    if (!ent || !ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->health <= 0 || ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum ||
        ent->s.event == EV_PLAYER_TELEPORT || ent->s.event == EV_OTHER_TELEPORT ||
        (ent->client->ps.pmove.pm_flags & PMF_TIME_TELEPORT))
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

// Mage's first defensive spell: one visible original sentinel, no damage/XP,
// player pull, arbitrary entity manipulation or client-provided target number.
bool G_RepelSentinel(edict_t *ent)
{
    edict_t *target = NULL;
    vec3_t angles = { 0 }, forward, eye, delta, wanted, down;
    float nearest = 112 * 112;
    trace_t path, floor;

    if (!g_magerepulse->value || !g_progression->value || !g_sentinels->value ||
        !g_swordequip->value || g_meleetest->value != 2 || !Sentinel_Player(ent) ||
        ent->client->pers.character.class_id != 3 || !G_MeleeEquipped(ent->client->sword_selection))
        return false;
    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    VectorCopy(ent->s.origin, eye);
    eye[2] += ent->viewheight;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *enemy = &g_edicts[i];
        vec3_t point;
        float distance;
        trace_t sight;

        if (!Sentinel_Is(enemy) || (enemy->spawnflags & SF_SENTINEL_DORMANT) || enemy->health <= 0)
            continue;
        VectorSubtract(enemy->s.origin, ent->s.origin, delta);
        distance = VectorLengthSquared(delta);
        if (!isfinite(distance) || distance < 1 || distance > nearest || fabsf(delta[2]) > 48)
            continue;
        delta[2] = 0;
        float planar = VectorLength(delta);
        if (planar < .01f || DotProduct(delta, forward) < .5f * planar)
            continue;
        VectorCopy(enemy->s.origin, point);
        point[2] += 20;
        sight = gi.trace(eye, NULL, NULL, point, ent, MASK_SHOT);
        if (sight.startsolid || sight.allsolid || sight.ent != enemy)
            continue;
        target = enemy;
        nearest = distance;
    }
    if (!target) {
        gi.centerprintf(ent, "REPULSE - no visible sentinel in front.\n");
        return false;
    }
    VectorSubtract(target->s.origin, ent->s.origin, delta);
    delta[2] = 0;
    float length = VectorLength(delta);
    if (!isfinite(length) || length < .01f)
        return false;
    VectorMA(target->s.origin, 64 / length, delta, wanted);
    path = gi.trace(target->s.origin, target->mins, target->maxs, wanted, target, MASK_PLAYERSOLID);
    if (path.startsolid || path.allsolid || path.fraction <= .01f)
        goto blocked;
    VectorCopy(path.endpos, down);
    down[2] -= 16;
    floor = gi.trace(path.endpos, target->mins, target->maxs, down, target, MASK_PLAYERSOLID);
    if (floor.startsolid || floor.allsolid || floor.fraction == 1 || !floor.ent ||
        floor.plane.normal[2] < .7f || (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP) ||
        !isfinite(DistanceSquared(floor.endpos, target->sentinel.home)) ||
        DistanceSquared(floor.endpos, target->sentinel.home) > 768 * 768)
        goto blocked;
    VectorCopy(floor.endpos, target->s.origin);
    target->sentinel.phase = SENTINEL_RECOVER;
    target->sentinel.phase_frame = level.framenum + 6;
    target->enemy = NULL;
    target->s.effects = target->s.renderfx = 0;
    target->s.frame = 0;
    gi.linkentity(target);
    gi.centerprintf(ent, "REPULSE - sentinel pushed back!\n");
    return true;
blocked:
    gi.centerprintf(ent, "REPULSE - no safe room to push.\n");
    return false;
}

void G_ResetSentinel(edict_t *ent)
{
    memset(&ent->sentinel, 0, sizeof(ent->sentinel));
    VectorCopy(ent->s.origin, ent->sentinel.home);
    ent->sentinel.last_frame = level.framenum;
    ent->sentinel.phase_frame = level.framenum + BASE_FRAMERATE;
    ent->enemy = NULL;
    ent->s.frame = 0;
    ent->s.effects = ent->s.renderfx = 0;
    VectorClear(ent->velocity);
}

// Saved use callback for an authored encounter. No spawn allocation, health
// refill, telefrag, per-player ownership or client-supplied entity selection.
void G_ActivateSentinel(edict_t *self, edict_t *other, edict_t *activator)
{
    vec3_t start, end, origin;
    trace_t floor, occupied;

    if (!Sentinel_Is(self) || !(self->spawnflags & SF_SENTINEL_DORMANT) ||
        self->health <= 0 || !Sentinel_Player(activator) ||
        !g_sentinels->value || !g_swordequip->value || g_meleetest->value != 2)
        return;
    for (int i = 0; i < 3; i++)
        if (!isfinite(self->s.origin[i]))
            return;
    VectorCopy(self->s.origin, start);
    VectorCopy(self->s.origin, end);
    start[2] += 16;
    end[2] -= 64;
    floor = gi.trace(start, self->mins, self->maxs, end, self, MASK_PLAYERSOLID);
    if (floor.startsolid || floor.allsolid || floor.fraction >= 1 ||
        !floor.ent || floor.plane.normal[2] < .7f ||
        (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP))
        return;
    VectorCopy(floor.endpos, origin);
    // Keep the stationary overlap test above the floor's contact plane.
    origin[2] += .125f;
    occupied = gi.trace(origin, self->mins, self->maxs, origin, self, MASK_PLAYERSOLID);
    if (occupied.startsolid || occupied.allsolid || occupied.fraction < 1)
        return;
    VectorCopy(origin, self->s.origin);
    self->spawnflags &= ~SF_SENTINEL_DORMANT;
    self->svflags &= ~SVF_NOCLIENT;
    self->solid = SOLID_BBOX;
    self->takedamage = DAMAGE_YES;
    self->use = NULL; // Shared one-shot transition, not a respawning wave.
    G_ResetSentinel(self);
    gi.linkentity(self);
}

/*QUAKED monster_heathen_sentinel (0.8 0.2 0.15) (-16 -16 -24) (16 16 32)
Original 150 HP combat sentinel. Enable host g_sentinels 1 and g_meleetest 2.
Spawnflags 1 starts dormant; requires targetname and a trigger to activate it.
Chases visible live players on supported open floor. Commits a 0.6-second
windup before a short 10-damage melee strike, then recovers for 1 second.
No navigation, stock monster sounds or friendly-fire sword damage.
Existing host-gated progression and loot policy is unchanged.
*/
void SP_monster_heathen_sentinel(edict_t *ent)
{
    ent->classname = "monster_heathen_sentinel";
    ent->movetype = MOVETYPE_NONE;
    ent->solid = SOLID_BBOX;
    VectorSet(ent->mins, -16, -16, -24);
    VectorSet(ent->maxs, 16, 16, 32);
    ent->s.modelindex = gi.modelindex("models/heathen_sentinel/tris.md2");
    ent->health = ent->max_health = 150;
    ent->count = 0; // One confirmed-death progression receipt per spawn.
    ent->takedamage = DAMAGE_YES;
    ent->flags |= FL_NO_KNOCKBACK;
    // No SVF_MONSTER: stock surprise damage, AI and monster bookkeeping are
    // intentionally not used. The existing save-registered death only frees.
    ent->die = debris_die;
    G_ResetSentinel(ent);
    if (ent->spawnflags & SF_SENTINEL_DORMANT) {
        if (!ent->targetname || !*ent->targetname) {
            gi.dprintf("Dormant sentinel requires targetname; removed.\n");
            G_FreeEdict(ent);
            return;
        }
        ent->svflags |= SVF_NOCLIENT;
        ent->solid = SOLID_NOT;
        ent->takedamage = DAMAGE_NO;
        ent->use = G_ActivateSentinel;
    }
    gi.linkentity(ent);
}

void G_ClearSentinels(edict_t *ent)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++)
        if (Sentinel_Is(&g_edicts[i]) && g_edicts[i].style == SENTINEL_RUNTIME_STYLE &&
            g_edicts[i].activator == ent)
            G_FreeEdict(&g_edicts[i]);
}

void G_SentinelEncounter(edict_t *ent, bool clear)
{
    static const vec3_t mins = { -16, -16, -24 }, maxs = { 16, 16, 32 };
    vec3_t angles = { 0 }, forward, wanted, down;
    trace_t path, floor;
    edict_t *sentinel;

    if (!ent->client)
        return;
    if (clear) {
        G_ClearSentinels(ent);
        gi.centerprintf(ent, "Your sentinel encounter stopped.\n");
        return;
    }
    if (!Sentinel_Player(ent))
        return;
    if (!g_sentinels->value || !g_swordequip->value || g_meleetest->value != 2) {
        gi.centerprintf(ent, "Combat needs host settings:\nset g_sentinels 1\nset g_swordequip 1\nset g_meleetest 2\n");
        return;
    }
    if (!G_MeleeEquipped(ent->client->sword_selection)) {
        gi.centerprintf(ent, "Select sword or axe in Equipment first.\n");
        return;
    }
    if (ent->client->melee_attack.active || (ent->client->melee_swung &&
        level.framenum >= ent->client->melee_swing_frame &&
        level.framenum - ent->client->melee_swing_frame < BASE_FRAMERATE))
        return;
    ent->client->melee_swung = true;
    ent->client->melee_swing_frame = level.framenum;
    // Keep a live encounter on failed replacement. Successful placement never
    // teleports an enemy into the requester or ignores the other player.
    angles[YAW] = ent->client->v_angle[YAW];
    AngleVectors(angles, forward, NULL, NULL);
    VectorMA(ent->s.origin, 192, forward, wanted);
    path = gi.trace(ent->s.origin, mins, maxs, wanted, ent, MASK_PLAYERSOLID);
    VectorCopy(wanted, down);
    down[2] -= 128;
    floor = gi.trace(wanted, mins, maxs, down, ent, MASK_PLAYERSOLID);
    if (path.startsolid || path.allsolid || path.fraction < 1 ||
        floor.startsolid || floor.allsolid || floor.fraction == 1 ||
        floor.plane.normal[2] < 0.7f || !floor.ent ||
        (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP)) {
        gi.centerprintf(ent, "No safe encounter placement.\nFace a larger open floor and retry.\n");
        return;
    }
    G_ClearSentinels(ent);
    G_StopSwordPractice(ent);
    G_ClearMeleeTestTargets(ent);
    sentinel = G_Spawn();
    VectorCopy(floor.endpos, sentinel->s.origin);
    sentinel->s.angles[YAW] = angles[YAW] + 180;
    sentinel->activator = ent; // NOT owner: traces must collide with players.
    sentinel->style = SENTINEL_RUNTIME_STYLE;
    SP_monster_heathen_sentinel(sentinel);
    sentinel->sentinel.owner_spawn = ent->client->respawn_framenum;
    gi.centerprintf(ent, "SENTINEL - 150 HP\nCounterattack between its strikes.\nDodge or guard its red windup, then counterattack.\n");
}

static edict_t *Sentinel_FindPlayer(edict_t *self)
{
    edict_t *best = NULL;
    float best_distance = 512 * 512;
    vec3_t eye, target;

    VectorCopy(self->s.origin, eye);
    eye[2] += 20;
    for (int i = 1; i <= game.maxclients; i++) {
        edict_t *player = &g_edicts[i];
        trace_t sight;
        float distance;

        if (!Sentinel_Player(player))
            continue;
        distance = DistanceSquared(self->s.origin, player->s.origin);
        if (distance >= best_distance || fabsf(player->s.origin[2] - self->s.origin[2]) > 64 ||
            DistanceSquared(player->s.origin, self->sentinel.home) > 768 * 768)
            continue;
        VectorCopy(player->s.origin, target);
        target[2] += player->viewheight;
        sight = gi.trace(eye, NULL, NULL, target, self, MASK_SHOT);
        if (sight.startsolid || sight.allsolid || (sight.fraction < 1 && sight.ent != player))
            continue;
        best = player;
        best_distance = distance;
    }
    return best;
}

static void Sentinel_Move(edict_t *self, const vec3_t direction, float distance)
{
    vec3_t wanted, down;
    trace_t path, floor;

    VectorMA(self->s.origin, min(8.0f, distance - 48), direction, wanted);
    if (DistanceSquared(wanted, self->sentinel.home) > 768 * 768)
        return;
    path = gi.trace(self->s.origin, self->mins, self->maxs, wanted, self, MASK_PLAYERSOLID);
    if (path.startsolid || path.allsolid || path.fraction < 1)
        return;
    VectorCopy(wanted, down);
    down[2] -= 16;
    floor = gi.trace(wanted, self->mins, self->maxs, down, self, MASK_PLAYERSOLID);
    if (floor.startsolid || floor.allsolid || floor.fraction == 1 ||
        floor.plane.normal[2] < 0.7f || !floor.ent ||
        (floor.ent != g_edicts && floor.ent->solid != SOLID_BSP))
        return;
    VectorCopy(floor.endpos, self->s.origin);
    self->s.frame = 40 + level.framenum % 6;
    gi.linkentity(self);
}

static void Sentinel_Strike(edict_t *self)
{
    edict_t *target = self->enemy;
    vec3_t delta, eye, end;
    trace_t hit;
    float distance;

    if (!Sentinel_Player(target) || target->client->respawn_framenum != self->sentinel.target_spawn)
        return;
    VectorSubtract(target->s.origin, self->s.origin, delta);
    if (fabsf(delta[2]) > 40)
        return;
    delta[2] = 0;
    distance = VectorLength(delta);
    if (!isfinite(distance) || distance < .01f || distance > 72 ||
        DotProduct(delta, self->sentinel.direction) < .7f * distance)
        return;
    VectorCopy(self->s.origin, eye);
    eye[2] += 20;
    VectorCopy(target->s.origin, end);
    end[2] += target->viewheight;
    hit = gi.trace(eye, NULL, NULL, end, self, MASK_SHOT);
    if (hit.startsolid || hit.allsolid || hit.ent != target)
        return; // Any wall, player or prop blocks: no retargeting mid-stroke.
    if (G_RogueEvading(target)) {
        gi.centerprintf(target, "EVADE - sentinel missed!\nYour health %d\n", target->health);
        return;
    }
    sword_defense_t defense = G_CheckSwordGuard(target, self->s.origin);
    if (defense == SWORD_DEFENSE_PARRY) {
        self->sentinel.phase = SENTINEL_STAGGER;
        self->sentinel.phase_frame = level.framenum + 12;
        self->s.effects = EF_COLOR_SHELL;
        self->s.renderfx = RF_SHELL_BLUE;
        if (target->client->skill_trial.defender >= 2 && g_progression->value)
            gi.centerprintf(target, "PARRY - keep RMB held!\nHold LMB now for a fast shield bash.\n");
        else
            gi.centerprintf(target, "PARRY - sentinel staggered!\nCounterattack now.\n");
        return;
    }
    if (defense == SWORD_DEFENSE_BLOCK) {
        gi.centerprintf(target, "BLOCK - your health %d\n", target->health);
        return;
    }
    T_Damage(target, self, self, self->sentinel.direction, hit.endpos,
             hit.plane.normal, 10, 0, 0, MOD_HIT);
    if (target->health > 0)
        gi.centerprintf(target, "SENTINEL HIT - your health %d\n", target->health);
}

void G_UpdateSentinels(void)
{
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *self = &g_edicts[i];
        sentinel_state_t *state = &self->sentinel;
        edict_t *target;
        vec3_t delta;
        float distance;
        bool valid = true;

        if (!Sentinel_Is(self) || (self->spawnflags & SF_SENTINEL_DORMANT))
            continue;
        if (self->style == SENTINEL_RUNTIME_STYLE &&
            (!g_sentinels->value || !g_swordequip->value || g_meleetest->value != 2 ||
             !Sentinel_Player(self->activator) ||
             self->activator->client->respawn_framenum != state->owner_spawn ||
             !G_MeleeEquipped(self->activator->client->sword_selection) ||
             DistanceSquared(self->activator->s.origin, state->home) > 768 * 768)) {
            G_FreeEdict(self);
            continue;
        }
        for (int j = 0; j < 3; j++)
            if (!isfinite(self->s.origin[j]) || !isfinite(state->home[j]))
                valid = false;
        if (!valid || self->health <= 0) {
            G_FreeEdict(self);
            continue;
        }
        if (state->last_frame == level.framenum)
            continue;
        if (!g_sentinels->value || g_meleetest->value != 2 || level.intermission_framenum ||
            level.framenum - state->last_frame != 1) {
            G_ResetSentinel(self);
            continue;
        }
        state->last_frame = level.framenum;
        self->s.frame = 0;
        if (state->phase == SENTINEL_WINDUP) {
            self->s.effects = EF_COLOR_SHELL;
            self->s.renderfx = RF_SHELL_RED;
            self->s.frame = 46;
            if (level.framenum >= state->phase_frame) {
                state->phase = SENTINEL_RECOVER;
                state->phase_frame = level.framenum + BASE_FRAMERATE;
                self->s.effects = self->s.renderfx = 0;
                self->s.frame = 47;
                Sentinel_Strike(self);
            }
            continue;
        }
        self->s.effects = self->s.renderfx = 0;
        if (state->phase == SENTINEL_STAGGER && level.framenum < state->phase_frame) {
            self->s.effects = EF_COLOR_SHELL;
            self->s.renderfx = RF_SHELL_BLUE;
        }
        if (level.framenum < state->phase_frame)
            continue;
        state->phase = SENTINEL_IDLE;
        target = Sentinel_FindPlayer(self);
        if (!target)
            continue;
        VectorSubtract(target->s.origin, self->s.origin, delta);
        delta[2] = 0;
        distance = VectorLength(delta);
        if (!isfinite(distance) || distance < .01f)
            continue;
        VectorScale(delta, 1 / distance, delta);
        self->s.angles[YAW] = RAD2DEG(atan2f(delta[1], delta[0]));
        if (distance <= 64) {
            state->phase = SENTINEL_WINDUP;
            state->phase_frame = level.framenum + 6;
            state->target_spawn = target->client->respawn_framenum;
            VectorCopy(delta, state->direction);
            self->enemy = target;
            self->s.effects = EF_COLOR_SHELL;
            self->s.renderfx = RF_SHELL_RED;
            self->s.frame = 46;
            gi.centerprintf(target, "SENTINEL WINDUP - dodge or guard!\n");
        } else {
            Sentinel_Move(self, delta, distance);
        }
    }
}
