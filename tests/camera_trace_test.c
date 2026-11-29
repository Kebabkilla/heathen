/* Camera sweep aggregation regression harness, GPL-2.0-or-later.
 * Uses real client types plus actual CL_LerpedTrace and CM_ClipEntity.
 * Low-level world/transformed BSP queries return controlled trace results.
 * This does not simulate brush geometry, near-plane clipping or a renderer.
 */
#include "../src/client/client.h"
#include <assert.h>

client_state_t cl;
centity_t cl_entities[MAX_EDICTS];
static bsp_t bsp;
static mnode_t nodes[3];
static mmodel_t models[2];
static centity_t entities[4];
static trace_t world_result, brush_results[2];
static int world_calls, brush_calls;
static vec3_t seen_origin[2], seen_angles[2];
static const vec3_t start = { 0, 0, 24 }, end = { -80, -20, 62 };
static const vec3_t mins = { -4, -4, -4 }, maxs = { 4, 4, 4 };

static void check_query(const vec3_t a, const vec3_t b,
                        const vec3_t low, const vec3_t high, int mask, bool extended)
{
    assert(mask == CONTENTS_SOLID && extended == cl.csr.extended);
    for (int i = 0; i < 3; i++) {
        assert(a[i] == start[i] && b[i] == end[i]);
        assert(low[i] == -4 && high[i] == 4);
    }
}

void CM_BoxTrace(trace_t *trace, const vec3_t a, const vec3_t b,
                 const vec3_t low, const vec3_t high,
                 const mnode_t *node, int mask, bool extended)
{
    check_query(a, b, low, high, mask, extended);
    assert(node == bsp.nodes);
    world_calls++;
    *trace = world_result;
}

void CM_TransformedBoxTrace(trace_t *trace, const vec3_t a, const vec3_t b,
                            const vec3_t low, const vec3_t high,
                            const mnode_t *node, int mask,
                            const vec3_t origin, const vec3_t angles, bool extended)
{
    check_query(a, b, low, high, mask, extended);
    assert(brush_calls < 2 && node == models[brush_calls].headnode);
    VectorCopy(origin, seen_origin[brush_calls]);
    VectorCopy(angles, seen_angles[brush_calls]);
    *trace = brush_results[brush_calls++];
}

/* CLIP_ENTITY_FUNCTION */
/* LERPED_TRACE_FUNCTION */

static void result(trace_t *trace, float fraction)
{
    memset(trace, 0, sizeof(*trace));
    trace->fraction = fraction;
    LerpVector(start, end, fraction, trace->endpos);
    trace->contents = CONTENTS_SOLID;
}

static void reset(bool extended)
{
    memset(&cl, 0, sizeof(cl));
    memset(entities, 0, sizeof(entities));
    memset(models, 0, sizeof(models));
    world_calls = brush_calls = 0;
    bsp.nodes = nodes;
    cl.bsp = &bsp;
    cl.csr.extended = extended;
    cl.lerpfrac = 0.5f;
    for (int i = 0; i < 2; i++) {
        models[i].headnode = &nodes[i + 1];
        entities[i].current.solid = PACKED_BSP;
        entities[i].current.modelindex = i + 1;
        cl.model_clip[i + 1] = &models[i];
        cl.solidEntities[i] = &entities[i];
        result(&brush_results[i], 1);
    }
    cl.numSolidEntities = 2;
    result(&world_result, 1);
}

static void sweep(trace_t *trace)
{
    CL_LerpedTrace(trace, start, end, mins, maxs, CONTENTS_SOLID);
    assert(world_calls == 1);
}

int main(void)
{
    trace_t trace;
    for (int extended = 0; extended <= 1; extended++) {
        reset(extended);
        sweep(&trace);
        assert(brush_calls == 2 && trace.fraction == 1);
        assert(trace.ent == (struct edict_s *)cl_entities);
        assert(VectorCompare(trace.endpos, end));

        reset(extended);
        result(&world_result, 0);
        world_result.allsolid = world_result.startsolid = true;
        sweep(&trace);
        assert(brush_calls == 0 && trace.fraction == 0);
        assert(trace.allsolid && trace.startsolid);
        assert(VectorCompare(trace.endpos, start));

        reset(extended);
        result(&world_result, 0.75f);
        result(&brush_results[0], 0.5f);
        result(&brush_results[1], 0.25f);
        brush_results[1].plane.dist = 123;
        sweep(&trace);
        assert(trace.fraction == 0.25f && trace.plane.dist == 123);
        assert(trace.ent == (struct edict_s *)&entities[1]);
        assert(VectorCompare(trace.endpos, brush_results[1].endpos));

        reset(extended);
        result(&world_result, 0.125f);
        result(&brush_results[0], 0.5f);
        sweep(&trace);
        assert(trace.fraction == 0.125f);
        assert(trace.ent == (struct edict_s *)cl_entities);
        assert(VectorCompare(trace.endpos, world_result.endpos));

        reset(extended);
        // Positions and angles passed to transformed collision must match the
        // interpolated bmodel, including the short route across yaw wrap.
        VectorSet(entities[0].prev.origin, 10, 20, 30);
        VectorSet(entities[0].current.origin, 30, 60, 90);
        VectorSet(entities[0].prev.angles, 0, 350, 0);
        VectorSet(entities[0].current.angles, 0, 10, 0);
        sweep(&trace);
        assert(seen_origin[0][0] == 20 && seen_origin[0][1] == 40);
        assert(seen_origin[0][2] == 60);
        assert(fabsf(sinf(DEG2RAD(seen_angles[0][YAW]))) < 0.0001f);
        assert(cosf(DEG2RAD(seen_angles[0][YAW])) > 0.999f);

        reset(extended);
        // Alias/player bounding boxes aren't camera bmodels. Missing clip
        // models must also be skipped rather than dereferenced.
        entities[0].current.solid = 1;
        cl.model_clip[entities[1].current.modelindex] = NULL;
        sweep(&trace);
        assert(brush_calls == 0 && trace.fraction == 1);

        reset(extended);
        // Merging flags must not lose an earlier startsolid, even when a
        // different brush supplies the nearest ordinary hit.
        world_result.startsolid = true;
        brush_results[0].startsolid = true;
        result(&brush_results[1], 0.25f);
        sweep(&trace);
        assert(trace.startsolid && !trace.allsolid && trace.fraction == 0.25f);

        reset(extended);
        result(&brush_results[0], 0);
        brush_results[0].startsolid = brush_results[0].allsolid = true;
        result(&brush_results[1], 0.25f);
        sweep(&trace);
        assert(trace.startsolid && trace.allsolid && trace.fraction == 0);
        assert(trace.ent == (struct edict_s *)&entities[0]);
        assert(VectorCompare(trace.endpos, start));
    }
    puts("Camera world/bmodel sweep aggregation tests passed.");
    return 0;
}
