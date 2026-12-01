/* Heathen opt-in visual pose side-channel v1. GPL-2.0-or-later.
 * Private service ID, NOT a stock Q2PRO protocol extension. Never send without
 * an explicit updated-client capability request. No pointers/struct dumps.
 */
#pragma once
#include "shared/shared.h"

#define HEATHEN_POSE_SVC       27
#define HEATHEN_POSE_VERSION   1
#define HEATHEN_POSE_LIMIT     8
#define HEATHEN_POSE_HEADER    6
#define HEATHEN_POSE_RECORD    7
#define HEATHEN_POSE_BYTES     (HEATHEN_POSE_HEADER + HEATHEN_POSE_LIMIT * HEATHEN_POSE_RECORD)
#define HEATHEN_POSE_MOVING    4
#define HEATHEN_POSE_GROUND    8
#define HEATHEN_POSE_CROUCH    16
#define HEATHEN_POSE_TTL       500u

typedef struct {
    uint16_t number;
    uint16_t yaw;
    uint16_t generation;
    byte flags;  // bank bits 0..1, moving, ground, crouch; other bits forbidden
} pose_wire_entry_t;

typedef struct {
    uint32_t tick;
    unsigned count;
    pose_wire_entry_t entries[HEATHEN_POSE_LIMIT];
} pose_wire_batch_t;

static inline unsigned PoseWire_Encode(byte *out, const pose_wire_batch_t *batch)
{
    unsigned i, pos = HEATHEN_POSE_HEADER;
    if (!batch->tick || batch->count > HEATHEN_POSE_LIMIT)
        return 0;
    out[0] = HEATHEN_POSE_VERSION;
    for (i = 0; i < 4; i++) out[1 + i] = batch->tick >> (8 * i);
    out[5] = batch->count;
    for (i = 0; i < batch->count; i++) {
        const pose_wire_entry_t *entry = &batch->entries[i];
        if (!entry->number || entry->number > MAX_CLIENTS || (entry->flags & ~31))
            return 0;
        out[pos++] = entry->number; out[pos++] = entry->number >> 8;
        out[pos++] = entry->yaw; out[pos++] = entry->yaw >> 8;
        out[pos++] = entry->generation; out[pos++] = entry->generation >> 8;
        out[pos++] = entry->flags;
    }
    return pos;
}

// Reject malformed or duplicate entries before any live client state is changed.
static inline bool PoseWire_Decode(pose_wire_batch_t *out, const byte *in, unsigned length)
{
    unsigned i, j, pos = HEATHEN_POSE_HEADER;
    if (length < HEATHEN_POSE_HEADER || in[0] != HEATHEN_POSE_VERSION ||
        in[5] > HEATHEN_POSE_LIMIT || length != HEATHEN_POSE_HEADER + in[5] * HEATHEN_POSE_RECORD)
        return false;
    out->tick = (uint32_t)in[1] | (uint32_t)in[2] << 8 | (uint32_t)in[3] << 16 | (uint32_t)in[4] << 24;
    if (!out->tick)
        return false;
    out->count = in[5];
    for (i = 0; i < out->count; i++) {
        pose_wire_entry_t *entry = &out->entries[i];
        entry->number = in[pos] | in[pos + 1] << 8; pos += 2;
        entry->yaw = in[pos] | in[pos + 1] << 8; pos += 2;
        entry->generation = in[pos] | in[pos + 1] << 8; pos += 2;
        entry->flags = in[pos++];
        if (!entry->number || entry->number > MAX_CLIENTS || (entry->flags & ~31) ||
            ((entry->flags & HEATHEN_POSE_MOVING) && !(entry->flags & HEATHEN_POSE_GROUND)))
            return false;
        for (j = 0; j < i; j++)
            if (out->entries[j].number == entry->number)
                return false;
    }
    return true;
}

static inline float PoseWire_Yaw(float from, float to, unsigned elapsed)
{
    float yaw = LerpAngle(from, to, min(elapsed, 100u) * 0.01f);
    return yaw - 360.0f * floorf(yaw / 360.0f);
}
