/* Actual input edge/render attachment helpers, not pmove prediction.
 * GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>
client_state_t cl;
client_static_t cls;
centity_t cl_entities[MAX_EDICTS];
cmdbuf_t cmd_buffer;
static cvar_t instant={.integer=1};
static cvar_t *cl_instantpacket=&instant;
typedef struct {int state;} kbutton_t;
static kbutton_t in_attack;
static int queued;
static bool reject_key;
static void KeyDown(kbutton_t *button) {if(!reject_key)button->state|=3;}
void Cbuf_AddText(cmdbuf_t *buffer,const char *text) {
    assert(buffer==&cmd_buffer && !strcmp(text,"swordattack\n"));queued++;
}
int Q_strcasecmp(const char *a,const char *b) {return strcmp(a,b);}
/* ANGLES */
/* OWNER_CACHE */
/* HAND_X */
/* ATTACK_DOWN */
/* HELD_SETUP */
int main(void) {
    cls.state=ca_active;IN_AttackDown();assert(!queued && (in_attack.state&1) && cl.sendPacketNow);
    in_attack.state=0;cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;
    IN_AttackDown();assert(queued==1 && (in_attack.state&1));
    IN_AttackDown();assert(queued==1); // No repeat while held.
    in_attack.state=0;IN_AttackDown();assert(queued==2);
    in_attack.state=0;cls.demo.playback=true;IN_AttackDown();assert(queued==2);
    cls.demo.playback=false;in_attack.state=0;cls.state=ca_disconnected;IN_AttackDown();assert(queued==2);
    cls.state=ca_active;in_attack.state=0;cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_UNARMED;
    IN_AttackDown();assert(queued==2 && (in_attack.state&1)); // usercmd semantics unchanged.
    in_attack.state=0;cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;reject_key=true;
    IN_AttackDown();assert(queued==2);

    cl.csr.models=32;cl.csr.max_models=256;cl.frame.number=20;cl.frame.clientNum=0;cl.lerpfrac=.5f;
    strcpy(cl.configstrings[42],"models/heathen_sword/model.md2");
    centity_state_t state={0};state.modelindex=10;state.number=11;
    entity_t draw={0};draw.skinnum=7;draw.frame=draw.oldframe=40;
    assert(CL_SetupHeldSword(&draw,&state)==0 && draw.skinnum==7);
    state.skinnum=1;assert(CL_SetupHeldSword(&draw,&state)==-1);
    cl_entities[1].serverframe=20;cl_entities[1].current.modelindex=MODELINDEX_PLAYER;
    entity_t pose={0};VectorSet(pose.origin,100,20,30);
    CL_CacheSwordOwner(&pose,1);
    assert(CL_SetupHeldSword(&draw,&state)==-1); // First-person hidden.
    cl.thirdPersonView=true;VectorSet(cl.playerEntityOrigin,100,20,30);
    VectorSet(cl_entities[1].prev.origin,80,20,30);VectorSet(cl_entities[1].current.origin,100,20,30);
    VectorSet(draw.origin,999,999,999);
    assert(CL_SetupHeldSword(&draw,&state)==1);
    assert(draw.origin[0]==105 && draw.origin[1]==7 && draw.origin[2]==22);
    assert(draw.oldorigin[0]==105 && !draw.skinnum && !draw.frame && !draw.oldframe);
    assert(cl.playerEntityOrigin[0]==100 && cl_entities[1].current.origin[0]==100);
    // Independently interpolated child endpoints cannot perturb a fixed grip.
    for(int i=0;i<50;i++) {
        draw.origin[0]=10000-i*123;cl.lerpfrac=i/50.0f;
        assert(CL_SetupHeldSword(&draw,&state)==1 && draw.origin[0]==105);
    }
    pose.angles[YAW]=90;CL_CacheSwordOwner(&pose,1);
    assert(CL_SetupHeldSword(&draw,&state)==1 && fabsf(draw.origin[0]-113)<.001f);
    assert(fabsf(draw.origin[1]-25)<.001f && draw.angles[YAW]==90);
    pose.angles[YAW]=0;pose.frame=42;pose.oldframe=41;pose.backlerp=.25f;CL_CacheSwordOwner(&pose,1);
    CL_SetupHeldSword(&draw,&state);assert(fabsf(draw.origin[0]-103.25f)<.001f);
    pose.backlerp=0;CL_CacheSwordOwner(&pose,1);CL_SetupHeldSword(&draw,&state);assert(draw.origin[0]==103);
    pose.frame=pose.oldframe=135;CL_CacheSwordOwner(&pose,1);CL_SetupHeldSword(&draw,&state);assert(draw.origin[2]==14);
    // Full pitched basis keeps the grip on the same rendered hand, in both
    // look directions, without consulting a differently timed child origin.
    for(int pitch=-30;pitch<=30;pitch+=60) {
        vec3_t f,r,u,expected;
        pose.angles[PITCH]=pitch;CL_CacheSwordOwner(&pose,1);
        AngleVectors(pose.angles,f,r,u);
        VectorMA(pose.origin,5,f,expected);VectorMA(expected,13,r,expected);VectorMA(expected,-16,u,expected);
        CL_SetupHeldSword(&draw,&state);
        assert(Distance(draw.origin,expected)<.001f && draw.angles[PITCH]==pitch);
    }
    pose.angles[PITCH]=0;CL_CacheSwordOwner(&pose,1);
    state.frame=2;CL_SetupHeldSword(&draw,&state);
    assert(draw.angles[PITCH]==35 && draw.angles[ROLL]==-40 && !draw.frame);
    state.frame=0;
    // Committed blade rotation survives even though the grip follows live upper yaw.
    state.frame=1;VectorSet(draw.angles,80,33.75f,0);
    CL_SetupHeldSword(&draw,&state);assert(draw.angles[PITCH]==80 && draw.angles[YAW]==33.75f);
    state.frame=0;cl_entities[11].prev.frame=1;draw.angles[YAW]=15;
    CL_SetupHeldSword(&draw,&state);assert(draw.angles[YAW]==15); // Completion blend preserved.
    cl_entities[11].prev.frame=0;
    pose.frame=pose.oldframe=0;VectorSet(pose.origin,-9000,1,2);CL_CacheSwordOwner(&pose,1);
    CL_SetupHeldSword(&draw,&state);assert(draw.origin[0]==-8995); // No old-root teleport smear.
    state.skinnum=2;cl_entities[2].serverframe=20;cl_entities[2].current.modelindex=MODELINDEX_PLAYER;
    assert(CL_SetupHeldSword(&draw,&state)==-1); // No cached upper draw this pass.
    VectorSet(pose.origin,200,0,0);CL_CacheSwordOwner(&pose,2);
    assert(CL_SetupHeldSword(&draw,&state)==2 && draw.origin[0]==205);
    cl_entities[2].serverframe=19;assert(CL_SetupHeldSword(&draw,&state)==-1);
    state.modelindex=11;assert(CL_SetupHeldSword(&draw,&state)==0);
    return 0;
}
