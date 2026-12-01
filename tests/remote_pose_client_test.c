/* Actual client receiver/draw functions, mocked byte reader and renderer. GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>
#include <setjmp.h>

client_state_t cl;
client_static_t cls;
centity_t cl_entities[MAX_EDICTS];
static byte bytes[HEATHEN_POSE_BYTES];
static int length, readpos, registrations, draws;
static bool missing;
static entity_t rendered[2];
static jmp_buf failure;

void Com_Error(error_type_t type, const char *format, ...) { longjmp(failure, 1); }
int MSG_ReadByte(void) {
    if (readpos >= length) return -1; // Match the real MSG_ReadByte underflow contract.
    return bytes[readpos++];
}
qhandle_t R_RegisterModel(const char *path) {
    registrations++;
    if (!strcmp(path,"players/male/tris.md2")) return 11;
    if (!strcmp(path,"players/heathen_preview/upper.md2")) return 12;
    if (!strcmp(path,"players/heathen_preview/lower.md2")) return 13;
    assert(!strcmp(path,"players/heathen_preview/legs4.md2"));
    return missing ? 0 : 14;
}
void V_AddEntity(const entity_t *ent) { assert(draws < 2); rendered[draws++] = *ent; }

/* POSE_PARSE */
/* POSE_FRAMES */
/* POSE_DRAW */

static void batch(unsigned tick, unsigned yaw, unsigned generation, unsigned count) {
    pose_wire_batch_t b = { 0 };
    b.tick = tick; b.count = count;
    b.entries[0].number = 2; b.entries[0].yaw = ANGLE2SHORT(yaw);
    b.entries[0].generation = generation;
    b.entries[0].flags = 3 | HEATHEN_POSE_MOVING | HEATHEN_POSE_GROUND;
    length = PoseWire_Encode(bytes, &b); assert(length); readpos = 0;
}
static void receive(void) { assert(!setjmp(failure)); CL_ParseRemotePoses(); }
int main(void) {
    cls.realtime = 1000;
    batch(1,359,5,1); receive(); assert(!cl.remotePoses[1].valid); // Unrequested.
    cl.poseFollow = true;
    batch(1,359,5,1); receive();
    assert(cl.remotePoses[1].valid && cl.remotePoseTick == 1);
    assert(fabsf(cl.remotePoses[1].yaw-359) < 0.01f);
    cls.realtime += 100; batch(2,1,5,1); receive();
    assert(fabsf(cl.remotePoses[1].from_yaw-359) < 0.01f);
    assert(fabsf(PoseWire_Yaw(cl.remotePoses[1].from_yaw,cl.remotePoses[1].yaw,50) - 360) < 0.02f);
    batch(1,180,5,1); receive(); assert(cl.remotePoseTick == 2); // Ignore reorder.
    cls.realtime += 100; batch(3,90,6,1); receive();
    assert(cl.remotePoses[1].from_yaw == 90); // New spawn generation snaps.
    cl_entities[2].current.event = EV_PLAYER_TELEPORT;
    batch(4,180,6,1); receive(); assert(cl.remotePoses[1].from_yaw == 180);
    cl_entities[2].current.event = 0;
    entity_t ent = {0}, before, expected;
    ent.model = 11; ent.skin = 8; ent.frame = 42; ent.oldframe = 41;
    ent.alpha = 0.3f; ent.backlerp = 0.4f; ent.scale = 1.25f; ent.flags = RF_TRANSLUCENT;
    VectorSet(ent.angles,20,45,5); VectorSet(ent.origin,1,2,3);
    VectorSet(ent.oldorigin,0,1,2); before = ent;
    assert(CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0));
    assert(draws == 2 && registrations == 4);
    expected = ent; expected.model = 14; VectorSet(expected.angles,0,180,0);
    expected.frame += 594; expected.oldframe += 594;
    assert(!memcmp(&expected,&rendered[0],sizeof(ent)));
    expected = ent; expected.model = 12; expected.angles[PITCH] = expected.angles[ROLL] = 0;
    assert(!memcmp(&expected,&rendered[1],sizeof(ent)));
    assert(!memcmp(&ent,&before,sizeof(ent)));
    draws = 0;
    cl_entities[2].current.event = EV_PLAYER_TELEPORT;
    assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0));
    cl_entities[2].current.event = 0;
    assert(!CL_AddRemoteBodyPreview(&ent,1,MODELINDEX_PLAYER,0)); // Local untouched.
    assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,EF_COLOR_SHELL));
    ent.frame = 180; assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0)); ent = before;
    ent.model = 99; assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0)); ent = before;
    cls.demo.playback = true;
    assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0));
    batch(5,90,6,1); receive(); assert(cl.remotePoseTick == 4);
    cls.demo.playback = false;
    cls.realtime += HEATHEN_POSE_TTL + 1;
    assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0));
    batch(6,270,6,1); receive(); assert(cl.remotePoses[1].from_yaw == 270);
    cl.splitBodyDirectional = 0; cl.legMotionRegistered = false; missing = true;
    assert(!CL_AddRemoteBodyPreview(&ent,2,MODELINDEX_PLAYER,0)); assert(!draws);
    batch(7,0,6,0); receive(); assert(!cl.remotePoses[1].valid); // Omitted slot cleared.
    // Malformed/truncated packets must fail without committing live cache state.
    batch(8,0,6,1); bytes[0] = 2;
    if (!setjmp(failure)) { CL_ParseRemotePoses(); assert(false); }
    assert(cl.remotePoseTick == 7);
    batch(8,0,6,1); length--;
    if (!setjmp(failure)) { CL_ParseRemotePoses(); assert(false); }
    assert(cl.remotePoseTick == 7);
    batch(8,0,6,1); bytes[5] = HEATHEN_POSE_LIMIT + 1;
    if (!setjmp(failure)) { CL_ParseRemotePoses(); assert(false); }
    assert(cl.remotePoseTick == 7);
    return 0;
}
