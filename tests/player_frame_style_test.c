/* Player pose style only; actual helper inserted by Python. GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>

static cvar_t style;
cvar_t *cl_player_stepframes = &style;

/* PLAYER_FRAME_STYLE_FUNCTION */

int main(void)
{
    static const unsigned frames[] = { 0, 40, 41, 45, 135, 154, 159, 177, 197 };
    static const float fractions[] = { 0, 0.25f, 0.5f, 1 };
    entity_t before, actual, expected;

    memset(&before, 0, sizeof(before));
    VectorSet(before.origin, 12.25f, -33.5f, 48);
    VectorSet(before.oldorigin, -10, 20, 46);
    VectorSet(before.angles, -15, 359.5f, 3);
    before.model = 7;
    before.skin = 9;
    before.flags = RF_TRANSLUCENT | RF_FRAMELERP;
    before.alpha = 0.75f;
    before.scale = 1.25f;
    before.skinnum = 3;
    before.rgba.u32 = U32_WHITE;

    for (int frame = 0; frame < q_countof(frames); frame++) {
        for (int fraction = 0; fraction < q_countof(fractions); fraction++) {
            before.frame = frames[frame];
            before.oldframe = (frames[frame] + 197) % 198;
            before.backlerp = fractions[fraction];
            memcpy(&actual, &before, sizeof(actual));
            memcpy(&expected, &before, sizeof(expected));
            style.integer = 0;
            CL_ApplyPlayerFrameStyle(&actual);
            assert(!memcmp(&actual, &expected, sizeof(actual)));

            memcpy(&actual, &before, sizeof(actual));
            memcpy(&expected, &before, sizeof(expected));
            style.integer = 1;
            expected.oldframe = expected.frame;
            CL_ApplyPlayerFrameStyle(&actual);
            // Every byte except oldframe must remain exactly unchanged. In
            // particular oldorigin/angles/backlerp must not become stepped.
            assert(!memcmp(&actual, &expected, sizeof(actual)));
            assert(before.oldframe != before.frame);
        }
    }
    puts("Player frame style preserves render transforms and blend factors.");
    return 0;
}
