/* Actual character module with mocked engine imports. GPL-2.0-or-later. */
#include "../src/game/g_local.h"
#include <assert.h>
#include <limits.h>

static edict_t edicts[16];
static gclient_t clients[2];
edict_t *g_edicts = edicts;
game_import_t gi;
game_locals_t game;
level_locals_t level;
static cvar_t enabled, sentinel_gate;
cvar_t *g_progression = &enabled, *g_sentinels = &sentinel_gate;
static int arguments, queries, notices;
static char last_notice[1024];
static const char *words[3];
static bool occluded[2];
static int argc_mock(void) { return arguments; }
static char *argv_mock(int i) { return (char *)(i < arguments ? words[i] : ""); }
static void print(edict_t *e, int p, const char *fmt, ...) {}
static void center(edict_t *e, const char *fmt, ...) {
    va_list ap;assert(e->client);notices++;
    va_start(ap,fmt);vsnprintf(last_notice,sizeof(last_notice),fmt,ap);va_end(ap);
}
static trace_t q_gameabi trace_mock(const vec3_t start, const vec3_t mins, const vec3_t maxs,
                                    const vec3_t end, edict_t *ignore, int mask)
{
    trace_t t = { 0 }; queries++;
    assert(mask == MASK_SOLID && !mins && !maxs && ignore == &edicts[11]);
    t.fraction = occluded[end[0] == 100 ? 1 : 0] ? .5f : 1;
    return t;
}
void G_DropSentinelLoot(edict_t *target) {}
/* CHARACTER */
static void reset(void)
{
    memset(edicts,0,sizeof(edicts));memset(clients,0,sizeof(clients));memset(&level,0,sizeof(level));
    enabled.value=sentinel_gate.value=1;game.maxclients=2;game.clients=clients;game.maxentities=16;
    queries=notices=0;occluded[0]=occluded[1]=false;
    gi.argc=argc_mock;gi.argv=argv_mock;gi.cprintf=print;gi.centerprintf=center;gi.trace=trace_mock;
    arguments=2;words[0]="character";words[1]="status";words[2]="";
    for(int i=1;i<=2;i++) {
        edicts[i].inuse=true;edicts[i].client=&clients[i-1];edicts[i].health=100;
        clients[i-1].pers.connected=true;G_ValidateCharacter(&clients[i-1].pers.character);
        edicts[i].s.origin[0]=(i-1)*100;
    }
    edicts[11].inuse=true;edicts[11].classname="monster_heathen_sentinel";
}
static void command(const char *action,const char *choice)
{
    arguments=3;words[1]=action;words[2]=choice;G_CharacterCommand(&edicts[1]);
}
int main(void)
{
    reset();heathen_character_t *c=&clients[0].pers.character;
    command("class","rogue");assert(c->class_id==2);
    command("class","mage");assert(c->class_id==3);
    command("class","xp 9000");assert(c->class_id==3 && !c->xp);
    command("skill","might");assert(!c->might);
    G_CharacterKilled(&edicts[11],&edicts[1]);
    assert(c->xp==50 && clients[1].pers.character.xp==50 && queries==2);
    G_CharacterKilled(&edicts[11],&edicts[1]);assert(c->xp==50 && queries==2);
    edicts[11].count=0;G_CharacterKilled(&edicts[11],&edicts[1]);
    assert(c->xp==100 && G_CharacterLevel(c)==2 && clients[0].ps.stats[STAT_HEATHEN_POINTS]==1);
    command("class","warrior");assert(c->class_id==3); // No progress-reset respec.
    command("skill","might");assert(c->might==1 && !clients[0].ps.stats[STAT_HEATHEN_POINTS]);
    command("skill","fortitude");assert(!c->fortitude && G_CharacterSwordDamage(&edicts[1],25)==27);
    assert(G_CharacterSwordDamage(&edicts[2],25)==25);
    c->xp=300;c->might=0;command("skill","fortitude");command("skill","technique");
    assert(c->fortitude==1 && c->technique==1);
    assert(G_CharacterIncomingDamage(&edicts[1],10)==9 && G_CharacterParryFrames(&edicts[1])==9);
    enabled.value=0;G_UpdateCharacter(&edicts[1]);
    assert(c->xp==300 && !clients[0].ps.stats[STAT_HEATHEN_CHARACTER]);
    assert(G_CharacterIncomingDamage(&edicts[1],10)==10 && G_CharacterParryFrames(&edicts[1])==10);
    command("class","warrior");assert(c->class_id==3);
    enabled.value=1;G_UpdateCharacter(&edicts[1]);assert(clients[0].ps.stats[STAT_HEATHEN_CHARACTER]==HEATHEN_CLASS_BASE+3);
    for(int reason=0;reason<9;reason++) {
        reset();c=&clients[0].pers.character;
        if(reason==0)enabled.value=0;
        if(reason==1)sentinel_gate.value=0;
        if(reason==2)edicts[11].classname="misc_heathen_dummy";
        if(reason==3)edicts[11].health=150;
        if(reason==4)edicts[11].inuse=false;
        if(reason==5)edicts[1].health=0;
        if(reason==6)clients[0].resp.spectator=true;
        if(reason==7)clients[0].pers.connected=false;
        if(reason==8)edicts[11].s.origin[0]=NAN;
        G_CharacterKilled(&edicts[11],&edicts[1]);assert(!c->xp && !clients[1].pers.character.xp);
    }
    for(int reason=0;reason<4;reason++) {
        reset();
        if(reason==0)edicts[2].s.origin[0]=600;
        if(reason==1)occluded[1]=true;
        if(reason==2)clients[1].resp.spectator=true;
        if(reason==3)clients[1].pers.connected=false;
        G_CharacterKilled(&edicts[11],&edicts[1]);assert(clients[0].pers.character.xp==50 && !clients[1].pers.character.xp);
    }
    reset();c=&clients[0].pers.character;c->xp=CHARACTER_MAX_XP-10;
    G_CharacterKilled(&edicts[11],&edicts[1]);assert(c->xp==4500 && G_CharacterLevel(c)==10);
    assert(!clients[0].ps.stats[STAT_HEATHEN_NEXT_XP]);
    c->might=INT_MAX;c->fortitude=INT_MAX;c->technique=INT_MAX;G_ValidateCharacter(c);
    assert(!c->might && !c->fortitude && !c->technique); // Overspent state never yields bonuses.
    c->xp=INT_MIN;c->class_id=INT_MAX;G_ValidateCharacter(c);assert(!c->xp && c->class_id==1);
    c->xp=INT_MAX;G_ValidateCharacter(c);assert(c->xp==4500);
    c->might=5;c->fortitude=4;assert(G_CharacterSwordDamage(&edicts[1],25)==35);
    c->might=4;c->fortitude=5;assert(G_CharacterIncomingDamage(&edicts[1],10)==5);
    c->might=0;c->fortitude=0;c->technique=5;assert(G_CharacterParryFrames(&edicts[1])==5);
    command("skill","technique");assert(c->technique==5);
    clients[0].buttons=BUTTON_USE;command("skill","might");assert(!c->might);
    clients[0].buttons=0;clients[0].melee_attack.active=true;command("skill","might");assert(!c->might);
    return 0;
}
