/* Fault-sequence main using remote_pose_client_test.c's actual receiver/draw harness.
 * Deterministic arrival times, not a real socket/network test. GPL-2.0-or-later. */
static client_state_t saved_client;
static centity_t saved_entity;

static void assert_draw(bool split)
{
    entity_t ent = { 0 }, original;
    ent.model = 11; ent.frame = 42; ent.oldframe = 41;
    VectorSet(ent.angles, 10, 45, 5);
    VectorSet(ent.origin, 1, 2, 3);
    original = ent;
    draws = 0;
    assert(CL_AddRemoteBodyPreview(&ent, 2, MODELINDEX_PLAYER, 0) == split);
    assert(draws == (split ? 2 : 0));
    assert(!memcmp(&ent, &original, sizeof(ent)));
    if (split) {
        assert(rendered[0].model == 14 && rendered[1].model == 12);
        assert(rendered[1].angles[YAW] == 45); // Arrival faults must never replace aim.
        assert(isfinite(rendered[0].angles[YAW]));
    }
}

static void assert_ignored(unsigned tick, unsigned count)
{
    memcpy(&saved_client, &cl, sizeof(cl));
    batch(tick, 180, 99, count);
    receive();
    assert(readpos == length);
    assert(!memcmp(&saved_client, &cl, sizeof(cl))); // Includes received/TTL and bank.
}

static void assert_rejected(void)
{
    memcpy(&saved_client, &cl, sizeof(cl));
    saved_entity = cl_entities[2];
    if (!setjmp(failure)) {
        CL_ParseRemotePoses();
        assert(false);
    }
    assert(!memcmp(&saved_client, &cl, sizeof(cl)));
    assert(!memcmp(&saved_entity, &cl_entities[2], sizeof(saved_entity)));
}

int main(void)
{
    cl.poseFollow = true;
    cls.realtime = 1000;
    batch(10, 0, 1, 1); receive(); assert_draw(true);

    // Drop ticks 11 and 12 entirely. Continue existing interpolation, don't extrapolate.
    cls.realtime = 1300;
    assert_draw(true); assert(rendered[0].angles[YAW] == 0);
    // A duplicate with different fields and an old empty batch must not refresh or clear.
    assert_ignored(10, 1); assert_ignored(9, 0);
    cls.realtime = 1500; assert_draw(true); // Exact inclusive freshness boundary.
    cls.realtime = 1501; assert_draw(false);
    assert_ignored(10, 1); assert_draw(false); // Duplicate cannot keep stale poses alive.

    // Recovery after a long gap snaps instead of rotating from an expired sample.
    cls.realtime = 1800; batch(18, 90, 1, 1); receive();
    assert(cl.remotePoses[1].from_yaw == 90); assert_draw(true);
    cls.realtime = 1850; batch(19, 180, 1, 1); receive();
    assert(cl.remotePoses[1].from_yaw == 90);
    cls.realtime = 1900; assert_draw(true); assert(rendered[0].angles[YAW] == 135);
    // Early next arrival starts at the currently displayed yaw, not the previous target.
    batch(20, 270, 1, 1); receive(); assert(cl.remotePoses[1].from_yaw == 135);
    cls.realtime = 1950; assert_ignored(19, 1);
    assert_draw(true); assert(rendered[0].angles[YAW] == 202.5f);
    cls.realtime = 2100; assert_draw(true); assert(rendered[0].angles[YAW] == 270);

    // A complete clear batch immediately removes the pose. Late traffic can't resurrect it.
    batch(21, 0, 1, 0); receive(); assert_draw(false);
    assert_ignored(20, 1); assert_draw(false);
    batch(22, 0, 1, 1); receive(); assert_draw(true);
    assert(cl.remotePoses[1].from_yaw == 0);

    // Receipt clock rollover: elapsed remains a small unsigned duration.
    cls.realtime = UINT_MAX - 49u; batch(23, 90, 2, 1); receive();
    cls.realtime += 25u; batch(24, 180, 2, 1); receive();
    cls.realtime += 50u; assert_draw(true); assert(rendered[0].angles[YAW] == 135);
    cls.realtime += 450u; assert_draw(true); // 500ms since tick 24 across wrap.
    cls.realtime++; assert_draw(false);
    assert_ignored(23, 1); assert_draw(false);
    batch(25, 270, 2, 1); receive();
    assert(cl.remotePoses[1].from_yaw == 270); assert_draw(true);

    // Every proper prefix, including partial headers and partial final fields, must
    // fail before any live cache/entity state changes. Underflow reader returns -1.
    batch(26, 0, 2, 1);
    int full_length = length;
    for (int n = 0; n < full_length; n++) {
        readpos = 0; length = n; assert_rejected();
    }
    // Validate the whole packet before committing any first record.
    pose_wire_batch_t pair = { 0 };
    pair.tick = 26; pair.count = 2;
    pair.entries[0].number = 2; pair.entries[0].generation = 2;
    pair.entries[1].number = 3; pair.entries[1].generation = 3;
    length = PoseWire_Encode(bytes, &pair); assert(length);
    bytes[length - 1] = 0x80; readpos = 0; assert_rejected();
    length = PoseWire_Encode(bytes, &pair); assert(length);
    bytes[HEATHEN_POSE_HEADER + HEATHEN_POSE_RECORD] = 2; // Duplicate record number.
    readpos = 0; assert_rejected();
    length = PoseWire_Encode(bytes, &pair); assert(length);
    readpos = 0; receive();
    assert(cl.remotePoses[1].valid && cl.remotePoses[2].valid);
    batch(27, 0, 2, 1); receive();
    assert(cl.remotePoses[1].valid && !cl.remotePoses[2].valid);

    // An unsubscribed client still consumes valid bytes but does not mutate its cache.
    cl.poseFollow = false;
    assert_ignored(28, 1); assert_draw(false);
    return 0;
}
