/* Actual preview/command/disconnect code with mocked engine imports.
 * GPL-2.0-or-later. */
#include "../src/game/g_local.h"
#include <assert.h>
static edict_t edicts[24];
edict_t *g_edicts=edicts;
static gclient_t clients[2];
game_import_t gi;
game_locals_t game;
game_export_t globals;
level_locals_t level;
static cvar_t gate;
cvar_t *g_swordpreview=&gate;
static int traces,spawns,frees,links,prints,cancels,args=1,unlinks;
static const char *argument="clear";
static bool blocked;
static int argc_mock(void) {return args;}
static char *argv_mock(int i) {assert(i==1);return (char *)argument;}
static void print(edict_t *e,int priority,const char *format,...) {assert(e==&edicts[1]);prints++;}
static void broadcast(int priority,const char *format,...) {}
static int modelindex(const char *path) {assert(!strcmp(path,"models/heathen_sword/model.md2"));return 77;}
static void unlink_mock(edict_t *ent) {assert(ent==&edicts[1]);unlinks++;}
static void link_mock(edict_t *ent) {assert(ent>=edicts+11 && ent<edicts+24);links++;}
static trace_t trace_mock(const vec3_t start,const vec3_t mins,const vec3_t maxs,const vec3_t end,edict_t *pass,int mask) {
    assert(pass==&edicts[1] && !mins && !maxs && mask==MASK_SOLID);traces++;
    assert(fabsf(end[0]-64)<.01f && end[1]==0 && end[2]==22);
    trace_t result={0};result.fraction=blocked ? .5f : 1;return result;
}
edict_t *G_Spawn(void) {
    for(int i=11;i<24;i++) if(!edicts[i].inuse) {
        memset(&edicts[i],0,sizeof(edicts[i]));edicts[i].inuse=true;spawns++;return &edicts[i];
    }
    assert(false);return NULL;
}
void G_FreeEdict(edict_t *ent) {assert(ent>=edicts+11);memset(ent,0,sizeof(*ent));frees++;}
void G_CancelMeleeTest(edict_t *ent) {ent->client->melee_attack.active=false;cancels++;}
void G_ClearMeleeTestTargets(edict_t *ent) {assert(ent==&edicts[1]);}
static void write_byte(int value) {}
static void write_short(int value) {}
static void multicast(const vec3_t origin,multicast_t to) {}
/* ANGLES */
/* SWORD_MODULE */
/* COMMAND */
void G_ClearSwordEquipment(edict_t *ent) { assert(ent==&edicts[1]); }
void G_StopSwordPractice(edict_t *ent) { assert(ent==&edicts[1]); }
void G_ClearSentinels(edict_t *ent) { assert(ent==&edicts[1]); }
void G_ClearSwordGuard(edict_t *ent) { memset(&ent->client->sword_guard,0,sizeof(ent->client->sword_guard)); }
/* DISCONNECT */
static void reset(void) {
    memset(edicts,0,sizeof(edicts));memset(clients,0,sizeof(clients));memset(&level,0,sizeof(level));
    traces=spawns=frees=links=prints=cancels=unlinks=0;gate.value=1;args=1;argument="clear";blocked=false;
    game.maxclients=2;globals.num_edicts=24;
    for(int i=1;i<=2;i++) {
        edicts[i].inuse=true;edicts[i].client=&clients[i-1];edicts[i].health=100;
        clients[i-1].pers.connected=true;edicts[i].viewheight=22;
    }
    gi.argc=argc_mock;gi.argv=argv_mock;gi.cprintf=print;gi.bprintf=broadcast;
    gi.trace=trace_mock;gi.modelindex=modelindex;gi.linkentity=link_mock;gi.unlinkentity=unlink_mock;
    gi.WriteByte=write_byte;gi.WriteShort=write_short;gi.multicast=multicast;
}
int main(void) {
    reset();gate.value=0;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();args=2;argument="models/bad.md2";Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();args=3;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();clients[0].pers.connected=false;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();clients[0].resp.spectator=true;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();edicts[1].health=0;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();clients[0].melee_attack.active=true;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();clients[0].v_angle[YAW]=NAN;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();level.intermission_framenum=1;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && !traces);
    reset();blocked=true;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && traces==1);
    blocked=false;Cmd_SwordPreview_f(&edicts[1]);assert(!spawns && traces==1); // Failed placement throttled.
    reset();Cmd_SwordPreview_f(&edicts[1]);assert(spawns==1 && links==1 && traces==1);
    edict_t *prop=&edicts[11];
    assert(prop->solid==SOLID_NOT && prop->movetype==MOVETYPE_NONE && !prop->takedamage);
    assert(prop->s.modelindex==77 && prop->activator==&edicts[1]);
    assert(prop->s.origin[0]==64 && prop->s.origin[2]==22);
    Cmd_SwordPreview_f(&edicts[1]);assert(spawns==1);
    level.framenum=6;blocked=true;Cmd_SwordPreview_f(&edicts[1]);
    assert(spawns==1 && frees==0 && edicts[11].inuse); // Keep the previous preview on failure.
    blocked=false;Cmd_SwordPreview_f(&edicts[1]);assert(spawns==1); // Failed request still throttled.
    level.framenum=12;Cmd_SwordPreview_f(&edicts[1]);assert(spawns==2 && frees==1); // One per requester.
    // Other player's preview and an unowned/map prop are not ours to delete.
    edicts[12].inuse=true;edicts[12].classname="heathen_sword_preview";edicts[12].activator=&edicts[2];
    edicts[13].inuse=true;edicts[13].classname="heathen_sword_preview";
    edicts[14].inuse=true;edicts[14].classname="other_prop";edicts[14].activator=&edicts[1];
    gate.value=0;args=2;Cmd_SwordPreview_f(&edicts[1]);assert(frees==2 && !edicts[11].inuse);
    assert(edicts[12].inuse && edicts[13].inuse && edicts[14].inuse);
    Cmd_SwordPreview_f(&edicts[1]);assert(frees==2);
    // Actual disconnect cancels attack and removes only the owned preview.
    level.framenum=18;gate.value=1;args=1;Cmd_SwordPreview_f(&edicts[1]);assert(edicts[11].inuse);
    clients[0].pers.character.xp=600;clients[1].pers.character.xp=300;
    gate.value=0;clients[0].melee_attack.active=true;ClientDisconnect(&edicts[1]);
    assert(!clients[0].pers.character.xp && clients[1].pers.character.xp==300);
    assert(frees==3 && cancels==1 && !edicts[1].inuse && !clients[0].pers.connected);
    assert(!clients[0].melee_attack.active && unlinks==1);
    assert(edicts[12].inuse && edicts[13].inuse && edicts[14].inuse && edicts[2].inuse);
    return 0;
}
