/* Actual guard/contact code through melee_test.c's collision/damage harness.
 * Static dummies only; no player defensive input, sockets or animation. GPL-2.0-or-later. */
static const vec3_t incoming = { 1, 0, 0 };
static void front_dummy(void)
{
    VectorSet(edicts[11].s.origin,30,0,0);
    edicts[11].s.angles[YAW]=180; // Faces the requester at x=0.
}
static void timed_tick(int frame)
{
    level.framenum=frame;queries=0;G_UpdateMeleeTest(&edicts[1]);
}
int main(void)
{
    // Opt-in only; no change to the accepted baseline at identical positions.
    reset();front_dummy();assert(swing()==1 && damages==1 && edicts[11].health==75);
    reset();guard_gate.value=1;front_dummy();
    assert(swing()==0 && !damages && edicts[11].health==100);
    assert(prints==1 && strstr(output,"guard blocked hp=100")); // One block, not nine.
    assert(!messages && !allocations && !frees);
    // Behind and outside the frontal cone remain damageable, not globally invulnerable.
    reset();guard_gate.value=1;front_dummy();edicts[11].s.angles[YAW]=0;
    assert(swing()==1 && damages==1 && edicts[11].health==75);
    reset();guard_gate.value=1;front_dummy();edicts[11].s.angles[YAW]=90;
    assert(swing()==1 && damages==1 && edicts[11].health==75);

    // Geometry uses actual eye-to-dummy bearing, independent of camera/fan/leg yaw.
    reset();guard_gate.value=1;
    edicts[11].s.angles[YAW]=0;
    const float bearings[]={-180,-90,-61,-59,0,59,61,90,180};
    for(unsigned i=0;i<sizeof(bearings)/sizeof(bearings[0]);i++) {
        vec3_t eye={30*cosf(DEG2RAD(bearings[i])),30*sinf(DEG2RAD(bearings[i])),999};
        assert(MeleeTest_Guarded(&edicts[11],eye)==(fabsf(bearings[i])<60));
    }
    vec3_t boundary={1,sqrtf(3),22};
    assert(MeleeTest_Guarded(&edicts[11],boundary)); // Exactly +60 degrees is included.
    boundary[1]=-boundary[1];assert(MeleeTest_Guarded(&edicts[11],boundary));
    vec3_t eye={10,0,-999};
    assert(MeleeTest_Guarded(&edicts[11],eye)); // Vertical height doesn't rotate planar guard.
    edicts[11].s.angles[YAW]=360;assert(MeleeTest_Guarded(&edicts[11],eye));
    edicts[11].s.angles[YAW]=-360;assert(MeleeTest_Guarded(&edicts[11],eye));
    edicts[11].s.angles[YAW]=NAN;assert(!MeleeTest_Guarded(&edicts[11],eye));
    edicts[11].s.angles[YAW]=0;eye[0]=0;assert(!MeleeTest_Guarded(&edicts[11],eye));
    eye[0]=INFINITY;assert(!MeleeTest_Guarded(&edicts[11],eye));

    // Same attack can hit one exposed dummy while another guards; no damage path
    // runs at all for the guarded dummy, no global cancellation or target substitution.
    reset();guard_gate.value=1;front_dummy();
    VectorSet(edicts[12].s.origin,30,0,0);edicts[12].s.angles[YAW]=0;
    for(int i=0;i<9;i++)results[i].ent=&edicts[11+i%2];
    assert(swing()==1 && damages==1 && damaged[0]==12);
    assert(edicts[11].health==100 && edicts[12].health==75);

    // Whole-swing dedup includes blocked contacts. Moving behind or disabling
    // guard during later active groups cannot turn that same contact into damage.
    reset();gate.value=2;guard_gate.value=1;expected_samples=3;
    clients[0].pers.connected=true;edicts[1].viewheight=22;front_dummy();
    assert(G_StartMeleeTest(&edicts[1],incoming));
    timed_tick(1);assert(!queries && !prints);
    timed_tick(2);assert(queries==3 && !damages && prints==1);
    assert(clients[0].melee_attack.hit_count==1 && clients[0].melee_attack.blocked_count==1);
    edicts[1].s.origin[0]=60;guard_gate.value=0;
    timed_tick(3);timed_tick(4);assert(!damages && edicts[11].health==100 && prints==1);
    for(int f=5;f<=8;f++)timed_tick(f);
    assert(strstr(output,"dummy hits=0 blocked=1") && !clients[0].melee_attack.active);
    assert(G_StartMeleeTest(&edicts[1],incoming));
    timed_tick(9);timed_tick(10);assert(damages==1 && edicts[11].health==75);

    // Debug line switch does not bypass guard or create damage effects.
    reset();guard_gate.value=1;debug_gate.value=1;front_dummy();
    assert(swing()==0 && !damages && messages==9 && edicts[11].health==100);
    // Ineligible entities never reach guard/damage/contact handling.
    reset();guard_gate.value=1;
    for(int i=0;i<9;i++)results[i].ent=&edicts[2];
    assert(!swing() && !damages && !prints && edicts[2].health==100);
    return 0;
}
