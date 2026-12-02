/* Actual central AI/melee modules, mocked engine collision and damage imports.
 * GPL-2.0-or-later. Not a live navigation/network acceptance test. */
#include "../src/game/g_local.h"
#include <assert.h>

static edict_t edicts[32];
static gclient_t clients[2];
edict_t *g_edicts = edicts;
game_import_t gi;
game_export_t globals;
game_locals_t game;
level_locals_t level;
static cvar_t gate, equipment, melee, guard, push, alternate, debug, progression, evade, repulse;
cvar_t *g_progression = &progression, *g_rogueevade = &evade, *g_magerepulse = &repulse;
cvar_t *g_sentinels = &gate, *g_swordequip = &equipment, *g_meleetest = &melee;
cvar_t *g_meleetestguard = &guard, *g_meleetestpush = &push;
cvar_t *g_meleetestalternate = &alternate, *g_meleearcdebug = &debug;
static int allocations, frees, links, player_damage, enemy_damage, queries, centers;
static int args;
static const char *action;
static char screen[256];
static bool wall, no_floor, steep, sight_wall, hit_wall;
static bool hidden[2];
static edict_t *sword_contact;
static edict_t *last_damaged;

static int argc_mock(void) { return args; }
static char *argv_mock(int i) { assert(i == 1); return (char *)action; }
static void print(edict_t *e, int priority, const char *fmt, ...) {}
static void center(edict_t *e, const char *fmt, ...)
{
    va_list ap;
    assert(e->client); centers++;
    va_start(ap, fmt); vsnprintf(screen, sizeof(screen), fmt, ap); va_end(ap);
}
static int model(const char *path) { assert(!strcmp(path, "models/heathen_sentinel/tris.md2")); return 23; }
static void link_mock(edict_t *e) { assert(e >= edicts + 11); links++; }
edict_t *G_Spawn(void)
{
    for (int i = 11; i < 32; i++) if (!edicts[i].inuse) {
        memset(&edicts[i], 0, sizeof(edicts[i]));
        edicts[i].inuse = true; edicts[i].s.number = i; allocations++; return &edicts[i];
    }
    assert(false); return NULL;
}
void G_FreeEdict(edict_t *e) { assert(e >= edicts + 11); memset(e, 0, sizeof(*e)); frees++; }
void debris_die(edict_t *e, edict_t *inflictor, edict_t *a, int d, vec3_t p) { G_FreeEdict(e); }
void G_StopSwordPractice(edict_t *e) { memset(&e->client->sword_practice, 0, sizeof(e->client->sword_practice)); }
static trace_t q_gameabi trace_mock(const vec3_t start, const vec3_t mins, const vec3_t maxs,
                                    const vec3_t end, edict_t *ignore, int mask)
{
    trace_t t = { 0 };
    queries++; t.fraction = 1; VectorCopy(end, t.endpos);
    if (mins && mins[0] == -2) {
        assert(ignore->client && mask == MASK_SHOT && fabsf(Distance(start, end) - 60) < .001f);
        t.ent = sword_contact; if (t.ent) t.fraction = .5f;
    } else if (!mins) {
        assert(ignore >= edicts + 11 && mask == MASK_SHOT);
        for (int i = 1; i <= 2; i++) if (fabsf(end[0] - edicts[i].s.origin[0]) < .01f &&
                fabsf(end[1] - edicts[i].s.origin[1]) < .01f) {
            t.ent = &edicts[i]; t.fraction = .8f;
            if (hidden[i - 1] || sight_wall || (hit_wall && ignore->sentinel.phase == SENTINEL_RECOVER))
                t.ent = edicts;
            break;
        }
    } else {
        assert(mask == MASK_PLAYERSOLID && mins[0] == -16 && maxs[2] == 32);
        if (end[2] < start[2]) {
            t.fraction = no_floor ? 1 : .2f; t.ent = edicts;
            t.plane.normal[2] = steep ? .3f : 1;
            VectorCopy(start, t.endpos);
        } else if (wall) { t.fraction = .2f; t.ent = edicts; }
    }
    return t;
}
void T_Damage(edict_t *target, edict_t *inflictor, edict_t *attacker, const vec3_t dir,
              vec3_t point, const vec3_t normal, int damage, int knockback, int flags, int mod)
{
    assert(!knockback && !flags && mod == MOD_HIT && inflictor == attacker);
    if (target->client) {
        assert(!attacker->client && damage == 10); player_damage++;
    } else {
        assert(attacker->client && damage == 25); enemy_damage++;
    }
    last_damaged = target;
    target->health -= damage;
    if (target->health <= 0 && target->die) target->die(target, inflictor, attacker, damage, point);
}
int G_CharacterSwordDamage(const edict_t *ent,int base) { return base; }
int G_CharacterIncomingDamage(const edict_t *ent,int base) { return base; }
int G_CharacterParryFrames(const edict_t *ent) { return BASE_FRAMERATE; }
void G_CharacterKilled(edict_t *target,edict_t *attacker) {}
void G_DropSentinelLoot(edict_t *target) {}
/* ANGLES */
/* MELEE */
/* SENTINEL */
/* GUARD */
/* COMMAND */

static void reset(void)
{
    memset(edicts, 0, sizeof(edicts)); memset(clients, 0, sizeof(clients));
    memset(&level, 0, sizeof(level));
    allocations = frees = links = player_damage = enemy_damage = queries = centers = 0;
    wall = no_floor = steep = sight_wall = hit_wall = false;
    hidden[0] = hidden[1] = false; sword_contact = last_damaged = NULL;
    gate.value = equipment.value = 1; melee.value = 2;
    guard.value = push.value = alternate.value = debug.value = 0;
    progression.value = evade.value = repulse.value = 0;
    level.framenum = 100; game.maxclients = 2; globals.num_edicts = 32;
    args = 2; action = "start"; screen[0] = 0;
    for (int i = 1; i <= 2; i++) {
        edicts[i].inuse = true; edicts[i].client = &clients[i - 1]; edicts[i].health = 100;
        edicts[i].groundentity = edicts;
        edicts[i].takedamage = DAMAGE_YES; edicts[i].viewheight = 22;
        clients[i - 1].pers.connected = true; clients[i - 1].sword_selection = SWORD_EQUIP_SWORD;
        edicts[i].s.origin[0] = i == 1 ? 60 : 200;
    }
    gi.argc = argc_mock; gi.argv = argv_mock; gi.cprintf = print; gi.centerprintf = center;
    gi.trace = trace_mock; gi.modelindex = model; gi.linkentity = link_mock;
}
static edict_t *spawn(void) { edict_t *e = G_Spawn(); SP_monster_heathen_sentinel(e); return e; }
static void ticks(int count) { while (count--) { level.framenum++; G_UpdateSentinels(); } }
static void swing(edict_t *player)
{
    vec3_t direction = { -1, 0, 0 };
    assert(G_StartMeleeTest(player, direction));
    for (int i = 0; i < 8; i++) { level.framenum++; G_UpdateMeleeTest(player); }
}
int main(void)
{
    reset(); edict_t *e = spawn();
    assert(e->health == 150 && e->solid == SOLID_BBOX && !e->owner && !(e->svflags & SVF_MONSTER));
    ticks(9); assert(e->sentinel.phase == SENTINEL_IDLE && !player_damage);
    ticks(1); assert(e->sentinel.phase == SENTINEL_WINDUP && e->enemy == &edicts[1]);
    assert(e->s.effects == EF_COLOR_SHELL && e->s.renderfx == RF_SHELL_RED && e->s.frame == 46);
    assert(strstr(screen, "WINDUP"));
    ticks(5); assert(!player_damage); ticks(1);
    assert(player_damage == 1 && edicts[1].health == 90 && !e->s.effects && e->sentinel.phase == SENTINEL_RECOVER);
    assert(last_damaged == &edicts[1] && strstr(screen, "your health 90"));
    ticks(9); assert(player_damage == 1); // No repeat damage during recovery.
    ticks(1); assert(e->sentinel.phase == SENTINEL_WINDUP);
    // Holding guard blocks only frontal hits. Fresh input near impact parries
    // once and creates a longer, visibly blue counterattack opportunity.
    reset(); e=spawn(); clients[0].v_angle[YAW]=180;
    clients[0].buttons=BUTTON_USE; G_RecordSwordGuard(&edicts[1]); ticks(16);
    assert(!player_damage && edicts[1].health==100 && strstr(screen,"BLOCK"));
    reset(); e=spawn(); ticks(15); clients[0].v_angle[YAW]=180;
    clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);ticks(1);
    assert(!player_damage && e->sentinel.phase==SENTINEL_STAGGER && strstr(screen,"PARRY"));
    assert(e->s.renderfx==RF_SHELL_BLUE);ticks(11);
    assert(e->sentinel.phase==SENTINEL_STAGGER && !player_damage);
    ticks(1);assert(e->sentinel.phase==SENTINEL_WINDUP);
    reset();e=spawn();clients[0].v_angle[YAW]=0;clients[0].buttons=BUTTON_USE;
    G_RecordSwordGuard(&edicts[1]);ticks(16);assert(player_damage==1); // Rear hit.
    // Multiple input packets in one server tick cannot refresh the window;
    // releasing/re-raising and equipment changes preserve rearm cooldown.
    reset();vec3_t incoming={0,0,0};clients[0].v_angle[YAW]=180;
    clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_PARRY);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_BLOCK);
    clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_BLOCK);
    clients[0].buttons=0;G_RecordSwordGuard(&edicts[1]);
    clients[0].buttons=BUTTON_USE;clients[0].oldbuttons=0;G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_BLOCK);
    G_ClearSwordGuard(&edicts[1]);G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_BLOCK);
    level.framenum+=10;G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_PARRY);
    for(int reason=0;reason<9;reason++) {
        reset();clients[0].v_angle[YAW]=180;clients[0].buttons=BUTTON_USE;
        G_RecordSwordGuard(&edicts[1]);
        if(reason==0)equipment.value=0;
        if(reason==1)melee.value=0;
        if(reason==2)clients[0].sword_selection=SWORD_EQUIP_STOCK;
        if(reason==3)edicts[1].health=0;
        if(reason==4)clients[0].resp.spectator=true;
        if(reason==5)clients[0].pers.connected=false;
        if(reason==6)edicts[1].s.event=EV_PLAYER_TELEPORT;
        if(reason==7)clients[0].v_angle[YAW]=NAN;
        if(reason==8)level.intermission_framenum=1;
        assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_NONE);
        G_RecordSwordGuard(&edicts[1]);assert(!clients[0].sword_guard.held);
    }
    reset();clients[0].v_angle[YAW]=180;clients[0].buttons=BUTTON_USE;
    G_RecordSwordGuard(&edicts[1]);level.framenum+=2;
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_BLOCK); // Window expired.
    // Cannot attack and defend simultaneously, including diagnostic requests.
    assert(!G_StartMeleeTest(&edicts[1],(vec3_t){-1,0,0}));
    clients[0].melee_attack.active=true;G_RecordSwordGuard(&edicts[1]);
    assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_NONE);
    clients[0].melee_attack.active=false;clients[0].buttons=0;G_RecordSwordGuard(&edicts[1]);
    assert(!clients[0].sword_guard.held && G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_NONE);
    // No aim tracking, wall penetration, spawn/teleport hits or queued replay.
    for (int reason = 0; reason < 9; reason++) {
        reset(); e = spawn(); ticks(10);
        switch (reason) {
        case 0: edicts[1].s.origin[1] = 100; break;
        case 1: edicts[1].s.origin[0] = -60; break;
        case 2: edicts[1].s.origin[2] = 80; break;
        case 3: hit_wall = true; break;
        case 4: clients[0].respawn_framenum++; break;
        case 5: edicts[1].s.event = EV_PLAYER_TELEPORT; break;
        case 6: clients[0].resp.spectator = true; break;
        case 7: clients[0].pers.connected = false; break;
        case 8: edicts[1].health = 0; break;
        }
        ticks(6); assert(!player_damage && edicts[2].health == 100);
    }
    reset(); e = spawn(); ticks(10); level.framenum += 6; G_UpdateSentinels();
    assert(!player_damage && e->sentinel.phase == SENTINEL_IDLE); // Skipped ticks cancel.
    G_UpdateSentinels(); assert(!player_damage); // Duplicate tick is inert.
    reset(); e = spawn(); ticks(10); gate.value = 0; ticks(1); assert(!e->s.effects && !player_damage);
    reset(); e = spawn(); ticks(10); level.intermission_framenum = 1; ticks(6); assert(!player_damage);
    // Nearest visible live co-op player, never a spectator or occluded target.
    reset(); e = spawn(); hidden[0] = true; ticks(10);
    assert(e->s.origin[0] == 8 && e->sentinel.phase == SENTINEL_IDLE);
    reset(); e = spawn(); clients[0].resp.spectator = true; edicts[2].s.origin[0] = 50; ticks(10);
    assert(e->enemy == &edicts[2]); ticks(6); assert(last_damaged == &edicts[2] && edicts[1].health == 100);
    // Chase only fully clear, supported steps; no falling through ledges.
    for (int reason = 0; reason < 4; reason++) {
        reset(); e = spawn(); edicts[1].s.origin[0] = 100; hidden[1] = true;
        if (reason == 0) wall = true;
        if (reason == 1) no_floor = true;
        if (reason == 2) steep = true;
        if (reason == 3) sight_wall = true;
        ticks(12); assert(e->s.origin[0] == 0 && !player_damage);
    }
    reset(); e = spawn(); edicts[1].s.origin[0] = 100; hidden[1] = true; ticks(12);
    assert(e->s.origin[0] == 24 && !player_damage);
    // Either co-op player's existing timed sword path can defeat the enemy;
    // guard/shove toggles apply only to dummies, not this new target type.
    reset(); e = spawn(); sword_contact = e; guard.value = push.value = 1;
    for (int i = 0; i < 6; i++) {
        swing(&edicts[1 + i % 2]);
        if (i < 5) assert(e->health == 125 - 25 * i);
    }
    assert(enemy_damage == 6 && !e->inuse && !player_damage && frees == 1);
    reset(); e = spawn(); sword_contact = &edicts[2]; swing(&edicts[1]);
    assert(!enemy_damage && !player_damage); // Friendly remains a blocker only.
    reset(); e = spawn(); sword_contact = e; gate.value = 0; swing(&edicts[1]); assert(e->health == 150);
    reset(); e = spawn(); sword_contact = e; e->classname = "unrelated"; swing(&edicts[1]); assert(e->health == 150);
    // Runtime placement is explicit, gated, bounded to one per requester,
    // preserves other players' encounters, and never ignores them as owners.
    reset(); gate.value = 0; Cmd_Sentinel_f(&edicts[1]); assert(!allocations && strstr(screen, "host settings"));
    reset(); action = "bad"; Cmd_Sentinel_f(&edicts[1]); assert(!allocations);
    reset(); wall = true; Cmd_Sentinel_f(&edicts[1]); assert(!allocations);
    reset(); no_floor = true; Cmd_Sentinel_f(&edicts[1]); assert(!allocations);
    reset(); Cmd_Sentinel_f(&edicts[1]); assert(allocations == 1 && edicts[11].s.origin[0] == 252);
    assert(edicts[11].style == SENTINEL_RUNTIME_STYLE && edicts[11].activator == &edicts[1] && !edicts[11].owner);
    Cmd_Sentinel_f(&edicts[1]); assert(allocations == 1);
    Cmd_Sentinel_f(&edicts[2]); assert(allocations == 2);
    action = "stop"; gate.value = 0; Cmd_Sentinel_f(&edicts[1]);
    assert(!edicts[11].inuse && edicts[12].inuse); ticks(1); assert(!edicts[12].inuse);
    for (int reason = 0; reason < 5; reason++) {
        reset(); Cmd_Sentinel_f(&edicts[1]);
        if (reason == 0) edicts[1].health = 0;
        if (reason == 1) clients[0].pers.connected = false;
        if (reason == 2) clients[0].sword_selection = SWORD_EQUIP_STOCK;
        if (reason == 3) clients[0].respawn_framenum++;
        if (reason == 4) edicts[1].s.origin[0] = 2000;
        ticks(1); assert(!edicts[11].inuse);
    }
    reset(); e = spawn(); e->s.origin[0] = NAN; ticks(1); assert(!e->inuse);
    reset(); e = spawn(); ticks(10); G_ResetSentinel(e); assert(!e->enemy && !e->s.effects);
    assert(e->sentinel.phase_frame == level.framenum + 10 && e->health == 150);
    return 0;
}
