/* Camera math/call-order harness. GPL-2.0-or-later.
 * The Python test inserts the actual camera and AngleVectors functions below.
 * Tracing is mocked: this does not test BSP collision or rendered visibility.
 */
#include "shared/shared.h"
#include <assert.h>

static struct {
    struct { struct { int stats[MAX_STATS]; } ps; } frame;
    struct { vec3_t vieworg, viewangles; } refdef;
    vec3_t playerEntityOrigin, v_forward, v_right, v_up;
    float thirdPersonAlpha;
    bool thirdPersonView;
} cl;
static cvar_t side_var, range_var, angle_var, height_var;
static cvar_t *cl_thirdperson_height = &height_var;
static cvar_t *cl_thirdperson_side = &side_var;
static cvar_t *cl_thirdperson_range = &range_var;
static cvar_t *cl_thirdperson_angle = &angle_var;
static vec3_t requested, trace_start;
static float trace_fraction;
static int traces;

static float Cvar_ClampValue(cvar_t *var, float low, float high)
{
    var->value = Q_clipf(var->value, low, high);
    return var->value;
}

// Menu lifecycle is tested separately using the actual menu implementation.
// Here also verify that the actual camera uses preview values BEFORE tracing.
static bool preview;
static float UI_CameraValue(cvar_t *var, float low, float high)
{
    if (preview) {
        if (var == cl_thirdperson_range) return 90;
        if (var == cl_thirdperson_side) return -30;
        if (var == cl_thirdperson_height) return 20;
    }
    return Cvar_ClampValue(var, low, high);
}

/* ANGLE_VECTORS_FUNCTION */

static void CL_LerpedTrace(trace_t *tr, const vec3_t start, const vec3_t end,
                          const vec3_t mins, const vec3_t maxs, int mask)
{
    traces++;
    memset(tr, 0, sizeof(*tr));
    assert(mask == CONTENTS_SOLID);
    for (int i = 0; i < 3; i++) {
        assert(mins[i] == -4 && maxs[i] == 4);
        trace_start[i] = start[i];
        requested[i] = end[i];
        tr->endpos[i] = start[i] + trace_fraction * (end[i] - start[i]);
    }
    tr->fraction = trace_fraction;
}

/* CAMERA_FUNCTION */

static void reset(float side, float yaw)
{
    memset(&cl, 0, sizeof(cl));
    side_var.value = side;
    height_var.value = 8;
    range_var.value = 100;
    angle_var.value = 0;
    trace_fraction = 1;
    traces = 0;
    cl.frame.ps.stats[STAT_HEALTH] = 100;
    cl.playerEntityOrigin[2] = 24;
    cl.refdef.vieworg[2] = 46;
    cl.refdef.viewangles[YAW] = yaw;
    AngleVectors(cl.refdef.viewangles, cl.v_forward, cl.v_right, cl.v_up);
}

static void near_value(float actual, float expected)
{
    assert(fabsf(actual - expected) < 0.001f);
}

int main(void)
{
    reset(0, 0);
    CL_SetupThirdPersionView();
    near_value(requested[0], -100);
    near_value(requested[1], 0);
    near_value(requested[2], 54);
    assert(traces == 1 && cl.thirdPersonView);
    near_value(cl.thirdPersonAlpha, 1);

    reset(24, 0);
    CL_SetupThirdPersionView();
    near_value(requested[0], -100);
    near_value(requested[1], -24);
    near_value(cl.refdef.viewangles[YAW], 0);

    reset(-24, 90);
    CL_SetupThirdPersionView();
    near_value(requested[0], -24);
    near_value(requested[1], -100);
    near_value(cl.refdef.viewangles[YAW], 90);

    reset(999, 0);
    CL_SetupThirdPersionView();
    near_value(requested[1], -64);
    near_value(side_var.value, 64);
    reset(-999, 0);
    CL_SetupThirdPersionView();
    near_value(requested[1], 64);
    near_value(side_var.value, -64);

    reset(24, 0);
    trace_fraction = 0.25f;
    CL_SetupThirdPersionView();
    near_value(cl.refdef.vieworg[0], -25);
    near_value(cl.refdef.vieworg[1], -6);
    near_value(cl.refdef.vieworg[2], 31.5f);
    near_value(cl.thirdPersonAlpha, 0.25f);
    near_value(trace_start[2], 24);
    near_value(cl.playerEntityOrigin[2], 24);
    assert(traces == 1);

    reset(24, 0);
    angle_var.value = 30;
    CL_SetupThirdPersionView();
    near_value(requested[0], -100 * cosf(DEG2RAD(30)));
    near_value(requested[1], 50 - 24);
    near_value(cl.refdef.viewangles[YAW], -30);
    // Higher/closer framing: all offsets must be applied before collision.
    reset(16, 0);
    range_var.value = 90;
    height_var.value = 16;
    trace_fraction = 0.5f;
    CL_SetupThirdPersionView();
    near_value(requested[0], -90);
    near_value(requested[1], -16);
    near_value(requested[2], 62);
    near_value(cl.refdef.vieworg[0], -45);
    near_value(cl.refdef.vieworg[1], -8);
    near_value(cl.refdef.vieworg[2], 43);
    assert(traces == 1);

    reset(16, 0);
    height_var.value = 999;
    CL_SetupThirdPersionView();
    near_value(height_var.value, 64);
    near_value(requested[2], 110);
    reset(16, 0);
    height_var.value = -999;
    CL_SetupThirdPersionView();
    near_value(height_var.value, 0);
    near_value(requested[2], 46);

    reset(16, 0);
    height_var.value = 16;
    cl.refdef.vieworg[2] = 22; // Lower eye position, e.g. while crouched.
    CL_SetupThirdPersionView();
    near_value(requested[2], 38);
    near_value(cl.playerEntityOrigin[2], 24);
    reset(20, 0);
    height_var.value = 16;
    range_var.value = 80;
    CL_SetupThirdPersionView();
    near_value(requested[0], -80);
    near_value(requested[1], -20);
    near_value(requested[2], 62);

    reset(20, 0);
    range_var.value = -999;
    CL_SetupThirdPersionView();
    near_value(range_var.value, 40);
    near_value(requested[0], -40);
    reset(20, 0);
    range_var.value = 999;
    CL_SetupThirdPersionView();
    near_value(range_var.value, 160);
    near_value(requested[0], -160);
    reset(20, 0);
    range_var.value = 80;
    height_var.value = 16;
    trace_fraction = 0.5f;
    preview = true;
    CL_SetupThirdPersionView();
    near_value(requested[0], -90);
    near_value(requested[1], 30);
    near_value(requested[2], 66);
    near_value(cl.refdef.vieworg[0], -45);
    near_value(cl.refdef.vieworg[1], 15);
    near_value(cl.refdef.vieworg[2], 45);
    near_value(side_var.value, 20);
    near_value(range_var.value, 80);
    near_value(height_var.value, 16);
    assert(traces == 1);
    preview = false;
    reset(20, 0);
    trace_fraction = 0;
    CL_SetupThirdPersionView();
    for (int axis = 0; axis < 3; axis++) {
        near_value(cl.refdef.vieworg[axis], cl.playerEntityOrigin[axis]);
        assert(isfinite(cl.refdef.viewangles[axis]));
    }
    near_value(cl.thirdPersonAlpha, 0);
    assert(traces == 1 && cl.thirdPersonView);

    // Steep looks plus maximum framing must still produce finite math. This
    // does not establish real near-plane clearance or low-ceiling behavior.
    for (int pitch = -89; pitch <= 89; pitch += 178) {
        reset(-64, 359);
        range_var.value = 160;
        height_var.value = 64;
        cl.refdef.viewangles[PITCH] = pitch;
        AngleVectors(cl.refdef.viewangles, cl.v_forward, cl.v_right, cl.v_up);
        CL_SetupThirdPersionView();
        for (int axis = 0; axis < 3; axis++) {
            assert(isfinite(cl.refdef.vieworg[axis]));
            assert(isfinite(cl.refdef.viewangles[axis]));
        }
        assert(traces == 1);
    }
    puts("Camera preferences, shoulder/height math and trace-call tests passed.");
    return 0;
}
