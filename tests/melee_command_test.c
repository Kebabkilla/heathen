/* Command main reusing camera_aim_server_test.c's actual-camera/mock-trace prelude.
 * GPL-2.0-or-later. */
cvar_t *g_meleetest=&enabled;
static int strikes, placements;
static bool cleared;
static vec3_t strike_eye,strike_direction;
int G_MeleeTestStrike(edict_t *ent,const vec3_t eye,const vec3_t direction) {
    assert(ent==&edicts[1]);strikes++;
    VectorCopy(eye,strike_eye);VectorCopy(direction,strike_direction);return 1;
}
void G_MeleeTestTarget(edict_t *ent,bool clear) {assert(ent==&edicts[1]);placements++;cleared=clear;}
static int timed_starts;
bool G_StartMeleeTest(edict_t *ent,const vec3_t direction) {
    assert(ent==&edicts[1]);timed_starts++;client.melee_attack.active=true;return true;
}
void G_StopSwordPractice(edict_t *ent) { assert(ent==&edicts[1]); }
/* MELEE_COMMAND */
/* TARGET_COMMAND */
int main(void) {
    reset();enabled.value=0;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();arguments=7;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();args[2]="nan";Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();edicts[1].health=0;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();client.resp.spectator=true;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();client.pers.connected=false;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();level.intermission_framenum=1;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && !queries);
    reset();camera_embedded=true;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && queries==1);
    // Even an unusable camera attempt consumes the rate limit, preventing trace spam.
    camera_embedded=false;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && queries==1);
    reset();VectorSet(target,-20,20,52);Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && queries==2);
    reset();path_embedded=true;Cmd_MeleeTest_f(&edicts[1]);assert(!strikes && queries==3);

    reset();Cmd_MeleeTest_f(&edicts[1]);assert(strikes==1 && queries==3 && client.melee_swung);
    assert(!client.cameraaim_reported);assert(fabsf(VectorLength(strike_direction)-1)<0.001f);
    vec3_t eye={10,20,52};near_vector(strike_eye,eye);
    assert(client.v_angle[YAW]==0 && edicts[1].health==100); // Do not redirect network aim or self-damage.
    Cmd_MeleeTest_f(&edicts[1]);assert(strikes==1 && queries==3);
    level.framenum=5;Cmd_MeleeTest_f(&edicts[1]);assert(strikes==1 && queries==3);
    queries=0;level.framenum=6;Cmd_MeleeTest_f(&edicts[1]);assert(strikes==2 && queries==3);
    queries=0;level.framenum=1;Cmd_MeleeTest_f(&edicts[1]);assert(strikes==3); // Rewind safe.
    // Obstructed central path still doesn't bypass each melee sample's own collision.
    reset();character_fraction=0.25f;Cmd_MeleeTest_f(&edicts[1]);assert(strikes==4);

    reset();arguments=1;enabled.value=0;Cmd_MeleeTarget_f(&edicts[1]);assert(!placements);
    enabled.value=1;arguments=2;args[1]="anything";Cmd_MeleeTarget_f(&edicts[1]);assert(!placements);
    arguments=1;Cmd_MeleeTarget_f(&edicts[1]);assert(placements==1 && !cleared && !queries);
    Cmd_MeleeTarget_f(&edicts[1]);assert(placements==1); // Same per-player cooldown as swing.
    arguments=2;args[1]="clear";level.framenum=6;Cmd_MeleeTarget_f(&edicts[1]);assert(placements==2 && cleared);
    reset();arguments=1;edicts[1].health=0;Cmd_MeleeTarget_f(&edicts[1]);assert(placements==2);
    reset();enabled.value=2;Cmd_MeleeTest_f(&edicts[1]);
    assert(timed_starts==1 && strikes==4 && client.melee_attack.active);
    Cmd_MeleeTest_f(&edicts[1]);assert(timed_starts==1);
    arguments=1;level.framenum=10;Cmd_MeleeTarget_f(&edicts[1]);assert(placements==2);
    // The host can stop combat first without stranding the requester's fixture.
    reset();enabled.value=0;arguments=2;args[1]="clear";
    Cmd_MeleeTarget_f(&edicts[1]);assert(placements==3 && cleared && !queries);
    Cmd_MeleeTarget_f(&edicts[1]);assert(placements==3); // Existing rate limit retained.
    level.framenum=6;args[1]="clear extra";
    Cmd_MeleeTarget_f(&edicts[1]);assert(placements==3);
    arguments=1;Cmd_MeleeTarget_f(&edicts[1]);assert(placements==3); // Placement still gated.
    arguments=2;args[1]="clear";client.pers.connected=false;
    Cmd_MeleeTarget_f(&edicts[1]);assert(placements==3);
    return 0;
}
