/* Actual capability/publisher functions with mocked game imports. GPL-2.0-or-later. */
#include "../src/game/g_local.h"
#include <assert.h>

static edict_t edicts[4];
edict_t *g_edicts = edicts;
static gclient_t clients[3];
game_import_t gi;
game_locals_t game;
level_locals_t level;
static cvar_t enabled;
cvar_t *g_posebroadcast = &enabled;
static int argc_value = 2, prints, sends, written;
static const char *argument = "1";
static bool pvs_visible = true;
static byte bytes[HEATHEN_POSE_BYTES + 1];
static pose_wire_batch_t sent;

static int mock_argc(void) { return argc_value; }
static char *mock_argv(int i) { assert(i == 1); return (char *)argument; }
static void mock_print(edict_t *ent, int priority, const char *format, ...) {
    assert(ent == &edicts[1] && priority == PRINT_HIGH); prints++;
}
static void mock_byte(int value) {
    assert(written < sizeof(bytes)); bytes[written++] = value;
}
static qboolean mock_pvs(const vec3_t from, const vec3_t to) { return pvs_visible; }
static void mock_send(edict_t *ent, qboolean reliable) {
    assert(ent == &edicts[1] && !reliable);
    assert(written <= 63 && bytes[0] == HEATHEN_POSE_SVC);
    assert(PoseWire_Decode(&sent, bytes + 1, written - 1));
    sends++; written = 0;
}

/* POSE_CAP */
/* POSE_SEND */

int main(void) {
    game.maxclients = 3; level.framenum = 20;
    gi.argc = mock_argc; gi.argv = mock_argv; gi.cprintf = mock_print;
    gi.WriteByte = mock_byte; gi.unicast = mock_send; gi.inPVS = mock_pvs;
    for (int i = 0; i < 3; i++) {
        edicts[i + 1].inuse = true; edicts[i + 1].client = &clients[i];
        clients[i].pers.connected = true;
        clients[i].pose.valid = true; clients[i].pose.frame = 20;
        clients[i].pose.lower_yaw = i * 90;
        clients[i].pose.spawn_frame = 17;
        clients[i].pose.bank = 2; clients[i].pose.grounded = clients[i].pose.moving = true;
    }
    Cmd_PoseCap_f(&edicts[1]); assert(!clients[0].pose_subscribed && prints == 1);
    G_SendPlayerPoses(); assert(!sends && !written);
    enabled.value = 1;
    G_SendPlayerPoses(); assert(!sends); // No unsolicited new service to legacy clients.
    argument = "2"; Cmd_PoseCap_f(&edicts[1]); assert(!clients[0].pose_subscribed);
    argument = "1"; argc_value = 3; Cmd_PoseCap_f(&edicts[1]); assert(!clients[0].pose_subscribed);
    argc_value = 2; Cmd_PoseCap_f(&edicts[1]); assert(clients[0].pose_subscribed);
    G_SendPlayerPoses(); assert(sends == 1 && sent.tick == 20 && sent.count == 2);
    assert(sent.entries[0].number == 2 && sent.entries[1].number == 3);
    assert(sent.entries[0].yaw == ANGLE2SHORT(90) && sent.entries[0].generation == 17);
    assert(sent.entries[0].flags == (2 | HEATHEN_POSE_MOVING | HEATHEN_POSE_GROUND));
    pvs_visible = false; G_SendPlayerPoses(); assert(sent.count == 0); // Complete clear batch.
    pvs_visible = true; clients[1].pose.frame = 19; edicts[3].svflags = SVF_NOCLIENT;
    G_SendPlayerPoses(); assert(sent.count == 0);
    clients[1].pose.frame = 20; clients[1].pers.connected = false;
    G_SendPlayerPoses(); assert(sent.count == 0);
    clients[1].pers.connected = true; clients[1].pose.valid = false;
    G_SendPlayerPoses(); assert(sent.count == 0);
    int count = sends; level.intermission_framenum = 1;
    G_SendPlayerPoses(); assert(sends == count);
    level.intermission_framenum = 0; enabled.value = 0;
    G_SendPlayerPoses(); assert(sends == count);
    argument = "0"; Cmd_PoseCap_f(&edicts[1]); assert(!clients[0].pose_subscribed);
    return 0;
}
