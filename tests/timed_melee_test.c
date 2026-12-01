/* Timed-state main using melee_test.c's actual module and mocked traces/damage.
 * No sockets/rendering; assertions use actual per-client game state. GPL-2.0-or-later. */
static const vec3_t committed = { 1, 0, 0 };

static void setup(void)
{
    reset();gate.value=2;expected_samples=3;
    clients[0].pers.connected=clients[1].pers.connected=true;
    clients[0].ps.pmove.pm_type=clients[1].ps.pmove.pm_type=PM_NORMAL;
    edicts[1].viewheight=edicts[2].viewheight=22;
    assert(G_StartMeleeTest(&edicts[1],committed));
}
static int tick(int frame)
{
    level.framenum=frame;queries=0;
    G_UpdateMeleeTest(&edicts[1]);
    return queries;
}
int main(void)
{
    // Windup does no damage, active groups progress left-to-right, recovery does
    // no damage. Duplicate same-tick updates cannot re-advance or retrace.
    setup();assert(!G_StartMeleeTest(&edicts[1],committed));
    assert(tick(0)==0 && tick(1)==0 && !damages);
    assert(tick(2)==3 && damages==1 && edicts[11].health==75);
    assert(ends[0][1]<ends[2][1] && ends[2][1]<0);
    assert(tick(2)==0 && damages==1);
    assert(tick(3)==3 && !ends[1][1] && damages==1);
    assert(tick(4)==3 && ends[0][1]>0 && damages==1);
    assert(tick(5)==0 && tick(6)==0 && tick(7)==0);
    assert(clients[0].melee_attack.active);
    assert(tick(8)==0 && !clients[0].melee_attack.active && damages==1);
    assert(strstr(output,"timed complete: dummy hits=1"));
    assert(G_StartMeleeTest(&edicts[1],committed)); // New swing has a fresh hit set.
    tick(9);tick(10);assert(damages==2 && edicts[11].health==50);

    // Steering after commitment doesn't rotate the damaging arc; normal travel
    // moves the eye-origin samples, rather than leaving damage at the old eye.
    setup();edicts[1].s.origin[0]=30;tick(1);
    edicts[1].s.origin[0]=60;clients[0].v_angle[YAW]=180;assert(tick(2)==3);
    assert(starts[0][0]==60 && starts[0][2]==22 && ends[0][0]>60);
    assert(clients[0].v_angle[YAW]==180); // Never write back attack facing to aim.
    edicts[1].s.origin[0]=90;assert(tick(3)==3 && starts[0][0]==90);
    assert(edicts[1].velocity[0]==0); // Test displacement is not forced motion.

    // Another eligible slot encountered in a later active group can be hit once.
    setup();tick(1);tick(2);assert(damages==1);
    for(int i=0;i<3;i++)results[i].ent=&edicts[12];
    tick(3);tick(4);assert(damages==2 && edicts[12].health==75);

    // Conservative slot deduplication: a dummy killed/freed and replaced in the
    // same entity slot during the active window is NOT a second hit this swing.
    setup();edicts[11].health=25;tick(1);tick(2);
    assert(!edicts[11].inuse && damages==1);
    edicts[11].inuse=true;SP_misc_heathen_dummy(&edicts[11]);
    tick(3);tick(4);assert(damages==1 && edicts[11].health==100);

    // Walls/players remain first blockers in every group; do not substitute the
    // intended camera endpoint or continue behind an ineligible collision.
    setup();for(int i=0;i<3;i++)results[i].ent=&edicts[2];
    tick(1);tick(2);tick(3);tick(4);assert(!damages && edicts[2].health==100);

    // Independent per-player state: each player can strike the same dummy once.
    setup();assert(G_StartMeleeTest(&edicts[2],committed));
    for(int f=1;f<=4;f++) {
        tick(f);
        requester=&edicts[2];queries=0;G_UpdateMeleeTest(&edicts[2]);requester=&edicts[1];
    }
    assert(damages==2 && edicts[11].health==50);
    assert(clients[0].melee_attack.hit_count==1 && clients[1].melee_attack.hit_count==1);

    // Invalid state, discontinuities, rewind and missed ticks cancel without
    // replaying an active sample. None of these may apply a delayed ghost hit.
    for(int n=0;n<17;n++) {
        setup();tick(1);
        switch(n) {
        case 0:edicts[1].health=0;break;
        case 1:edicts[1].deadflag=1;break;
        case 2:clients[0].pers.connected=false;break;
        case 3:edicts[1].inuse=false;break;
        case 4:clients[0].resp.spectator=true;break;
        case 5:clients[0].ps.pmove.pm_type=PM_FREEZE;break;
        case 6:edicts[1].s.origin[0]=NAN;break;
        case 7:clients[0].v_angle[0]=INFINITY;break;
        case 8:level.intermission_framenum=1;break;
        case 9:gate.value=1;break;
        case 10:clients[0].respawn_framenum++;break;
        case 11:edicts[1].s.event=EV_PLAYER_TELEPORT;break;
        case 12:edicts[1].s.event=EV_OTHER_TELEPORT;break;
        case 13:clients[0].ps.pmove.pm_flags|=PMF_TIME_TELEPORT;break;
        case 14:edicts[1].s.origin[0]=129;break;
        case 15:break; // Tick gap below.
        case 16:break; // Tick rewind below.
        }
        assert(tick(n==15 ? 4 : n==16 ? 0 : 2)==0);
        assert(!clients[0].melee_attack.active && !damages);
        assert(edicts[11].health==100);
    }
    setup();G_CancelMeleeTest(&edicts[1]);assert(tick(1)==0 && !clients[0].melee_attack.active);
    setup();gate.value=0;assert(!tick(1) && !clients[0].melee_attack.active);
    reset();gate.value=2;clients[0].pers.connected=true;
    vec3_t bad={2,0,0};assert(!G_StartMeleeTest(&edicts[1],bad));
    gate.value=1;assert(!G_StartMeleeTest(&edicts[1],committed));
    return 0;
}
