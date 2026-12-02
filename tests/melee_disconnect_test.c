/* Actual disconnect + fixture cleanup, using melee_test.c's module harness.
 * GPL-2.0-or-later. */
static int logout_bytes, logout_multicasts, player_unlinks, announcements;
static void disconnect_byte(int value) {
    assert(frees==1); // Own dummy already removed before the departure effect.
    assert(value==(logout_bytes==0 ? svc_muzzleflash : MZ_LOGOUT));logout_bytes++;
}
static void disconnect_short(int value) { assert(value==1 && logout_bytes==1); }
static void disconnect_multicast(const vec3_t origin,multicast_t to) {
    assert(to==MULTICAST_PVS && logout_bytes==2);logout_multicasts++;
}
static void disconnect_unlink(edict_t *ent) {
    if(ent==&edicts[1])player_unlinks++;
    else unlinkentity(ent);
}
static void broadcast(int priority,const char *format,...) { announcements++; }
void G_ClearSwordPreview(edict_t *ent) { assert(ent==&edicts[1]); }
void G_ClearSwordEquipment(edict_t *ent) { assert(ent==&edicts[1]); }
void G_StopSwordPractice(edict_t *ent) { assert(ent==&edicts[1]); }
void G_ClearSentinels(edict_t *ent) { assert(ent==&edicts[1]); }
/* DISCONNECT */
int main(void)
{
    reset();gate.value=0;
    edicts[11].activator=&edicts[1];edicts[12].activator=&edicts[2];
    edicts[13].inuse=true;SP_misc_heathen_dummy(&edicts[13]); // Unowned/map fixture stays.
    clients[0].pers.connected=clients[1].pers.connected=true;
    clients[0].melee_attack.active=true;clients[0].pose_subscribed=true;clients[0].melee_next_reverse=true;
    gi.bprintf=broadcast;gi.WriteByte=disconnect_byte;gi.WriteShort=disconnect_short;
    gi.multicast=disconnect_multicast;gi.unlinkentity=disconnect_unlink;
    ClientDisconnect(&edicts[1]);
    assert(!clients[0].pers.connected && !clients[0].melee_attack.active && !clients[0].pose_subscribed);
    assert(!clients[0].melee_next_reverse);
    assert(!edicts[1].inuse && edicts[1].solid==SOLID_NOT);
    assert(frees==1 && !edicts[11].inuse && edicts[12].inuse && edicts[13].inuse);
    assert(clients[1].pers.connected && edicts[2].inuse);
    assert(!queries && !allocations && !prints);
    assert(logout_multicasts==1 && player_unlinks==1 && announcements==1);
    edicts[1].client=NULL;ClientDisconnect(&edicts[1]);assert(frees==1 && announcements==1);
    return 0;
}
