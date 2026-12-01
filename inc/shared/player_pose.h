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
