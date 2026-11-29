/* Execute actual server command with real game types and mocked imports.
 * GPL-2.0-or-later. No server, BSP, damage or networking is run.
 */
#include "../src/game/g_local.h"
#include <assert.h>
#include <stdarg.h>

static edict_t edicts[3];
edict_t *g_edicts = edicts;
static gclient_t client;
game_import_t gi;
level_locals_t level;
static cvar_t enabled;
cvar_t *g_aimcheck = &enabled;
static trace_t results[3];
static vec3_t starts[3], ends[3];
static int queries, arguments, prints;
static char output[2048];

/* ANGLE_VECTORS_FUNCTION */
/* PROJECT_SOURCE_FUNCTION */
/* TRACE_KIND_FUNCTION */
/* AIM_CHECK_FUNCTION */

static int mock_argc(void) { return arguments; }

static void mock_print(edict_t *ent, int priority, const char *fmt, ...)
{
    va_list ap;
    assert(ent == &edicts[1]); // Not broadcast or sent to another player.
    assert(priority == PRINT_HIGH);
    prints++;
    va_start(ap, fmt);
    size_t used = strlen(output);
    int size = vsnprintf(output + used, sizeof(output) - used, fmt, ap);
    va_end(ap);
    assert(size >= 0 && (size_t)size < sizeof(output) - used);
}

static trace_t q_gameabi mock_trace(const vec3_t start, const vec3_t mins,
                                    const vec3_t maxs, const vec3_t end,
                                    edict_t *ignore, int mask)
{
    assert(queries < 3);
    assert(!mins && !maxs); // Point traces, not a future projectile hull.
    assert(ignore == &edicts[1]);
    assert(mask == MASK_SHOT);
    VectorCopy(start, starts[queries]);
    VectorCopy(end, ends[queries]);
    return results[queries++];
}

static void reset(void)
{
    memset(edicts, 0, sizeof(edicts));
    memset(&client, 0, sizeof(client));
    memset(&level, 0, sizeof(level));
    memset(results, 0, sizeof(results));
    memset(output, 0, sizeof(output));
    enabled.value = 1;
    arguments = 1;
    queries = prints = 0;
    edicts[1].client = &client;
    edicts[1].inuse = true;
    edicts[1].health = 100;
    edicts[1].viewheight = 22;
    VectorSet(edicts[1].s.origin, 10, 20, 30);
    client.ps.pmove.pm_type = PM_NORMAL;
    results[0].fraction = 0.5f;
    results[0].ent = g_edicts;
    VectorSet(results[0].endpos, 100, 20, 52);
    results[1].fraction = 1;
    results[2].fraction = 1;
    VectorCopy(results[0].endpos, results[2].endpos);
}

static void run_unchanged(void)
{
    edict_t before = edicts[1];
    gclient_t client_before = client;
    level_locals_t level_before = level;
    Cmd_AimCheck_f(&edicts[1]);
    // Command must not modify authoritative player/gameplay/time state.
    assert(!memcmp(&before, &edicts[1], sizeof(before)));
    assert(!memcmp(&client_before, &client, sizeof(client)));
    assert(!memcmp(&level_before, &level, sizeof(level)));
}

static void near_vec(const vec3_t actual, float x, float y, float z)
{
    assert(fabsf(actual[0] - x) < 0.001f);
    assert(fabsf(actual[1] - y) < 0.001f);
    assert(fabsf(actual[2] - z) < 0.001f);
}

int main(void)
{
    gi.argc = mock_argc;
    gi.cprintf = mock_print;
    gi.trace = mock_trace;

    reset();
    enabled.value = 0;
    run_unchanged();
    assert(queries == 0 && strstr(output, "host must set g_aimcheck 1"));
    reset();
    arguments = 4;
    run_unchanged();
    assert(queries == 0 && strstr(output, "no target/origin arguments"));

    for (int state = 0; state < 8; state++) {
        reset();
        switch (state) {
        case 0: edicts[1].inuse = false; break;
        case 1: edicts[1].client = NULL; break;
        case 2: edicts[1].health = 0; break;
        case 3: edicts[1].deadflag = DEAD_DEAD; break;
        case 4: client.resp.spectator = true; break;
        case 5: client.ps.pmove.pm_type = PM_SPECTATOR; break;
        case 6: client.ps.pmove.pm_type = PM_FREEZE; break;
        case 7: level.intermission_framenum = 1; break;
        }
        run_unchanged();
        assert(queries == 0 && strstr(output, "living, active player"));
    }

    reset();
    run_unchanged();
    assert(queries == 3 && prints == 4);
    near_vec(starts[0], 10, 20, 52);
    near_vec(ends[0], 8202, 20, 52);
    near_vec(starts[1], 10, 20, 52);
    near_vec(ends[1], 34, 12, 44); // Q2 yaw 0 right vector points negative Y.
    near_vec(starts[2], 34, 12, 44);
    near_vec(ends[2], 100, 20, 52);
    assert(strstr(output, "NO FIRE / NO DAMAGE"));
    assert(strstr(output, "hit=world"));
    assert(strstr(output, "clearance=clear"));
    assert(strstr(output, "eye-end gap=0.00"));

    reset();
    client.v_angle[YAW] = 90;
    edicts[1].viewheight = -2; // Authoritative crouched eye, not standing default.
    run_unchanged();
    near_vec(starts[0], 10, 20, 28);
    near_vec(ends[0], 10, 8212, 28);
    near_vec(ends[1], 18, 44, 20);

    reset();
    client.v_angle[PITCH] = 90;
    run_unchanged();
    near_vec(ends[0], 10, 20, -8140);
    near_vec(ends[1], 10, 12, 20);

    // Independent command sender: no origin/angle input from the local camera.
    reset();
    VectorSet(edicts[1].s.origin, -50, 70, 100);
    run_unchanged();
    near_vec(starts[0], -50, 70, 122);
    near_vec(ends[0], 8142, 70, 122);

    for (int solid = 0; solid < 2; solid++) {
        reset();
        if (solid) results[0].allsolid = true;
        else results[0].startsolid = true;
        run_unchanged();
        assert(queries == 1 && strstr(output, "hit=embedded"));
        assert(!strstr(output, "sample muzzle") && !strstr(output, "eye end="));
    }
    for (int blocked = 0; blocked < 3; blocked++) {
        reset();
        if (blocked == 0) results[1].startsolid = true;
        if (blocked == 1) results[1].allsolid = true;
        if (blocked == 2) results[1].fraction = 0.25f;
        run_unchanged();
        assert(queries == 2 && !strstr(output, "sample path="));
        assert(strstr(output, blocked == 2 ? "clearance=blocked" : "clearance=embedded"));
    }
    reset();
    results[2].fraction = 0.5f;
    results[2].ent = &edicts[2];
    VectorSet(results[2].endpos, 70, 20, 52);
    run_unchanged();
    assert(queries == 3 && strstr(output, "sample path=entity"));
    assert(strstr(output, "eye-end gap=30.00"));

    for (int solid = 0; solid < 2; solid++) {
        reset();
        if (solid) results[2].allsolid = true;
        else results[2].startsolid = true;
        run_unchanged();
        assert(queries == 3 && strstr(output, "sample path=embedded; no usable endpoint"));
        assert(!strstr(output, "eye-end gap="));
    }

    reset();
    results[0].ent = &edicts[2];
    run_unchanged();
    assert(strstr(output, "hit=entity"));
    reset();
    results[0].fraction = 1;
    VectorSet(results[0].endpos, 8202, 20, 52);
    run_unchanged();
    assert(queries == 3 && strstr(output, "hit=range"));
    near_vec(ends[2], 8202, 20, 52);

    puts("Server aim check guards/geometry/clearance/no-mutation tests passed.");
    return 0;
}
