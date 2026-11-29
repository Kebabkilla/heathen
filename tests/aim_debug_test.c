/* Actual aim-debug capture/projection with mocked collision. GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>

client_state_t cl;
static cvar_t enabled;
cvar_t *cl_aimdebug = &enabled;
const vec3_t vec3_origin = { 0, 0, 0 };
static bsp_t bsp;
static trace_t results[2];
static int queries;
static vec3_t starts[2], ends[2];

/* ANGLE_VECTORS_FUNCTION */

static void CL_LerpedTrace(trace_t *trace, const vec3_t start, const vec3_t end,
                           const vec3_t mins, const vec3_t maxs, int mask)
{
    assert(queries < 2);
    assert(mask == (CONTENTS_SOLID | CONTENTS_WINDOW));
    assert(VectorCompare(mins, vec3_origin) && VectorCompare(maxs, vec3_origin));
    VectorCopy(start, starts[queries]);
    VectorCopy(end, ends[queries]);
    *trace = results[queries++];
}

/* AIM_UPDATE_FUNCTION */
/* AIM_VISIBILITY_FUNCTION */
/* AIM_PROJECTION_FUNCTION */

static void reset(void)
{
    memset(&cl, 0, sizeof(cl));
    memset(results, 0, sizeof(results));
    queries = 0;
    enabled.integer = 1;
    cl.bsp = &bsp;
    cl.frame.valid = true;
    cl.frame.ps.pmove.pm_type = PM_NORMAL;
    cl.frame.ps.stats[STAT_HEALTH] = 100;
    VectorSet(cl.refdef.vieworg, 0, 0, 22);
    VectorSet(cl.v_forward, 1, 0, 0);
    results[0].fraction = 100.0f / 8192;
    VectorSet(results[0].endpos, 100, 0, 22);
    VectorSet(results[0].plane.normal, -1, 0, 0);
    results[1].fraction = 1;
}

int main(void)
{
    reset();
    CL_UpdateAimDebug();
    assert(queries == 1 && cl.aimDebugValid);
    assert(starts[0][0] == 0 && starts[0][2] == 22);
    assert(ends[0][0] == 8192 && ends[0][2] == 22);
    assert(cl.aimDebugPoint[0] == 99.75f && cl.aimDebugPoint[2] == 22);
    // Emulate shoulder camera placement AFTER eye-ray capture. It changes
    // visibility/projection, never the eye ray or its point.
    VectorSet(cl.refdef.vieworg, -80, -20, 38);
    CL_CheckAimDebugVisibility();
    assert(queries == 2 && cl.aimDebugValid);
    assert(starts[1][0] == -80 && starts[1][1] == -20 && starts[1][2] == 38);
    assert(VectorCompare(ends[1], cl.aimDebugPoint));
    assert(cl.aimDebugPoint[0] == 99.75f);

    for (int failure = 0; failure < 7; failure++) {
        reset();
        cl.aimDebugValid = true; // stale result must be cleared each update
        switch (failure) {
        case 0: enabled.integer = 0; break;
        case 1: cl.frame.valid = false; break;
        case 2: cl.bsp = NULL; break;
        case 3: cl.frame.ps.pmove.pm_type = PM_SPECTATOR; break;
        case 4: cl.frame.ps.stats[STAT_HEALTH] = 0; break;
        case 5: cl.frame.ps.pmove.pm_type = PM_DEAD; break;
        case 6: cl.frame.ps.pmove.pm_type = PM_FREEZE; break;
        }
        CL_UpdateAimDebug();
        CL_CheckAimDebugVisibility();
        assert(!cl.aimDebugValid && queries == 0);
    }
    for (int failure = 0; failure < 3; failure++) {
        reset();
        if (failure == 0) results[0].startsolid = true;
        if (failure == 1) results[0].allsolid = true;
        if (failure == 2) results[0].fraction = 1;
        CL_UpdateAimDebug();
        CL_CheckAimDebugVisibility();
        assert(!cl.aimDebugValid && queries == 1);

        reset();
        if (failure == 0) results[1].startsolid = true;
        if (failure == 1) results[1].allsolid = true;
        if (failure == 2) results[1].fraction = 0.5f;
        CL_UpdateAimDebug();
        CL_CheckAimDebugVisibility();
        assert(!cl.aimDebugValid && queries == 2);
    }

    refdef_t view;
    vec3_t point = {100, 0, 0};
    int x, y;
    memset(&view, 0, sizeof(view));
    view.width = 640;
    view.height = 480;
    view.fov_x = view.fov_y = 90;
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && x == 320 && y == 240);
    VectorSet(point, 100, -50, 50);
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && x == 480 && y == 120);
    view.fov_x = 60;
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && x == 597 && y == 120);
    view.fov_x = 90;
    view.fov_y = 60;
    view.width = 1280;
    view.height = 720;
    view.x = 20;
    view.y = 30;
    VectorSet(point, 100, -50, 0);
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && x == 980 && y == 390);
    VectorSet(view.vieworg, 20, -30, 10);
    VectorSet(point, 120, -30, 10);
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && x == 660 && y == 390);
    view.viewangles[YAW] = 90;
    VectorSet(point, 20, 70, 10);
    assert(SCR_ProjectAimPoint(&view, point, &x, &y) && abs(x - 660) <= 1 && y == 390);

    VectorCopy(view.vieworg, point);
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    point[1] -= 100; // behind camera
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    VectorSet(point, 2000, 70, 10); // far outside horizontal view
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    VectorSet(point, 20, 70, 10);
    view.fov_y = 180;
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    view.fov_y = 0;
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    view.fov_y = NAN;
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    view.fov_y = 60;
    view.width = 0;
    assert(!SCR_ProjectAimPoint(&view, point, &x, &y));
    puts("Eye-ray capture, visibility and final-camera projection tests passed.");
    return 0;
}
