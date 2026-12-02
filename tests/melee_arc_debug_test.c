/* Network writer main reusing melee_test.c's actual module/mocked imports.
 * No real clients, asset registration or damage rendering. GPL-2.0-or-later. */
int main(void)
{
    reset();assert(swing()==1 && !messages && !net_stage); // Default off, no wire bytes.
    reset();debug_gate.value=1;
    for(int i=0;i<9;i++)results[i].fraction=1;
    assert(!swing() && !damages && messages==9 && !net_stage);
    for(int i=0;i<9;i++) {
        assert(VectorCompare(net_positions[i][0],starts[i]));
        assert(VectorCompare(net_positions[i][1],ends[i]));
        assert(fabsf(Distance(net_positions[i][0],net_positions[i][1])-60)<0.001f);
    }
    reset();debug_gate.value=1;
    for(int i=0;i<9;i++) {results[i].ent=g_edicts;VectorSet(results[i].endpos,15,0,22);}
    assert(!swing() && !damages && messages==9);
    for(int i=0;i<9;i++)assert(net_positions[i][1][0]==15 && net_positions[i][1][2]==22);
    reset();debug_gate.value=1;
    for(int i=0;i<9;i++)results[i].startsolid=true;
    assert(!swing() && !messages);
    reset();debug_gate.value=1;
    for(int i=0;i<9;i++)results[i].allsolid=true;
    assert(!swing() && !messages);
    // Enabling debug doesn't increase dummy damage: one contact, not nine.
    reset();debug_gate.value=1;assert(swing()==1 && damages==1 && messages==9 && edicts[11].health==75);

    reset();gate.value=2;debug_gate.value=1;expected_samples=3;
    clients[0].pers.connected=true;edicts[1].viewheight=22;
    vec3_t forward={1,0,0};assert(G_StartMeleeTest(&edicts[1],forward));
    for(int age=0;age<=8;age++) {
        level.framenum=age;queries=0;G_UpdateMeleeTest(&edicts[1]);
        assert(messages==(age<2 ? 0 : age==2 ? 3 : age==3 ? 6 : 9));
        G_UpdateMeleeTest(&edicts[1]); // Duplicate updates create no duplicate beam.
        assert(messages==(age<2 ? 0 : age==2 ? 3 : age==3 ? 6 : 9));
    }
    assert(damages==1 && edicts[11].health==75 && !clients[0].melee_attack.active);
    reset();gate.value=2;debug_gate.value=1;expected_samples=3;
    clients[0].pers.connected=true;assert(G_StartMeleeTest(&edicts[1],forward));
    level.framenum=2;G_UpdateMeleeTest(&edicts[1]); // Gap cancellation: no catch-up effects.
    assert(!messages && !clients[0].melee_attack.active);
    return 0;
}
