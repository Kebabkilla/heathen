/* Camera-first diagnostic: actual server and client camera functions, mocked traces.
 * No BSP, socket, attacks or damage. GPL-2.0-or-later. */
#include "../src/game/g_local.h"
#include <assert.h>

static edict_t edicts[3];
edict_t *g_edicts = edicts;
static gclient_t client;
static cvar_t enabled;
cvar_t *g_cameraaimcheck = &enabled;
game_import_t gi;
level_locals_t level;
static const char *args[6] = { "cameraaimcheck", "1", "80", "16", "20", "0" };
static int arguments = 6, queries, prints;
static vec3_t starts[3], ends[3], mins_seen[3], maxs_seen[3];
static int masks[3];
static bool hulls[3], camera_embedded, intent_embedded, path_embedded;
static float fraction = 1, character_fraction = 1;
static vec3_t target;
static char output[2048];
static gclient_t saved_client;
static edict_t saved_player;

/* Include the real client camera function too to detect geometric drift. */
static struct {
    struct { struct { int stats[MAX_STATS]; } ps; } frame;
    struct { vec3_t vieworg, viewangles; } refdef;
    vec3_t playerEntityOrigin, v_forward, v_right, v_up;
    float thirdPersonAlpha;
    bool thirdPersonView;
} cl;
static cvar_t range_var, height_var, side_var, angle_var;
static cvar_t *cl_thirdperson_range = &range_var, *cl_thirdperson_height = &height_var;
static cvar_t *cl_thirdperson_side = &side_var, *cl_thirdperson_angle = &angle_var;
static vec3_t client_requested;
static float UI_CameraValue(cvar_t *v, float low, float high) { return Q_clipf(v->value, low, high); }
static void CL_LerpedTrace(trace_t *tr, const vec3_t start, const vec3_t end,
                           const vec3_t mins, const vec3_t maxs, int mask) {
    assert(mask == CONTENTS_SOLID && mins[0] == -4 && maxs[0] == 4);
    VectorCopy(end, client_requested);
    memset(tr, 0, sizeof(*tr)); tr->fraction = fraction;
    for (int i = 0; i < 3; i++) tr->endpos[i] = start[i] + fraction * (end[i] - start[i]);
}
/* ANGLES */
/* CLIENT_CAMERA */
/* TRACE_KIND */
/* READ_SETTING */
/* CAMERA_QUERY */
/* CAMERA_COMMAND */

static int mock_argc(void) { return arguments; }
static char *mock_argv(int i) { assert(i >= 0 && i < 6); return (char *)args[i]; }
static void mock_print(edict_t *ent, int priority, const char *fmt, ...) {
    va_list ap; assert(ent == &edicts[1] && priority == PRINT_HIGH);
    va_start(ap, fmt);
    int n = vsnprintf(output + strlen(output), sizeof(output) - strlen(output), fmt, ap);
    va_end(ap); assert(n >= 0 && n < 512); prints++;
}
static trace_t q_gameabi mock_trace(const vec3_t start, const vec3_t mins,
                                    const vec3_t maxs, const vec3_t end,
                                    edict_t *ignore, int mask) {
    assert(queries < 3 && ignore == &edicts[1]);
    int n = queries++;
    trace_t tr = { 0 }; tr.fraction = 1;
    VectorCopy(start, starts[n]); VectorCopy(end, ends[n]); masks[n] = mask;
    hulls[n] = mins != NULL; assert((mins != NULL) == (maxs != NULL));
    if (mins) {
        VectorCopy(mins, mins_seen[n]); VectorCopy(maxs, maxs_seen[n]);
        tr.startsolid = camera_embedded; tr.fraction = fraction;
        for (int i = 0; i < 3; i++) tr.endpos[i] = start[i] + fraction * (end[i] - start[i]);
    } else if (n == (!strcmp(args[1],"1") ? 1 : 0)) {
        tr.allsolid = intent_embedded; tr.fraction = 0.5f;
        VectorCopy(target, tr.endpos); tr.ent = &edicts[2];
    } else {
        tr.startsolid = path_embedded; tr.fraction = character_fraction;
        for (int i = 0; i < 3; i++) tr.endpos[i] = start[i] + tr.fraction * (end[i] - start[i]);
        tr.ent = g_edicts;
    }
    return tr;
}
static void reset(void) {
    memset(edicts,0,sizeof(edicts)); memset(&client,0,sizeof(client));
    memset(&level,0,sizeof(level)); memset(&cl,0,sizeof(cl));
    memset(output,0,sizeof(output)); memset(hulls,0,sizeof(hulls));
    arguments = 6; args[1]="1"; args[2]="80"; args[3]="16"; args[4]="20"; args[5]="0";
    enabled.value=1; queries=prints=0; fraction=character_fraction=1;
    camera_embedded=intent_embedded=path_embedded=false;
    edicts[1].client=&client; edicts[1].inuse=true; edicts[1].health=100;
    edicts[1].viewheight=22; client.pers.connected=true;
    client.ps.pmove.pm_type=PM_NORMAL;
    VectorSet(edicts[1].s.origin,10,20,30); VectorSet(target,200,20,52);
    gi.argc=mock_argc; gi.argv=mock_argv; gi.cprintf=mock_print; gi.trace=mock_trace;
}
static void run(void) {
    // Only the diagnostic cooldown may change, not angles, velocity, HP, poses, etc.
    saved_client=client; saved_player=edicts[1];
    Cmd_CameraAimCheck_f(&edicts[1]);
    saved_client.cameraaim_reported=client.cameraaim_reported;
    saved_client.cameraaim_report_frame=client.cameraaim_report_frame;
    assert(!memcmp(&saved_client,&client,sizeof(client)));
    assert(!memcmp(&saved_player,&edicts[1],sizeof(saved_player)));
}
static void near_vector(const vec3_t a, const vec3_t b) {
    for (int i=0;i<3;i++) assert(fabsf(a[i]-b[i]) < 0.003f);
}
int main(void) {
    reset(); enabled.value=0; run(); assert(!queries && strstr(output,"disabled"));
    reset(); arguments=1; run(); assert(!queries && strstr(output,"Usage"));
    reset(); arguments=7; run(); assert(!queries);
    const char *bad[]={"nan","inf","-inf","1oops","","99999999999999999","1;quit"};
    for (unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++) {
        reset(); args[2]=bad[i]; run(); assert(!queries);
    }
    for (int i=1;i<6;i++) {reset();args[i]="999";run();assert(!queries);}
    reset(); args[1]="0.5"; run(); assert(!queries);
    reset(); client.pers.connected=false; run(); assert(!queries);
    reset(); edicts[1].inuse=false; run(); assert(!queries);
    reset(); edicts[1].health=0; run(); assert(!queries);
    reset(); edicts[1].deadflag=1; run(); assert(!queries);
    reset(); client.resp.spectator=true; run(); assert(!queries);
    reset(); client.ps.pmove.pm_type=PM_FREEZE; run(); assert(!queries);
    reset(); level.intermission_framenum=1; run(); assert(!queries);
    reset(); client.v_angle[0]=NAN; run(); assert(!queries);
    reset(); edicts[1].s.origin[1]=INFINITY; run(); assert(!queries);

    reset(); run(); assert(queries==3 && prints==3);
    assert(hulls[0] && !hulls[1] && !hulls[2]);
    assert(masks[0]==CONTENTS_SOLID && masks[1]==MASK_SHOT && masks[2]==MASK_SHOT);
    for (int i=0;i<3;i++) assert(mins_seen[0][i]==-4 && maxs_seen[0][i]==4);
    near_vector(starts[0],edicts[1].s.origin);
    vec3_t eye={10,20,52}; near_vector(starts[2],eye); near_vector(ends[2],target);
    assert(strstr(output,"NO FIRE / NO DAMAGE") && strstr(output,"character path=range"));
    run(); assert(queries==3); // Same tick and sub-second requests do no extra work.
    level.framenum=BASE_FRAMERATE-1; run(); assert(queries==3);
    queries=0; level.framenum=BASE_FRAMERATE; run(); assert(queries==3);
    queries=0; level.framenum=1; run(); assert(queries==3); // Rewind doesn't lock out diagnostic.

    reset(); camera_embedded=true; run(); assert(queries==1 && strstr(output,"sweep=embedded"));
    reset(); intent_embedded=true; run(); assert(queries==2 && strstr(output,"hit=embedded"));
    reset(); path_embedded=true; run(); assert(queries==3 && strstr(output,"path=embedded"));
    reset(); character_fraction=0.25f; run(); assert(queries==3 && strstr(output,"path=world"));
    reset(); VectorSet(target,-20,20,52); run(); assert(queries==2 && strstr(output,"behind/too close"));
    reset(); args[1]="0"; run(); assert(queries==2 && !hulls[0]); near_vector(starts[0],eye);

    // Compare unblocked and pulled-in cameras with the actual accepted client
    // camera calculation across offsets, orbit, standing/crouching and aim angles.
    const char *sides[]={"-64","0","20","64"};
    const char *orbits[]={"-90","0","45","180"};
    for (int s=0;s<4;s++) for (int o=0;o<4;o++) for (int crouch=0;crouch<2;crouch++) {
        reset(); args[4]=sides[s]; args[5]=orbits[o];
        args[2]=crouch ? "160" : "40"; args[3]=crouch ? "64" : "0";
        edicts[1].viewheight=crouch ? -2 : 22;
        VectorSet(client.v_angle,crouch ? 65 : -45, s*90,0);
        fraction=crouch ? 0.25f : 1;
        range_var.value=strtof(args[2],NULL); height_var.value=strtof(args[3],NULL);
        side_var.value=strtof(args[4],NULL); angle_var.value=strtof(args[5],NULL);
        cl.frame.ps.stats[STAT_HEALTH]=100;
        VectorCopy(edicts[1].s.origin,cl.playerEntityOrigin);
        VectorCopy(edicts[1].s.origin,cl.refdef.vieworg); cl.refdef.vieworg[2]+=edicts[1].viewheight;
        VectorCopy(client.v_angle,cl.refdef.viewangles);
        AngleVectors(cl.refdef.viewangles,cl.v_forward,cl.v_right,cl.v_up);
        CL_SetupThirdPersionView(); run();
        near_vector(ends[0],client_requested); near_vector(starts[1],cl.refdef.vieworg);
        vec3_t actual_ray, expected_ray;
        VectorSubtract(ends[1],starts[1],actual_ray); VectorScale(actual_ray,1.0f/8192,actual_ray);
        AngleVectors(cl.refdef.viewangles,expected_ray,NULL,NULL); near_vector(actual_ray,expected_ray);
    }
    return 0;
}
