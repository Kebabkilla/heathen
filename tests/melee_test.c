/* Actual dummy-only melee module with mocked collision/damage imports.
 * Health arithmetic below is a mock, not a T_Damage integration test. GPL-2.0-or-later. */
#include "../src/game/g_local.h"
#include <assert.h>

static edict_t edicts[20];
edict_t *g_edicts=edicts;
static gclient_t clients[2];
game_import_t gi;
game_locals_t game;
game_export_t globals;
level_locals_t level;
static cvar_t gate;
static cvar_t sentinel_gate;
cvar_t *g_sentinels=&sentinel_gate;
cvar_t *g_meleetest=&gate;
static cvar_t guard_gate;
cvar_t *g_meleetestguard=&guard_gate;
static cvar_t push_gate;
cvar_t *g_meleetestpush=&push_gate;
static cvar_t alternate_gate;
cvar_t *g_meleetestalternate=&alternate_gate;
static cvar_t debug_gate;
cvar_t *g_meleearcdebug=&debug_gate;
static int net_stage, messages;
static vec3_t net_positions[9][2];
static int expected_samples=9;
static edict_t *requester=&edicts[1];
static int queries, damages, links, allocations, frees, prints;
static bool placement;
static trace_t results[9];
static vec3_t starts[9], ends[9];
static int damaged[9];
static char output[2048];

int G_CharacterSwordDamage(const edict_t *ent,int base) { return base; }
void G_CharacterKilled(edict_t *target,edict_t *attacker) {}
/* ANGLES */
/* FREE_DIE */
/* MELEE_MODULE */

static void print(edict_t *ent,int priority,const char *fmt,...) {
    assert(ent==requester && priority==PRINT_HIGH); prints++;
    va_list ap;va_start(ap,fmt);vsnprintf(output+strlen(output),sizeof(output)-strlen(output),fmt,ap);va_end(ap);
}
static int modelindex(const char *name) {assert(!strcmp(name,"players/male/tris.md2"));return 17;}
static void linkentity(edict_t *ent) { assert(ent>=edicts+11 && ent<edicts+20);links++; }
edict_t *G_Spawn(void) {
    allocations++;
    for (int i=11;i<20;i++) if (!edicts[i].inuse) {
        memset(&edicts[i],0,sizeof(edicts[i]));edicts[i].inuse=true;return &edicts[i];
    }
    assert(false);return NULL;
}
static void unlinkentity(edict_t *ent) { assert(ent>=edicts+11); frees++; }
/* FREE_EDICT */
void T_Damage(edict_t *target,edict_t *inflictor,edict_t *attacker,const vec3_t dir,
              vec3_t point,const vec3_t normal,int damage,int knockback,int flags,int mod) {
    assert(queries==expected_samples); // All collision sampling completes BEFORE any death can remove a blocker.
    assert(inflictor==requester && attacker==inflictor && !target->client);
    assert(damage==25 && !knockback && !flags && mod==MOD_HIT);
    assert(fabsf(VectorLength(dir)-1)<0.001f);
    assert(target->die==debris_die);
    damaged[damages++]=target-edicts;target->health-=damage;
    if (target->health<=0) target->die(target,inflictor,attacker,damage,point);
}
static trace_t q_gameabi trace(const vec3_t start,const vec3_t mins,const vec3_t maxs,
                              const vec3_t end,edict_t *ignore,int mask) {
    assert(queries<(placement ? 2 : 9) && ignore==requester);
    assert(mins && maxs);
    if (placement) {
        assert(mask==MASK_PLAYERSOLID);
        assert(mins[0]==-16 && mins[2]==-24 && maxs[2]==32);
    } else {
        assert(mask==MASK_SHOT);
        for(int i=0;i<3;i++)assert(mins[i]==-2 && maxs[i]==2);
        // Ray length + bounding-box circumradius is conservatively under 64.
        assert(fabsf(Distance(start,end)-60)<0.001f);
        assert(Distance(start,end)+sqrtf(12)<64);
    }
    VectorCopy(start,starts[queries]);VectorCopy(end,ends[queries]);
    return results[queries++];
}
static void write_byte(int value) {
    assert(value==(net_stage==0 ? svc_temp_entity : TE_BFG_LASER));
    assert(net_stage<2);net_stage++;
}
static void write_position(const vec3_t position) {
    assert(net_stage>=2 && net_stage<4 && messages<9);
    VectorCopy(position,net_positions[messages][net_stage-2]);net_stage++;
}
static void multicast(const vec3_t origin,multicast_t to) {
    assert(net_stage==4 && to==MULTICAST_PVS);
    assert(VectorCompare(origin,net_positions[messages][0]));messages++;net_stage=0;
}
static void reset(void) {
    memset(edicts,0,sizeof(edicts));memset(clients,0,sizeof(clients));memset(output,0,sizeof(output));
    queries=damages=links=allocations=frees=prints=0;placement=false;
    memset(&level,0,sizeof(level));gate.value=1;expected_samples=9;requester=&edicts[1];
    debug_gate.value=0;guard_gate.value=0;push_gate.value=0;alternate_gate.value=0;net_stage=messages=0;
    gi.WriteByte=write_byte;gi.WritePosition=write_position;gi.multicast=multicast;
    game.maxclients=2;globals.num_edicts=20;
    edicts[1].inuse=true;edicts[1].client=&clients[0];edicts[1].health=100;
    edicts[2].inuse=true;edicts[2].client=&clients[1];edicts[2].health=100;
    gi.trace=trace;gi.cprintf=print;gi.modelindex=modelindex;gi.linkentity=linkentity;gi.unlinkentity=unlinkentity;
    for(int i=11;i<=12;i++) {edicts[i].inuse=true;SP_misc_heathen_dummy(&edicts[i]);}
    for(int i=0;i<9;i++) {memset(&results[i],0,sizeof(results[i]));results[i].fraction=0.5f;results[i].ent=&edicts[11];}
}
static int swing(void) {
    const vec3_t eye={0,0,22},forward={1,0,0};
    return G_MeleeTestStrike(&edicts[1],eye,forward);
}
int main(void) {
    reset();assert(swing()==1 && damages==1 && edicts[11].health==75);
    assert(edicts[1].health==100 && edicts[2].health==100);
    assert(fabsf(ends[0][0]-60*cosf(DEG2RAD(45)))<0.001f && ends[0][1]<0 && ends[8][1]>0);
    assert(ends[4][0]==60 && ends[4][1]==0); // Central ray follows camera-converged direction.
    reset();for(int i=0;i<9;i++)results[i].ent=&edicts[11+i%2];
    assert(swing()==2 && damages==2 && edicts[11].health==75 && edicts[12].health==75);
    reset();edicts[11].health=25;assert(swing()==1 && frees==1 && !edicts[11].inuse && damages==1);
    for(int test=0;test<8;test++) {
        reset();
        for(int i=0;i<9;i++) {
            switch(test) {
            case 0:results[i].ent=g_edicts;break; // World wall: never substitute selected camera target.
            case 1:results[i].ent=&edicts[2];break; // Players block, but cannot be damaged.
            case 2:results[i].startsolid=true;break;
            case 3:results[i].allsolid=true;break;
            case 4:results[i].fraction=1;break;
            case 5:edicts[11].health=0;break;
            case 6:edicts[11].takedamage=DAMAGE_NO;break;
            case 7:edicts[11].classname="monster_berserk";break; // Generic damageable entities excluded.
            }
        }
        assert(swing()==0 && !damages && queries==9);
    }
    reset();vec3_t eye={0,0,22},forward={2,0,0};
    assert(!G_MeleeTestStrike(&edicts[1],eye,forward) && !queries);
    forward[0]=NAN;assert(!G_MeleeTestStrike(&edicts[1],eye,forward) && !queries);
    VectorSet(forward,0,0.8f,0.6f);assert(G_MeleeTestStrike(&edicts[1],eye,forward)==1);
    assert(fabsf(ends[4][2]-58)<0.001f && fabsf(ends[4][1]-48)<0.001f);

    reset();placement=true;edicts[11].activator=&edicts[1];edicts[12].activator=&edicts[2];
    G_MeleeTestTarget(&edicts[1],true);assert(frees==1 && !queries && !allocations && edicts[12].inuse);
    reset();placement=true;results[0].fraction=1;results[1].fraction=0.2f;
    results[1].plane.normal[2]=1;results[1].ent=g_edicts;VectorSet(results[1].endpos,96,0,24);
    G_MeleeTestTarget(&edicts[1],false);assert(queries==2 && allocations==1);
    edict_t *dummy=&edicts[13]; // Slots 11/12 are existing map dummies in this setup.
    assert(dummy->inuse && dummy->activator==&edicts[1] && !dummy->owner);
    assert(dummy->health==100 && dummy->max_health==100 && dummy->takedamage==DAMAGE_YES);
    assert(dummy->solid==SOLID_BBOX && dummy->movetype==MOVETYPE_NONE && dummy->s.modelindex==17);
    assert(dummy->die==debris_die && dummy->flags&FL_NO_KNOCKBACK);
    assert(starts[0][0]==0 && ends[0][0]==96 && ends[1][2]==-128);
    assert(dummy->s.origin[2]==24);
    // Replacement removes only own fixture; total runtime allocation stays bounded.
    queries=0;G_MeleeTestTarget(&edicts[1],false);assert(frees==1 && allocations==2 && edicts[12].inuse);
    for(int test=0;test<5;test++) {
        reset();placement=true;results[0].fraction=1;results[1].fraction=0.2f;results[1].plane.normal[2]=1;results[1].ent=g_edicts;
        if(test==0)results[0].fraction=0.5f;
        if(test==1)results[0].startsolid=true;
        if(test==2)results[1].fraction=1;
        if(test==3)results[1].plane.normal[2]=0.5f;
        if(test==4)results[1].ent=&edicts[2]; // Don't place on a teammate's head.
        G_MeleeTestTarget(&edicts[1],false);assert(!allocations);
    }
    // Disconnect cleanup: own runtime dummy only, no traces/network/text/spawns.
    reset();gate.value=0;edicts[11].activator=&edicts[1];edicts[12].activator=&edicts[2];
    edicts[13].inuse=true;SP_misc_heathen_dummy(&edicts[13]); // Map fixture: no requester.
    edicts[14].inuse=true;edicts[14].classname="other_prop";edicts[14].activator=&edicts[1];
    G_ClearMeleeTestTargets(&edicts[1]);
    assert(frees==1 && !edicts[11].inuse && edicts[12].inuse && edicts[13].inuse && edicts[14].inuse);
    assert(!queries && !allocations && !messages && !prints);
    G_ClearMeleeTestTargets(&edicts[1]);assert(frees==1); // Safe/idempotent.
    return 0;
}
