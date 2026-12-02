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
    centity_state_t state={0};state.modelindex=10;
    entity_t draw={0};draw.skinnum=7;draw.frame=draw.oldframe=40;
    assert(CL_SetupHeldSword(&draw,&state)==0 && draw.skinnum==7); // Ordinary preview untouched.
    state.skinnum=1;assert(CL_SetupHeldSword(&draw,&state)==-1); // Missing owner hidden.
    cl_entities[1].serverframe=20;cl_entities[1].current.modelindex=MODELINDEX_PLAYER;
    assert(CL_SetupHeldSword(&draw,&state)==-1); // Own first-person model hidden.
    cl.thirdPersonView=true;VectorSet(cl.playerEntityOrigin,100,20,30);
    VectorSet(cl_entities[1].prev.origin,80,20,30);VectorSet(cl_entities[1].current.origin,100,20,30);
    VectorSet(draw.origin,95,7,22);VectorCopy(draw.origin,draw.oldorigin);
    assert(CL_SetupHeldSword(&draw,&state)==1);
    assert(draw.origin[0]==105 && draw.origin[1]==7 && draw.origin[2]==22);
    assert(draw.oldorigin[0]==105 && !draw.skinnum && !draw.frame && !draw.oldframe);
    assert(cl.playerEntityOrigin[0]==100 && cl_entities[1].current.origin[0]==100); // No prediction mutation.
    state.skinnum=2;cl_entities[2].serverframe=20;cl_entities[2].current.modelindex=MODELINDEX_PLAYER;
    draw.origin[0]=50;assert(CL_SetupHeldSword(&draw,&state)==2 && draw.origin[0]==50);
    cl_entities[2].serverframe=19;assert(CL_SetupHeldSword(&draw,&state)==-1);
    state.modelindex=11;assert(CL_SetupHeldSword(&draw,&state)==0); // Other model/skin untouched.
    return 0;
}
