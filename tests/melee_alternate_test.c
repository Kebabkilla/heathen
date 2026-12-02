/* Actual optional forward/return timing and collision sample order.
 * GPL-2.0-or-later. Uses melee_test.c's module/mocked imports. */
static const vec3_t aim = { 1, 0, 0 };
static bool toggle_during;
static void prepare(void)
{
    reset();gate.value=2;alternate_gate.value=1;expected_samples=3;
    clients[0].pers.connected=clients[1].pers.connected=true;
    edicts[1].viewheight=edicts[2].viewheight=22;toggle_during=false;
}
static void complete(bool reverse,vec3_t *record)
{
    int start=level.framenum;
    bool enabled=alternate_gate.value!=0;
    edicts[11].health=100;
    assert(G_StartMeleeTest(&edicts[1],aim));
    assert(clients[0].melee_attack.alternating==enabled && clients[0].melee_attack.reverse==reverse);
    assert(!G_StartMeleeTest(&edicts[1],aim)); // Busy doesn't consume next side.
    for(int age=0;age<=8;age++) {
        level.framenum=start+age;queries=0;
        if(age==1 && toggle_during) {alternate_gate.value=!enabled;toggle_during=false;}
        G_UpdateMeleeTest(&edicts[1]);
        assert(queries==((age>=2 && age<=4) ? 3 : 0));
        if(age>=2 && age<=4 && record)
            for(int i=0;i<3;i++)VectorCopy(ends[i],record[(age-2)*3+i]);
    }
    assert(!clients[0].melee_attack.active);
    bool pending=clients[0].melee_next_reverse;
    G_UpdateMeleeTest(&edicts[1]);assert(clients[0].melee_next_reverse==pending); // No double completion.
    assert(clients[0].melee_next_reverse==(enabled && alternate_gate.value && !reverse));
}
int main(void)
{
    vec3_t forward[9],backward[9],again[9];
    prepare();complete(false,forward);assert(clients[0].melee_next_reverse && damages==1);
    complete(true,backward);assert(!clients[0].melee_next_reverse && damages==2);
    complete(false,again);assert(clients[0].melee_next_reverse && damages==3);
    for(int i=0;i<9;i++) {
        assert(VectorCompare(forward[i],backward[8-i]));
        assert(VectorCompare(forward[i],again[i]));
        assert(fabsf(VectorLength(forward[i])-sqrtf(60*60+22*22))<.001f);
    }
    // Invalid requests leave the pending return sweep alone.
    vec3_t bad={2,0,0};assert(!G_StartMeleeTest(&edicts[1],bad));
    assert(clients[0].melee_next_reverse && !clients[0].melee_attack.active);
    // A cancel (not recovery completion) resets the sequence.
    assert(G_StartMeleeTest(&edicts[1],aim) && clients[0].melee_attack.reverse);
    G_CancelMeleeTest(&edicts[1]);assert(!clients[0].melee_next_reverse);
    complete(false,NULL);
    // Other players have independent pending sides and committed attacks.
    assert(clients[0].melee_next_reverse && !clients[1].melee_next_reverse);
    assert(G_StartMeleeTest(&edicts[2],aim) && !clients[1].melee_attack.reverse);
    G_CancelMeleeTest(&edicts[2]);assert(clients[0].melee_next_reverse);

    // Changing the option does not rewrite the already committed sample order.
    toggle_during=true;complete(true,backward);assert(!clients[0].melee_next_reverse && !alternate_gate.value);
    for(int i=0;i<9;i++)assert(VectorCompare(forward[i],backward[8-i]));
    alternate_gate.value=1;complete(false,NULL);
    // Enabling mid-swing doesn't retroactively make a baseline attack alternate.
    alternate_gate.value=0;toggle_during=true;complete(false,NULL);
    assert(!clients[0].melee_next_reverse && alternate_gate.value);
    complete(false,NULL);

    // Tick-gap cancellation cannot carry a return side into a later attack.
    prepare();clients[0].melee_next_reverse=true;
    assert(G_StartMeleeTest(&edicts[1],aim));level.framenum=3;
    G_UpdateMeleeTest(&edicts[1]);
    assert(!clients[0].melee_attack.active && !clients[0].melee_next_reverse && !damages);

    // Baseline mode-2 keeps its exact forward order on repeated swings.
    prepare();alternate_gate.value=0;clients[0].melee_next_reverse=true;
    complete(false,forward);complete(false,again);
    for(int i=0;i<9;i++)assert(VectorCompare(forward[i],again[i]));
    // Mode-1 strikes and idle gate/life changes reset the transient sequence.
    prepare();complete(false,NULL);expected_samples=9;queries=0;
    assert(swing()==1 && !clients[0].melee_next_reverse);
    clients[0].melee_next_reverse=true;gate.value=1;G_UpdateMeleeTest(&edicts[1]);
    assert(!clients[0].melee_next_reverse);
    gate.value=2;clients[0].melee_next_reverse=true;clients[0].resp.spectator=true;
    G_UpdateMeleeTest(&edicts[1]);assert(!clients[0].melee_next_reverse);

    // Reverse order preserves one guard decision and optional shove semantics.
    prepare();guard_gate.value=1;clients[0].melee_next_reverse=true;
    edicts[11].s.origin[0]=30;edicts[11].s.angles[YAW]=180;
    complete(true,NULL);assert(!damages && edicts[11].health==100);
    assert(strstr(output,"dummy hits=0 blocked=1"));
    prepare();push_gate.value=1;clients[0].melee_next_reverse=true;edicts[11].s.origin[0]=30;
    complete(true,NULL);assert(damages==1 && edicts[11].health==75 && edicts[11].velocity[0]==120);
    return 0;
}
