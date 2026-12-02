/* Actual training knockback sampler/update with mocked collision imports.
 * No player movement or stock toss physics. GPL-2.0-or-later. */
static int move_queries, move_case;
static trace_t q_gameabi shove_trace(const vec3_t start,const vec3_t mins,const vec3_t maxs,
                                    const vec3_t end,edict_t *ignore,int mask)
{
    assert(ignore==&edicts[11] && mask==MASK_PLAYERSOLID);
    assert(mins==ignore->mins && maxs==ignore->maxs);
    trace_t t={0};t.fraction=1;VectorCopy(end,t.endpos);
    if((move_queries++%2)==0) {
        assert(start[0]==ignore->s.origin[0] && start[2]==end[2]);
        assert(fabsf(end[0]-start[0])<=12.001f && fabsf(end[1]-start[1])<=12.001f);
        if(move_case==1)t.fraction=.5f;
        if(move_case==2)t.startsolid=true;
        if(move_case==3)t.allsolid=true;
    } else {
        assert(start[0]==end[0] && start[1]==end[1] && fabsf(start[2]-end[2]-8)<.001f);
        t.fraction=0;t.plane.normal[2]=1;t.ent=g_edicts;VectorCopy(start,t.endpos);
        if(move_case==4)t.fraction=1; // Unsupported ledge.
        if(move_case==5)t.plane.normal[2]=.6f;
        if(move_case==6)t.ent=&edicts[2]; // A player's head is not ground.
        if(move_case==7)t.startsolid=true;
        if(move_case==8)t.allsolid=true;
        if(move_case==9) {t.ent=&edicts[15];edicts[15].solid=SOLID_BSP;}
        if(move_case==10)t.ent=NULL;
        if(move_case==11)t.endpos[2]-=2; // Gentle downhill step.
    }
    return t;
}
static void launch(void)
{
    reset();push_gate.value=1;edicts[11].s.origin[0]=30;
    assert(swing()==1 && damages==1 && edicts[11].health==75);
    assert(edicts[11].velocity[0]==120 && edicts[11].velocity[1]==0 && edicts[11].velocity[2]==0);
    assert(!VectorLengthSquared(edicts[12].velocity));
    gi.trace=shove_trace;move_queries=move_case=0;
}
static void step(void) {level.framenum++;G_UpdateMeleeDummies();}
int main(void)
{
    reset();edicts[11].s.origin[0]=30;assert(swing()==1);
    assert(!VectorLengthSquared(edicts[11].velocity)); // Default off.
    launch();float initial=edicts[11].s.origin[0];int initial_links=links;
    for(int i=0;i<5;i++)step();
    assert(fabsf(edicts[11].s.origin[0]-initial-36)<.001f);
    assert(!VectorLengthSquared(edicts[11].velocity) && move_queries==10 && links==initial_links+5);
    assert(edicts[11].s.origin[2]==0 && damages==1 && edicts[1].health==100 && edicts[2].health==100);
    step();assert(move_queries==10); // No traces after settling.
    for(int c=1;c<=10;c++) {
        launch();move_case=c;step();
        if(c==9) {
            assert(edicts[11].s.origin[0]==42 && edicts[11].velocity[0]==96);
        } else {
            assert(edicts[11].s.origin[0]==30 && !VectorLengthSquared(edicts[11].velocity));
            assert(move_queries==(c<=3 ? 1 : 2));
        }
    }
    launch();move_case=11;step();assert(edicts[11].s.origin[0]==42 && edicts[11].s.origin[2]==-2);
    // Disabling gates, intermission, corruption or dead/non-grounded targets
    // clear momentum without tracing or moving from their last valid position.
    for(int c=0;c<9;c++) {
        launch();
        if(c==0)push_gate.value=0;
        if(c==1)gate.value=0;
        if(c==2)level.intermission_framenum=1;
        if(c==3)edicts[11].velocity[0]=NAN;
        if(c==4)edicts[11].velocity[0]=121;
        if(c==5)edicts[11].velocity[2]=1;
        if(c==6)edicts[11].health=0;
        if(c==7)edicts[11].movetype=MOVETYPE_TOSS;
        if(c==8)edicts[11].s.origin[1]=INFINITY;
        step();assert(!move_queries && edicts[11].s.origin[0]==30 && !VectorLengthSquared(edicts[11].velocity));
    }
    // Guard rejection never calls damage/impulse; ordinary movement remains free.
    reset();push_gate.value=guard_gate.value=1;
    edicts[11].s.origin[0]=30;edicts[11].s.angles[YAW]=180;
    assert(!swing() && !damages && !VectorLengthSquared(edicts[11].velocity));
    // An attack that kills the dummy doesn't relaunch a freed edict.
    reset();push_gate.value=1;edicts[11].s.origin[0]=30;edicts[11].health=25;
    assert(swing()==1 && frees==1 && !edicts[11].inuse);
    gi.trace=shove_trace;move_queries=move_case=0;step();assert(!move_queries);
    // New impulses replace existing velocity rather than accumulating it.
    launch();vec3_t zero_eye={0};MeleeTest_Push(&edicts[11],zero_eye);assert(edicts[11].velocity[0]==120);
    vec3_t other_eye={60,0,22};MeleeTest_Push(&edicts[11],other_eye);
    assert(edicts[11].velocity[0]==-120 && !edicts[1].velocity[0] && !edicts[2].velocity[0]);
    // Timed dedup survives target motion: later active groups do not renew
    // the shove or damage a second time simply because the prop has moved.
    reset();push_gate.value=1;gate.value=2;expected_samples=3;
    clients[0].pers.connected=true;edicts[1].viewheight=22;edicts[11].s.origin[0]=30;
    vec3_t forward={1,0,0};assert(G_StartMeleeTest(&edicts[1],forward));
    level.framenum=1;G_UpdateMeleeTest(&edicts[1]);assert(!queries);
    for(int frame=2;frame<=4;frame++) {
        level.framenum=frame;queries=0;gi.trace=trace;G_UpdateMeleeTest(&edicts[1]);
        assert(queries==3 && damages==1 && clients[0].melee_attack.hit_count==1);
        gi.trace=shove_trace;move_queries=move_case=0;G_UpdateMeleeDummies();
    }
    assert(edicts[11].health==75 && fabsf(edicts[11].velocity[0]-48)<.001f);
    assert(fabsf(edicts[11].s.origin[0]-58.8f)<.001f);
    // Props/players remain outside this update, even if they have a velocity.
    reset();push_gate.value=1;edicts[12].classname="other_prop";edicts[12].velocity[0]=99;
    edicts[1].velocity[0]=55;gi.trace=shove_trace;move_queries=0;step();
    assert(!move_queries && edicts[12].velocity[0]==99 && edicts[1].velocity[0]==55);
    return 0;
}
