/* Actual practice and melee modules; collision and damage imports mocked.
 * GPL-2.0-or-later. Not a live BSP/network or save round-trip test. */
#include "../src/game/g_local.h"
#include <assert.h>

static edict_t edicts[24];
static gclient_t clients[2];
edict_t *g_edicts = edicts;
game_import_t gi;
game_export_t globals;
game_locals_t game;
level_locals_t level;
static cvar_t gate, equip, guard, push, alternate, debug;
static cvar_t sentinel_gate;
cvar_t *g_sentinels=&sentinel_gate;
cvar_t *g_meleetest = &gate, *g_swordequip = &equip;
cvar_t *g_meleetestguard = &guard, *g_meleetestpush = &push;
cvar_t *g_meleetestalternate = &alternate, *g_meleearcdebug = &debug;
static int allocations, frees, queries, damages, centers, arg_count;
static int center_owner;
static const char *action;
static char screen[256];
static enum { INITIAL, RESPAWN, ATTACK } trace_mode;
static bool wall, occupied, no_floor, steep, player_floor, miss;
static edict_t *requester;
static edict_t *contact;

static int argc_mock(void) { return arg_count; }
static char *argv_mock(int i) { assert(i == 1); return (char *)action; }
static void print(edict_t *ent, int priority, const char *fmt, ...) {}
static void center(edict_t *ent, const char *fmt, ...)
{
    va_list ap;
    centers++;
    center_owner = ent - edicts;
    va_start(ap, fmt);
    vsnprintf(screen, sizeof(screen), fmt, ap);
    va_end(ap);
}
static int model(const char *path) { assert(!strcmp(path, "players/male/tris.md2")); return 17; }
static void link_mock(edict_t *e) { assert(e >= edicts + 11 && e < edicts + 24); }
static trace_t q_gameabi trace_mock(const vec3_t start, const vec3_t mins, const vec3_t maxs,
                                    const vec3_t end, edict_t *ignore, int mask)
{
    trace_t t = { 0 };
    int index = queries++;
    t.fraction = 1;
    VectorCopy(end, t.endpos);
    if (trace_mode == ATTACK) {
        assert(ignore == requester && mask == MASK_SHOT && mins[0] == -2);
        assert(fabsf(Distance(start, end) - 60) < .001f);
        if (!miss) { t.fraction = .5f; t.ent = contact; }
        return t;
    }
    assert(mask == MASK_PLAYERSOLID && mins[0] == -16 && maxs[2] == 32);
    assert(ignore == (trace_mode == INITIAL ? requester : NULL));
    assert(index < 2);
    if (index == 0) {
        if (trace_mode == INITIAL) assert(fabsf(Distance(start, end) - 96) < .001f);
        else assert(VectorCompare(start, end));
        t.startsolid = occupied;
        if (wall) t.fraction = .5f;
    } else {
        assert(end[0] == start[0] && end[1] == start[1] && end[2] < start[2]);
        t.fraction = no_floor ? 1 : .2f;
        t.ent = player_floor ? &edicts[2] : edicts;
        t.plane.normal[2] = steep ? .5f : 1;
        VectorCopy(start, t.endpos);
        // Stable synthetic support at the same height as the recorded anchor.
        if (trace_mode == RESPAWN) t.endpos[2] -= 2;
    }
    return t;
}
edict_t *G_Spawn(void)
{
    for (int i = 11; i < 24; i++) {
        if (edicts[i].inuse) continue;
        memset(&edicts[i], 0, sizeof(edicts[i]));
        edicts[i].inuse = true;
        edicts[i].s.number = i;
        allocations++;
        return &edicts[i];
    }
    assert(false); return NULL;
}
void G_FreeEdict(edict_t *e) { assert(e >= edicts + 11); memset(e, 0, sizeof(*e)); frees++; }
void debris_die(edict_t *e, edict_t *i, edict_t *a, int d, vec3_t p) { G_FreeEdict(e); }
void T_Damage(edict_t *e, edict_t *inflictor, edict_t *attacker, const vec3_t dir,
              vec3_t p, const vec3_t n, int damage, int knockback, int flags, int mod)
{
    assert(!e->client && inflictor == requester && attacker == requester);
    assert(damage == 25 && !knockback && !flags && mod == MOD_HIT);
    damages++;
    e->health -= damage;
    if (e->health <= 0) e->die(e, inflictor, attacker, damage, p);
}
int G_CharacterSwordDamage(const edict_t *ent,int base) { return base; }
/* ANGLES */
/* MELEE */
/* PRACTICE */
/* COMMAND */

static void reset(void)
{
    memset(edicts, 0, sizeof(edicts)); memset(clients, 0, sizeof(clients));
    memset(&level, 0, sizeof(level));
    allocations = frees = queries = damages = centers = center_owner = 0;
    wall = occupied = no_floor = steep = player_floor = miss = false;
    gate.value = 2; equip.value = 1; guard.value = push.value = alternate.value = debug.value = 0;
    screen[0] = 0; arg_count = 2; action = "start"; trace_mode = INITIAL;
    level.framenum = 100; game.maxclients = 2; globals.num_edicts = 24;
    for (int i = 1; i <= 2; i++) {
        edicts[i].inuse = true; edicts[i].client = &clients[i - 1]; edicts[i].health = 100;
        clients[i - 1].pers.connected = true; clients[i - 1].sword_selection = SWORD_EQUIP_SWORD;
        edicts[i].viewheight = 22;
    }
    requester = &edicts[1]; contact = &edicts[11];
    gi.cprintf = print; gi.centerprintf = center; gi.trace = trace_mock;
    gi.modelindex = model; gi.linkentity = link_mock; gi.argc = argc_mock; gi.argv = argv_mock;
}
static void start(void) { queries = 0; trace_mode = INITIAL; Cmd_SwordPractice_f(requester); }
static void respawn_tick(int frame)
{
    queries = 0; trace_mode = RESPAWN; level.framenum = frame; G_UpdateSwordPractice(requester);
}
static void destroy(void) { G_FreeEdict(contact); respawn_tick(level.framenum); }
static void timed_swing(void)
{
    vec3_t direction = { 1, 0, 0 };
    trace_mode = ATTACK; queries = 0;
    assert(G_StartMeleeTest(requester, direction));
    for (int i = 0; i < 8; i++) { level.framenum++; G_UpdateMeleeTest(requester); }
}
int main(void)
{
    reset(); equip.value = 0; start(); assert(!allocations && !queries && strstr(screen, "host settings"));
    reset(); gate.value = 1; start(); assert(!allocations && !queries);
    reset(); clients[0].sword_selection = SWORD_EQUIP_UNARMED; start(); assert(!allocations && strstr(screen, "Select sword"));
    reset(); arg_count = 3; start(); assert(!allocations);
    reset(); action = "garbage"; start(); assert(!allocations);
    reset(); requester->health = 0; start(); assert(!allocations);
    reset(); clients[0].resp.spectator = true; start(); assert(!allocations);
    reset(); clients[0].v_angle[YAW] = NAN; start(); assert(!allocations);
    reset(); clients[0].melee_attack.active = true; start(); assert(!allocations);
    reset(); occupied = true; start(); assert(!allocations && strstr(screen, "No clear"));
    reset(); no_floor = true; start(); assert(!allocations);
    reset(); steep = true; start(); assert(!allocations);
    reset(); player_floor = true; start(); assert(!allocations);
    reset(); wall = true; start(); assert(!allocations);

    reset(); start(); assert(allocations == 1 && centers == 1 && center_owner == 1);
    assert(clients[0].sword_practice.active && contact->style == SWORD_PRACTICE_STYLE);
    assert(contact->activator == requester && !contact->owner && contact->s.origin[0] == 96);
    assert(contact->health == 100 && contact->s.angles[YAW] == 180);
    start(); assert(allocations == 1); // Same-frame menu spam cannot reset fixtures.
    level.framenum += 6; action = "reset"; start(); assert(allocations == 2 && frees == 1);
    // Damage still goes through the existing three timed sample groups, once
    // per target per swing; actual T_Damage is exercised in test_melee.py.
    for (int i = 0; i < 4; i++) {
        timed_swing();
        if (i < 3) { assert(contact->health == 75 - 25 * i); assert(strstr(screen, "HIT - target")); }
    }
    assert(damages == 4 && !contact->inuse && strstr(screen, "DESTROYED"));
    respawn_tick(level.framenum); int ready = clients[0].sword_practice.retry_frame;
    respawn_tick(ready - 1); assert(!queries && !contact->inuse);
    respawn_tick(ready); assert(queries == 2 && contact->health == 100 && strstr(screen, "ready"));
    assert(contact->s.origin[0] == 96 && contact->s.angles[YAW] == 180);

    reset(); start(); guard.value = 1; timed_swing();
    assert(!damages && contact->health == 100 && strstr(screen, "BLOCKED"));
    guard.value = 0; miss = true; timed_swing(); assert(strstr(screen, "MISS"));
    // A player or a wall blocks the practice respawn. No event spam or erasure
    // of the anchor, and the session retries only once per second.
    reset(); start(); destroy(); ready = clients[0].sword_practice.retry_frame; occupied = true;
    respawn_tick(ready); int notices = centers; assert(!contact->inuse && strstr(screen, "waiting"));
    respawn_tick(ready + 1); assert(!queries && centers == notices);
    respawn_tick(ready + 10); assert(queries == 2 && centers == notices && !contact->inuse);
    occupied = false; no_floor = true; respawn_tick(ready + 20); assert(!contact->inuse);
    no_floor = false; steep = true; respawn_tick(ready + 30); assert(!contact->inuse);
    steep = false; player_floor = true; respawn_tick(ready + 40); assert(!contact->inuse);
    player_floor = false; respawn_tick(ready + 50); assert(contact->health == 100 && allocations == 2);
    // Edict reuse is not treated as the missing fixture and is never cleared.
    reset(); start(); destroy(); ready = clients[0].sword_practice.retry_frame;
    contact = G_Spawn(); contact->classname = "unrelated"; contact->activator = requester;
    respawn_tick(ready); assert(allocations == 3 && !strcmp(edicts[11].classname, "unrelated"));
    action = "stop"; Cmd_SwordPractice_f(requester);
    assert(edicts[11].inuse && !edicts[12].inuse && !clients[0].sword_practice.active);
    // Two independent requester slots; stopping one never removes the other.
    reset(); start(); requester = &edicts[2]; start();
    assert(allocations == 2 && clients[1].sword_practice.active && center_owner == 2);
    G_StopSwordPractice(&edicts[1]); assert(!edicts[11].inuse && edicts[12].inuse);
    clients[1].sword_practice.active = false; G_StopSwordPractice(requester);
    assert(!edicts[12].inuse); // Also cleans loaded marked fixtures without state.

    for (int reason = 0; reason < 12; reason++) {
        reset(); start();
        switch (reason) {
        case 0: requester->health = 0; break;
        case 1: clients[0].resp.spectator = true; break;
        case 2: clients[0].pers.connected = false; break;
        case 3: clients[0].sword_selection = SWORD_EQUIP_STOCK; break;
        case 4: gate.value = 0; break;
        case 5: equip.value = 0; break;
        case 6: level.intermission_framenum = 1; break;
        case 7: clients[0].respawn_framenum++; break;
        case 8: requester->s.event = EV_PLAYER_TELEPORT; break;
        case 9: requester->s.origin[0] = 1000; break;
        case 10: clients[0].v_angle[YAW] = NAN; break;
        case 11: clients[0].sword_practice.anchor[0] = NAN; break;
        }
        respawn_tick(level.framenum + 1);
        assert(!clients[0].sword_practice.active && !edicts[11].inuse && !queries);
    }
    return 0;
}
