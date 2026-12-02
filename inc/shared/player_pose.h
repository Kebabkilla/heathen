/* Shared visual pose planning math, GPL-2.0-or-later.
 * No movement, traces, damage or network state. Both modules use the same rules.
 */
#pragma once

#include "shared/shared.h"

static inline float PlayerPose_Turn(float body, float aim, bool moving, float seconds)
{
    float delta, step;

    delta = aim - body;
    delta -= 360.0f * floorf((delta + 180) / 360.0f);
    if (!moving) {
        if (fabsf(delta) <= 45)
            return body;
        delta -= copysignf(45, delta);
    }
    step = (moving ? 360 : 180) * seconds;
    delta = max(-step, min(step, delta));
    body += delta;
    return body - 360.0f * floorf(body / 360.0f);
}

// Hysteresis: retain a cardinal sector until 55 degrees from its center.
static inline float PlayerPose_LegTarget(float aim, float vx, float vy, int *bank)
{
    static const float centers[] = { 0, 180, 90, -90 };
    float movement = RAD2DEG(atan2f(vy, vx));
    float relative = movement - aim;
    float distance, target;

    relative -= 360.0f * floorf((relative + 180) / 360.0f);
    if (*bank < 0 || *bank > 3)
        *bank = 0;
    distance = relative - centers[*bank];
    distance -= 360.0f * floorf((distance + 180) / 360.0f);
    if (fabsf(distance) > 55) {
        if (fabsf(relative) <= 45)
            *bank = 0;
        else if (fabsf(relative) >= 135)
            *bank = 1;
        else
            *bank = relative > 0 ? 2 : 3;
    }
    target = relative - centers[*bank];
    target -= 360.0f * floorf((target + 180) / 360.0f);
    return aim + max(-45.0f, min(45.0f, target));
}

// Cosmetic full-body tumble about a tucked center. Rotate the aim-facing body
// around the horizontal axis perpendicular to travel (back/side/diagonal too).
// The camera, collision hull and authoritative origin are never rotated here.
static inline void PlayerPose_Roll(float aim, float travel, float phase, vec3_t angles, vec3_t offset)
{
    float a = DEG2RAD(aim), d = DEG2RAD(travel), t = phase * 2 * M_PIf;
    vec3_t axis = { -sinf(d), cosf(d), 0 };
    vec3_t basis[3] = { { cosf(a), sinf(a), 0 }, { sinf(a), -cosf(a), 0 }, { 0, 0, 1 } };
    vec3_t rotated[3];
    float c = cosf(t), s = sinf(t);

    for (int i = 0; i < 3; i++) {
        vec3_t cross;
        float dot = DotProduct(axis, basis[i]);
        CrossProduct(axis, basis[i], cross);
        for (int j = 0; j < 3; j++)
            rotated[i][j] = basis[i][j] * c + cross[j] * s + axis[j] * dot * (1 - c);
    }
    angles[PITCH] = RAD2DEG(asinf(Q_clipf(-rotated[0][2], -1, 1)));
    angles[YAW] = RAD2DEG(atan2f(rotated[0][1], rotated[0][0]));
    angles[ROLL] = RAD2DEG(atan2f(-rotated[1][2], rotated[2][2]));
    for (int j = 0; j < 3; j++)
        offset[j] = 10 * rotated[2][j];
    offset[2] -= 10;
}
