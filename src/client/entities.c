/*
Copyright (C) 1997-2001 Id Software, Inc.

This program is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 2 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License along
with this program; if not, write to the Free Software Foundation, Inc.,
51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
*/
// cl_ents.c -- entity parsing and management

#include "client.h"

extern qhandle_t cl_mod_powerscreen;
extern qhandle_t cl_mod_laser;
extern qhandle_t cl_mod_dmspot;
extern qhandle_t cl_img_flare;
extern int r_numentities; // Read-only capacity check for optional melee cosmetics.

/*
=========================================================================

FRAME PARSING

=========================================================================
*/

// returns true if origin/angles update has been optimized out
static inline bool entity_is_optimized(const centity_state_t *state)
{
    return cls.serverProtocol == PROTOCOL_VERSION_Q2PRO
        && state->number == cl.frame.clientNum + 1
        && PM_LiveMovement(cl.frame.ps.pmove.pm_type);
}

static inline void
entity_update_new(centity_t *ent, const centity_state_t *state, const vec_t *origin)
{
    ent->melee_samples = 0;
    ent->melee_flash_until = 0;
    ent->trailcount = 1024;     // for diminishing rocket / grenade trails
    ent->flashlightfrac = 1.0f;

    // duplicate the current state so lerping doesn't hurt anything
    ent->prev = *state;
#if USE_FPS
    ent->prev_frame = state->frame;
    ent->event_frame = cl.frame.number;
#endif

    if (state->event == EV_PLAYER_TELEPORT ||
        state->event == EV_OTHER_TELEPORT ||
        (state->renderfx & RF_BEAM)) {
        // no lerping if teleported
        VectorCopy(origin, ent->lerp_origin);
        return;
    }

    // old_origin is valid for new entities,
    // so use it as starting point for interpolating between
    VectorCopy(state->old_origin, ent->prev.origin);
    VectorCopy(state->old_origin, ent->lerp_origin);
}

static inline void
entity_update_old(centity_t *ent, const centity_state_t *state, const vec_t *origin)
{
    int event = state->event;

#if USE_FPS
    // check for new event
    if (state->event != ent->current.event)
        ent->event_frame = cl.frame.number; // new
    else if (cl.frame.number - ent->event_frame >= cl.frametime.div)
        ent->event_frame = cl.frame.number; // refreshed
    else
        event = 0; // duplicated
#endif

    if (state->modelindex != ent->current.modelindex
        || state->modelindex2 != ent->current.modelindex2
        || state->modelindex3 != ent->current.modelindex3
        || state->modelindex4 != ent->current.modelindex4
        || event == EV_PLAYER_TELEPORT
        || event == EV_OTHER_TELEPORT
        || fabsf(origin[0] - ent->current.origin[0]) > 512
        || fabsf(origin[1] - ent->current.origin[1]) > 512
        || fabsf(origin[2] - ent->current.origin[2]) > 512
        || cl_nolerp->integer == 1) {
        // some data changes will force no lerping
        ent->melee_samples = 0;
        ent->melee_flash_until = 0;
        ent->trailcount = 1024;     // for diminishing rocket / grenade trails
        ent->flashlightfrac = 1.0f;

        // duplicate the current state so lerping doesn't hurt anything
        ent->prev = *state;
#if USE_FPS
        ent->prev_frame = state->frame;
#endif
        // no lerping if teleported or morphed
        VectorCopy(origin, ent->lerp_origin);
        return;
    }

#if USE_FPS
    // start alias model animation
    if (state->frame != ent->current.frame) {
        ent->prev_frame = ent->current.frame;
        ent->anim_start = cl.servertime - cl.frametime.time;
    }
#endif

    // shuffle the last state to previous
    ent->prev = ent->current;
}

static inline bool entity_is_new(const centity_t *ent)
{
    if (!cl.oldframe.valid)
        return true;    // last received frame was invalid

    if (ent->serverframe != cl.oldframe.number)
        return true;    // wasn't in last received frame

    if (cl_nolerp->integer == 2)
        return true;    // developer option, always new

    if (cl_nolerp->integer == 3)
        return false;   // developer option, lerp from last received frame

    if (cl.oldframe.number != cl.frame.number - 1)
        return true;    // previous server frame was dropped

    return false;
}

static void parse_entity_update(const centity_state_t *state)
{
    centity_t *ent = &cl_entities[state->number];
    const vec_t *origin;
    vec3_t origin_v;

    // if entity is solid, decode mins/maxs and add to the list
    if (state->solid && state->number != cl.frame.clientNum + 1
        && cl.numSolidEntities < MAX_PACKET_ENTITIES)
        cl.solidEntities[cl.numSolidEntities++] = ent;

    if (state->solid && state->solid != PACKED_BSP) {
        // encoded bbox
        if (cl.csr.extended)
            MSG_UnpackSolid32_Ver2(state->solid, ent->mins, ent->maxs);
        else if (cl.esFlags & MSG_ES_LONGSOLID)
            MSG_UnpackSolid32_Ver1(state->solid, ent->mins, ent->maxs);
        else
            MSG_UnpackSolid16(state->solid, ent->mins, ent->maxs);
        ent->radius = Distance(ent->maxs, ent->mins) * 0.5f;
    } else {
        VectorClear(ent->mins);
        VectorClear(ent->maxs);
        ent->radius = 0;
    }

    // work around Q2PRO server bandwidth optimization
    if (entity_is_optimized(state)) {
        VectorScale(cl.frame.ps.pmove.origin, 0.125f, origin_v);
        origin = origin_v;
    } else {
        origin = state->origin;
    }

    if (entity_is_new(ent)) {
        // wasn't in last update, so initialize some things
        entity_update_new(ent, state, origin);
    } else {
        entity_update_old(ent, state, origin);
    }

    ent->serverframe = cl.frame.number;
    ent->current = *state;

    // work around Q2PRO server bandwidth optimization
    if (entity_is_optimized(state)) {
        Com_PlayerToEntityState(&cl.frame.ps, &ent->current.s);
    }
}

// an entity has just been parsed that has an event value
static void parse_entity_event(int number)
{
    centity_t *cent = &cl_entities[number];

    if (CL_FRAMESYNC) {
        // EF_TELEPORTER acts like an event, but is not cleared each frame
        if (cent->current.effects & EF_TELEPORTER)
            CL_TeleporterParticles(cent->current.origin);

        if (cent->current.morefx & EFX_TELEPORTER2)
            CL_TeleporterParticles2(cent->current.origin);

        if (cent->current.morefx & EFX_BARREL_EXPLODING)
            CL_BarrelExplodingParticles(cent->current.origin);
    }

#if USE_FPS
    if (cent->event_frame != cl.frame.number)
        return;
#endif

    switch (cent->current.event) {
    case EV_HEATHEN_MELEE_HIT:
        if (!strcmp(cl.gamedir, "mygame"))
            cent->melee_flash_until = (int64_t)cl.time + 150;
        break;
    case EV_ITEM_RESPAWN:
        S_StartSound(NULL, number, CHAN_WEAPON, S_RegisterSound("items/respawn1.wav"), 1, ATTN_IDLE, 0);
        CL_ItemRespawnParticles(cent->current.origin);
        break;
    case EV_PLAYER_TELEPORT:
        S_StartSound(NULL, number, CHAN_WEAPON, S_RegisterSound("misc/tele1.wav"), 1, ATTN_IDLE, 0);
        CL_TeleportParticles(cent->current.origin);
        break;
    case EV_FOOTSTEP:
        if (cl_footsteps->integer)
            CL_PlayFootstepSfx(-1, number, 1.0f, ATTN_NORM);
        break;
    case EV_OTHER_FOOTSTEP:
        if (cl.csr.extended && cl_footsteps->integer)
            CL_PlayFootstepSfx(-1, number, 0.5f, ATTN_IDLE);
        break;
    case EV_LADDER_STEP:
        if (cl.csr.extended && cl_footsteps->integer)
            CL_PlayFootstepSfx(FOOTSTEP_ID_LADDER, number, 0.5f, ATTN_IDLE);
        break;
    case EV_FALLSHORT:
        S_StartSound(NULL, number, CHAN_AUTO, S_RegisterSound("player/land1.wav"), 1, ATTN_NORM, 0);
        break;
    case EV_FALL:
        S_StartSound(NULL, number, CHAN_AUTO, S_RegisterSound("*fall2.wav"), 1, ATTN_NORM, 0);
        break;
    case EV_FALLFAR:
        S_StartSound(NULL, number, CHAN_AUTO, S_RegisterSound("*fall1.wav"), 1, ATTN_NORM, 0);
        break;
    }
}

static void set_active_state(void)
{
    cls.state = ca_active;

    // Launcher opt-in, gated to the Heathen game and its class acknowledgement.
    // Never negotiate a private channel on an arbitrary server or during demos.
    if (!cls.demo.playback && !strcmp(cl.gamedir, "mygame") && Cvar_VariableInteger("cl_heathen_defaults") &&
        cl.frame.ps.stats[STAT_HEATHEN_CHARACTER] >= HEATHEN_CLASS_BASE + 1 &&
        cl.frame.ps.stats[STAT_HEATHEN_CHARACTER] <= HEATHEN_CLASS_BASE + 3) {
        cl.poseFollow = true;
        CL_ClientCommand("posecap 1");
    }

    cl.serverdelta = Q_align_down(cl.frame.number, CL_FRAMEDIV);
    cl.time = cl.servertime = 0; // set time, needed for demos
#if USE_FPS
    cl.keytime = cl.keyservertime = 0;
    cl.keyframe = cl.frame; // initialize keyframe to make sure it's valid
#endif

    // initialize oldframe so lerping doesn't hurt anything
    cl.oldframe.valid = false;
    cl.oldframe.ps = cl.frame.ps;
#if USE_FPS
    cl.oldkeyframe.valid = false;
    cl.oldkeyframe.ps = cl.keyframe.ps;
#endif

    cl.frameflags = 0;
    cl.initialSeq = cls.netchan.outgoing_sequence;

    if (cls.demo.playback) {
        // init some demo things
        CL_FirstDemoFrame();
    } else {
        // set initial cl.predicted_origin and cl.predicted_angles
        VectorScale(cl.frame.ps.pmove.origin, 0.125f, cl.predicted_origin);
        VectorScale(cl.frame.ps.pmove.velocity, 0.125f, cl.predicted_velocity);
        if (PM_LiveMovement(cl.frame.ps.pmove.pm_type) &&
            cls.serverProtocol > PROTOCOL_VERSION_DEFAULT) {
            // enhanced servers don't send viewangles
            CL_PredictAngles();
        } else {
            // just use what server provided
            VectorCopy(cl.frame.ps.viewangles, cl.predicted_angles);
        }
    }

    SCR_EndLoadingPlaque();     // get rid of loading plaque
    SCR_LagClear();
    Con_Close(false);           // get rid of connection screen

    CL_CheckForPause();

    CL_UpdateFrameTimes();

    IN_Activate();

    if (!cls.demo.playback) {
        EXEC_TRIGGER(cl_beginmapcmd);
        Cmd_ExecTrigger("#cl_enterlevel");
    }
}

static void
check_player_lerp(server_frame_t *oldframe, server_frame_t *frame, int framediv)
{
    player_state_t *ps, *ops;
    const centity_t *ent;
    int oldnum;

    // find states to interpolate between
    ps = &frame->ps;
    ops = &oldframe->ps;

    // no lerping if previous frame was dropped or invalid
    if (!oldframe->valid)
        goto dup;

    oldnum = frame->number - framediv;
    if (oldframe->number != oldnum)
        goto dup;

    // no lerping if player entity was teleported (origin check)
    if (abs(ops->pmove.origin[0] - ps->pmove.origin[0]) > 256 * 8 ||
        abs(ops->pmove.origin[1] - ps->pmove.origin[1]) > 256 * 8 ||
        abs(ops->pmove.origin[2] - ps->pmove.origin[2]) > 256 * 8) {
        goto dup;
    }

    // no lerping if player entity was teleported (event check)
    ent = &cl_entities[frame->clientNum + 1];
    if (ent->serverframe > oldnum &&
        ent->serverframe <= frame->number &&
#if USE_FPS
        ent->event_frame > oldnum &&
        ent->event_frame <= frame->number &&
#endif
        (ent->current.event == EV_PLAYER_TELEPORT
         || ent->current.event == EV_OTHER_TELEPORT)) {
        goto dup;
    }

    // no lerping if teleport bit was flipped
    if (!cl.csr.extended && (ops->pmove.pm_flags ^ ps->pmove.pm_flags) & PMF_TELEPORT_BIT)
        goto dup;

    if (cl.csr.extended && (ops->rdflags ^ ps->rdflags) & RDF_TELEPORT_BIT)
        goto dup;

    // no lerping if POV number changed
    if (oldframe->clientNum != frame->clientNum)
        goto dup;

    // developer option
    if (cl_nolerp->integer == 1)
        goto dup;

    return;

dup:
    // duplicate the current state so lerping doesn't hurt anything
    *ops = *ps;
}

/*
==================
CL_DeltaFrame

A valid frame has been parsed.
==================
*/
void CL_DeltaFrame(void)
{
    centity_t           *ent;
    int                 i, j;
    int                 framenum;
    int                 prevstate = cls.state;

    // getting a valid frame message ends the connection process
    if (cls.state == ca_precached)
        set_active_state();

    // set server time
    framenum = cl.frame.number - cl.serverdelta;

    if (framenum < 0)
        Com_Error(ERR_DROP, "%s: server time went backwards", __func__);

    if (framenum > INT_MAX / CL_FRAMETIME)
        Com_Error(ERR_DROP, "%s: server time overflowed", __func__);

    cl.servertime = framenum * CL_FRAMETIME;
#if USE_FPS
    cl.keyservertime = (framenum / cl.frametime.div) * BASE_FRAMETIME;
#endif

    // rebuild the list of solid entities for this frame
    cl.numSolidEntities = 0;

    // initialize position of the player's own entity from playerstate.
    // this is needed in situations when player entity is invisible, but
    // server sends an effect referencing it's origin (such as MZ_LOGIN, etc)
    ent = &cl_entities[cl.frame.clientNum + 1];
    Com_PlayerToEntityState(&cl.frame.ps, &ent->current.s);

    // set current and prev, unpack solid, etc
    for (i = 0; i < cl.frame.numEntities; i++) {
        j = (cl.frame.firstEntity + i) & PARSE_ENTITIES_MASK;
        parse_entity_update(&cl.entityStates[j]);
    }

    // fire events. due to footstep tracing this must be after updating entities.
    for (i = 0; i < cl.frame.numEntities; i++) {
        j = (cl.frame.firstEntity + i) & PARSE_ENTITIES_MASK;
        parse_entity_event(cl.entityStates[j].number);
    }

    if (cls.demo.recording && !cls.demo.paused && !cls.demo.seeking && CL_FRAMESYNC) {
        CL_EmitDemoFrame();
    }

    if (prevstate == ca_precached)
        CL_GTV_Resume();
    else
        CL_GTV_EmitFrame();

    if (cls.demo.playback) {
        // this delta has nothing to do with local viewangles,
        // clear it to avoid interfering with demo freelook hack
        VectorClear(cl.frame.ps.pmove.delta_angles);
    }

    if (cl.oldframe.ps.pmove.pm_type != cl.frame.ps.pmove.pm_type) {
        IN_Activate();
    }

    check_player_lerp(&cl.oldframe, &cl.frame, 1);

#if USE_FPS
    if (CL_FRAMESYNC)
        check_player_lerp(&cl.oldkeyframe, &cl.keyframe, cl.frametime.div);
#endif

    CL_CheckPredictionError();

    SCR_SetCrosshairColor();
}

#if USE_DEBUG
// for debugging problems when out-of-date entity origin is referenced
void CL_CheckEntityPresent(int entnum, const char *what)
{
    const centity_t *e;

    if (entnum == cl.frame.clientNum + 1) {
        return; // player entity = current
    }

    e = &cl_entities[entnum];
    if (e->serverframe == cl.frame.number) {
        return; // current
    }

    if (e->serverframe) {
        Com_LPrintf(PRINT_DEVELOPER,
                    "SERVER BUG: %s on entity %d last seen %d frames ago\n",
                    what, entnum, cl.frame.number - e->serverframe);
    } else {
        Com_LPrintf(PRINT_DEVELOPER,
                    "SERVER BUG: %s on entity %d never seen before\n",
                    what, entnum);
    }
}
#endif


/*
==========================================================================

INTERPOLATE BETWEEN FRAMES TO GET RENDERING PARAMS

==========================================================================
*/

static float lerp_entity_alpha(const centity_t *ent)
{
    float prev = ent->prev.alpha;
    float curr = ent->current.alpha;

    // no lerping from/to default alpha
    if (prev && curr)
        return prev + cl.lerpfrac * (curr - prev);

    return curr ? curr : 1.0f;
}

// Step player mesh poses without touching position/angle interpolation or
// prediction. Keep backlerp intact: it can also participate in origin lerping.
static void CL_ApplyPlayerFrameStyle(entity_t *ent)
{
    if (cl_player_stepframes->integer || (PlayerRollFrame(ent->oldframe) && !PlayerRollFrame(ent->frame)))
        ent->oldframe = ent->frame;
}

// Reserved entity-frame tag selects a procedural tumble of the original
// crouched placeholder, not an out-of-range MD2 frame or a new collision hull.
static bool CL_ApplyRogueRoll(entity_t *ent, const centity_state_t *state)
{
    vec3_t offset;
    float phase;

    if (strcmp(cl.gamedir, "mygame") || state->modelindex != MODELINDEX_PLAYER || !PlayerRollFrame(state->frame))
        return false;
    phase = (state->frame - HEATHEN_ROLL_FRAME + .5f) / HEATHEN_ROLL_FRAMES;
    PlayerPose_Roll(state->angles[YAW], state->angles[ROLL], phase, ent->angles, offset);
    VectorAdd(ent->origin, offset, ent->origin);
    VectorAdd(ent->oldorigin, offset, ent->oldorigin);
    ent->frame = ent->oldframe = 135;
    return true;
}

// Soft idle cone: small aim changes leave the mesh facing still. Outside
// the cone it catches up at a bounded speed; moving aligns the mesh to aim.
static float CL_BodyTurnStep(float body, float aim, bool moving, float seconds)
{
    return PlayerPose_Turn(body, aim, moving, seconds);
}

static float CL_LegMotionTarget(float aim, float vx, float vy, int *bank)
{
    return PlayerPose_LegTarget(aim, vx, vy, bank);
}

static void CL_UpdateBodyTurnPreview(void)
{
    vec3_t offset;
    float aim, target, vx, vy;
    int elapsed;
    bool reset;

    cl.legMotionActive = false;
    if (!cl_bodyturnpreview->integer || !cl.frame.valid || !cl.bsp ||
        !cl.thirdPersonView || cls.demo.playback ||
        !PM_PlayerMovement(cl.frame.ps.pmove.pm_type) || cl.frame.ps.stats[STAT_HEALTH] <= 0) {
        cl.bodyTurnValid = false;
        return;
    }
    aim = cl.playerEntityAngles[YAW];
    if (!isfinite(aim)) {
        cl.bodyTurnValid = false;
        return;
    }
    // No wall-clock advancement on paused/repeated views. Rewind/gaps/POV
    // changes and teleport discontinuities start aligned rather than dragging.
    elapsed = cl.time - cl.bodyTurnTime;
    VectorSubtract(cl.playerEntityOrigin, cl.bodyTurnOrigin, offset);
    reset = !cl.bodyTurnValid || !cl.oldframe.valid || elapsed < 0 || elapsed > 250 ||
            cl.bodyTurnClientNum != cl.frame.clientNum || VectorLengthSquared(offset) > 128 * 128 ||
            ((cl.oldframe.ps.pmove.pm_flags ^ cl.frame.ps.pmove.pm_flags) & PMF_TELEPORT_BIT) ||
            ((cl.oldframe.ps.rdflags ^ cl.frame.ps.rdflags) & RDF_TELEPORT_BIT);
    if (reset)
        cl.legMotionBank = 0;
    vx = cl.frame.ps.pmove.velocity[0] * 0.125f;
    vy = cl.frame.ps.pmove.velocity[1] * 0.125f;
    target = aim;
    if (cl_legmotionpreview->integer && cl_splitbodypreview->integer &&
        (cl.frame.ps.pmove.pm_flags & PMF_ON_GROUND) && vx * vx + vy * vy >= 25) {
        target = CL_LegMotionTarget(aim, vx, vy, &cl.legMotionBank);
        cl.legMotionActive = true;
    } else {
        cl.legMotionBank = 0;
    }
    if (reset) {
        cl.bodyTurnYaw = aim - 360.0f * floorf(aim / 360.0f);
    } else {
        // Explicit snapshot velocity, matching the orientation diagnostic.
        cl.bodyTurnYaw = CL_BodyTurnStep(cl.bodyTurnYaw, target,
                                         vx * vx + vy * vy >= 25,
                                         min(elapsed, 100) * 0.001f);
    }
    cl.bodyTurnValid = true;
    cl.bodyTurnTime = cl.time;
    cl.bodyTurnClientNum = cl.frame.clientNum;
    VectorCopy(cl.playerEntityOrigin, cl.bodyTurnOrigin);
}

// Only remap locomotion slots. Idle, attack, pain and death remain unchanged.
static void CL_ApplyLegMotionFrames(entity_t *part, int bank, bool moving)
{
    int first;

    if (part->frame >= 40 && part->frame <= 45)
        first = 40;
    else if (part->frame >= 154 && part->frame <= 159)
        first = 154;
    else
        return;
    if (!moving) {
        part->frame = part->oldframe = first == 40 ? 0 : 135;
        return;
    }
    if (part->oldframe < first || part->oldframe > first + 5)
        part->oldframe = part->frame;
    part->frame += bank * 198;
    part->oldframe += bank * 198;
}

static void CL_CacheSwordOwner(const entity_t *draw, int number)
{
    if (number < 1 || number > MAX_CLIENTS)
        return;
    cl.swordOwnerDraw[number - 1] = *draw;
    cl.swordOwnerDrawValid[number - 1] = true;
}

// Right arm (box 4) follows the original generated walking_pose stride.
// Use the rendered frame/backlerp, so stepped and interpolated bodies retain
// exactly the same hand attachment instead of a second animation clock.
static float CL_SwordHandX(int frame)
{
    static const int standing[] = { 0, -1, -2, 0, 1, 2 };
    static const int crouched[] = { 0, -1, -1, 0, 1, 1 };

    if (frame >= 40 && frame <= 45)
        return 5 + standing[frame - 40];
    if (frame >= 154 && frame <= 159)
        return 5 + crouched[frame - 154];
    return 5;
}

// Development-only replacement of a local default body. Copy the completed
// render entity so alpha, frame stepping, interpolation and origin stay intact.
// No server entity, hitbox, player aim or caller transform is modified.
static bool CL_AddSplitBodyPreview(const entity_t *ent, int number, int modelindex, unsigned effects)
{
    entity_t part;

    if (!cl_splitbodypreview->integer || !cl.bodyTurnValid ||
        !cl.thirdPersonView || number != cl.frame.clientNum + 1 ||
        modelindex != MODELINDEX_PLAYER || effects ||
        (ent->flags & (RF_BEAM | RF_USE_DISGUISE | RF_SHELL_MASK)))
        return false;

    if (!cl.splitBodyRegistered) {
        cl.splitBodyRegistered = true;
        cl.splitBodyBase = R_RegisterModel("players/male/tris.md2");
        cl.splitBodyUpper = R_RegisterModel("players/heathen_preview/upper.md2");
        cl.splitBodyLower = R_RegisterModel("players/heathen_preview/lower.md2");
    }
    if (!cl.splitBodyBase || ent->model != cl.splitBodyBase ||
        !cl.splitBodyUpper || !cl.splitBodyLower ||
        ent->frame < 0 || ent->frame >= 198 || ent->oldframe < 0 || ent->oldframe >= 198)
        return false;

    part = *ent;
    // Legs remain upright; the upper body follows the normal scaled aim pitch.
    part.angles[PITCH] = part.angles[ROLL] = 0;
    part.model = cl.splitBodyLower;
    part.angles[YAW] = cl.bodyTurnYaw;
    if (cl_legmotionpreview->integer) {
        if (!cl.legMotionRegistered) {
            cl.legMotionRegistered = true;
            cl.splitBodyDirectional = R_RegisterModel("players/heathen_preview/legs4.md2");
        }
        if (cl.splitBodyDirectional) {
            part.model = cl.splitBodyDirectional;
            CL_ApplyLegMotionFrames(&part, cl.legMotionBank, cl.legMotionActive);
        }
    }
    V_AddEntity(&part);
    part = *ent;  // Upper frames must never inherit a lower-body bank offset.
    part.angles[ROLL] = 0;
    part.model = cl.splitBodyUpper;
    part.angles[YAW] = cl.playerEntityAngles[YAW];
    CL_CacheSwordOwner(&part, number);
    V_AddEntity(&part);
    return true;
}

// Observer-only split draw. Never extrapolate remote movement or replace aim.
static bool CL_AddRemoteBodyPreview(const entity_t *ent, int number, int modelindex, unsigned effects)
{
    const remote_pose_t *pose;
    entity_t part;
    unsigned elapsed;

    if (!cl.poseFollow || cls.demo.playback || number < 1 || number > MAX_CLIENTS ||
        number == cl.frame.clientNum + 1 || modelindex != MODELINDEX_PLAYER || effects ||
        (ent->flags & (RF_BEAM | RF_USE_DISGUISE | RF_SHELL_MASK)) ||
        ent->frame < 0 || ent->frame >= 173 || ent->oldframe < 0 || ent->oldframe >= 173)
        return false;
    if (cl_entities[number].current.event == EV_PLAYER_TELEPORT ||
        cl_entities[number].current.event == EV_OTHER_TELEPORT)
        return false; // Do not blend an old leg pose across an entity teleport.
    pose = &cl.remotePoses[number - 1];
    elapsed = cls.realtime - pose->received;
    if (!pose->valid || elapsed > HEATHEN_POSE_TTL)
        return false;
    if (!cl.splitBodyRegistered) {
        cl.splitBodyRegistered = true;
        cl.splitBodyBase = R_RegisterModel("players/male/tris.md2");
        cl.splitBodyUpper = R_RegisterModel("players/heathen_preview/upper.md2");
        cl.splitBodyLower = R_RegisterModel("players/heathen_preview/lower.md2");
    }
    if (!cl.legMotionRegistered) {
        cl.legMotionRegistered = true;
        cl.splitBodyDirectional = R_RegisterModel("players/heathen_preview/legs4.md2");
    }
    if (!cl.splitBodyBase || ent->model != cl.splitBodyBase ||
        !cl.splitBodyUpper || !cl.splitBodyDirectional)
        return false;
    part = *ent;
    part.angles[PITCH] = part.angles[ROLL] = 0;
    part.model = cl.splitBodyDirectional;
    part.angles[YAW] = PoseWire_Yaw(pose->from_yaw, pose->yaw, elapsed);
    CL_ApplyLegMotionFrames(&part, pose->flags & 3, (pose->flags & HEATHEN_POSE_MOVING) != 0);
    V_AddEntity(&part);
    part = *ent;
    part.angles[ROLL] = 0;
    part.model = cl.splitBodyUpper;
    // Interpolated entity yaw is still server aim, not lower-body facing.
    CL_CacheSwordOwner(&part, number);
    V_AddEntity(&part);
    return true;
}

/*
===============
CL_AddPacketEntities

===============
*/
// Fixed sword slot uses skinnum as an owner tag; ordinary previews use 0.
// Rebuild the cosmetic grip from the exact upper-body draw, never from an
// independently interpolated child origin. Damage remains entirely server-side.
static int CL_SetupHeldSword(entity_t *draw, const centity_state_t *state)
{
    const centity_t *owner;
    const entity_t *pose;
    vec3_t angles, forward, right, up;
    float hand_x, hand_z, old_z;
    bool was_active = false;
    bool shield;
    int number = state->skinnum;

    if (number < 1 || number > MAX_CLIENTS || state->modelindex <= 0 ||
        state->modelindex >= cl.csr.max_models ||
        (Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_sword/model.md2") &&
         Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_axe/model.md2") &&
         Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_shield/model.md2")))
        return 0;
    owner = &cl_entities[number];
    if (owner->serverframe != cl.frame.number || owner->current.modelindex != MODELINDEX_PLAYER ||
        !cl.swordOwnerDrawValid[number - 1])
        return -1;
    if (number == cl.frame.clientNum + 1 && !cl.thirdPersonView)
        return -1;
    if (!strcmp(cl.gamedir, "mygame") && PlayerRollFrame(owner->current.frame))
        return -1; // Stow the blade while tumbling; never a detached floating sword.
    shield = !Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_shield/model.md2");
    pose = &cl.swordOwnerDraw[number - 1];
    VectorCopy(pose->angles, angles);
    AngleVectors(angles, forward, right, up);
    if (shield) {
        float z = pose->frame >= 135 && pose->frame <= 177 ? -10 : 0;
        float old = pose->oldframe >= 135 && pose->oldframe <= 177 ? -10 : 0;
        VectorMA(pose->origin, state->frame == 3 ? 23 : state->frame == 2 ? 15 : 3, forward, draw->origin);
        VectorMA(draw->origin, state->frame ? -7 : -15, right, draw->origin);
        VectorMA(draw->origin, z * (1 - pose->backlerp) + old * pose->backlerp, up, draw->origin);
        VectorCopy(draw->origin, draw->oldorigin);
        VectorCopy(angles, draw->angles);
        draw->skinnum = draw->frame = draw->oldframe = 0;
        return number;
    }
    hand_x = CL_SwordHandX(pose->frame) * (1 - pose->backlerp) +
             CL_SwordHandX(pose->oldframe) * pose->backlerp;
    hand_z = pose->frame >= 135 && pose->frame <= 177 ? -16 : -8;
    old_z = pose->oldframe >= 135 && pose->oldframe <= 177 ? -16 : -8;
    hand_z = hand_z * (1 - pose->backlerp) + old_z * pose->backlerp;
    VectorMA(pose->origin, hand_x, forward, draw->origin);
    VectorMA(draw->origin, 13, right, draw->origin);
    VectorMA(draw->origin, hand_z, up, draw->origin);
    VectorCopy(draw->origin, draw->oldorigin);
    if (state->number > 0 && state->number < MAX_EDICTS)
        was_active = cl_entities[state->number].prev.frame == 1;
    if (state->frame != 1 && !was_active) {
        VectorCopy(angles, draw->angles);
        if (state->frame == 2) {
            draw->angles[PITCH] += 35;
            draw->angles[ROLL] = -40;
        }
    }
    // Frames 1/2 tag active stroke/guard, not MD2 animation indices.
    // Active blade angles still come from the committed server visual stroke.
    draw->skinnum = 0;
    draw->frame = draw->oldframe = 0;
    return number;
}

// A short blade-following afterimage, never a damage trace or hit claim. Uses
// the final hand-attached draw transform and actual fixed-slot model bounds.
static void CL_AddMeleeSwoosh(const entity_t *draw, const centity_state_t *state,
                             centity_t *cent, int owner, float alpha, int *budget)
{
    vec3_t mins, maxs, up, tip, mid;
    float scale = draw->scale > 0 ? draw->scale : 1;
    int count = cent->melee_samples;

    if (owner <= 0 || owner > MAX_CLIENTS || !isfinite(alpha) || alpha <= 0 ||
        strcmp(cl.gamedir, "mygame") || state->frame != 1 ||
        state->modelindex <= 0 || state->modelindex >= cl.csr.max_models ||
        (Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_sword/model.md2") &&
         Q_strcasecmp(cl.configstrings[cl.csr.models + state->modelindex], "models/heathen_axe/model.md2")) ||
        !R_ModelBounds(draw->model, mins, maxs) || !isfinite(maxs[2]) ||
        maxs[2] < 8 || maxs[2] > 96 || !isfinite(scale) || scale > 4) {
        cent->melee_samples = 0;
        return;
    }
    AngleVectors(draw->angles, NULL, NULL, up);
    VectorMA(draw->origin, maxs[2] * scale * .95f, up, tip);
    VectorMA(draw->origin, maxs[2] * scale * .45f, up, mid);
    for (int i = 0; i < 3; i++) {
        if (!isfinite(tip[i]) || !isfinite(mid[i])) {
            cent->melee_samples = 0;
            return;
        }
    }
    if (count && ((int64_t)cl.time - cent->melee_times[0] < 0 ||
                  (int64_t)cl.time - cent->melee_times[0] > 100 ||
                  DistanceSquared(tip, cent->melee_tips[0]) > 48 * 48))
        count = 0;
    // Decimate independently of render FPS. Never append twice for one time.
    if (!count || (int64_t)cl.time - cent->melee_times[0] >= 12) {
        count = min(count + 1, q_countof(cent->melee_times));
        for (int i = count - 1; i > 0; i--) {
            VectorCopy(cent->melee_tips[i - 1], cent->melee_tips[i]);
            VectorCopy(cent->melee_mids[i - 1], cent->melee_mids[i]);
            cent->melee_times[i] = cent->melee_times[i - 1];
        }
        VectorCopy(tip, cent->melee_tips[0]);
        VectorCopy(mid, cent->melee_mids[0]);
        cent->melee_times[0] = cl.time;
    }
    cent->melee_samples = count;
    for (int i = 1; i < count && *budget >= 2; i++) {
        int64_t age = (int64_t)cl.time - cent->melee_times[i];
        entity_t beam = { 0 };

        if (age < 0 || age >= 90)
            break;
        if (DistanceSquared(cent->melee_tips[i - 1], cent->melee_tips[i]) < .01f)
            continue;
        // Leave ample room for actual models and other effects under load.
        if (r_numentities >= MAX_ENTITIES - 128)
            break;
        beam.flags = RF_BEAM | RF_TRANSLUCENT;
        beam.skinnum = -1;
        beam.rgba.u32 = MakeColor(205, 230, 255, 255);
        beam.alpha = .55f * Q_clipf(alpha, 0, 1) * (1 - age / 90.0f);
        beam.frame = 2;
        VectorCopy(cent->melee_tips[i - 1], beam.origin);
        VectorCopy(cent->melee_tips[i], beam.oldorigin);
        V_AddEntity(&beam);
        beam.alpha *= .5f;
        beam.frame = 1;
        VectorCopy(cent->melee_mids[i - 1], beam.origin);
        VectorCopy(cent->melee_mids[i], beam.oldorigin);
        V_AddEntity(&beam);
        *budget -= 2;
    }
}

// Keep normal lighting and sentinel state cues; only overlay a short white shell.
static void CL_AddMeleeHitFlash(const entity_t *draw, const centity_t *cent, float alpha)
{
    int64_t remaining = cent->melee_flash_until - (int64_t)cl.time;
    entity_t flash;

    if (strcmp(cl.gamedir, "mygame") || remaining <= 0 || remaining > 150 ||
        !draw->model || !isfinite(alpha) || alpha <= 0 ||
        r_numentities >= MAX_ENTITIES - 64)
        return;
    flash = *draw;
    flash.flags = RF_TRANSLUCENT | RF_SHELL_RED | RF_SHELL_GREEN | RF_SHELL_BLUE;
    flash.alpha = .55f * Q_clipf(alpha, 0, 1) * remaining / 150.0f;
    V_AddEntity(&flash);
}

static void CL_AddPacketEntities(void)
{
    entity_t                ent;
    const centity_state_t   *s1;
    float                   autorotate, autobob;
    int                     i;
    int                     pnum;
    centity_t               *cent;
    int                     autoanim;
    const clientinfo_t      *ci;
    unsigned int            effects, renderfx;
    bool                    has_alpha, has_trail;
    int                     swoosh_budget = 96;
    float                   custom_alpha;
    uint64_t                custom_flags;

    // bonus items rotate at a fixed rate
    autorotate = anglemod(cl.time * 0.1f);

    // brush models can auto animate their frames
    autoanim = cl.time / 500;

    autobob = 5 * sinf(cl.time / 400.0f);

    memset(&ent, 0, sizeof(ent));
    memset(cl.swordOwnerDrawValid, 0, sizeof(cl.swordOwnerDrawValid));

    for (pnum = 0; pnum < cl.frame.numEntities; pnum++) {
        i = (cl.frame.firstEntity + pnum) & PARSE_ENTITIES_MASK;
        s1 = &cl.entityStates[i];

        cent = &cl_entities[s1->number];

        has_trail = false;

        effects = s1->effects;
        renderfx = s1->renderfx;

        // set frame
        if (effects & EF_ANIM01)
            ent.frame = autoanim & 1;
        else if (effects & EF_ANIM23)
            ent.frame = 2 + (autoanim & 1);
        else if (effects & EF_ANIM_ALL)
            ent.frame = autoanim;
        else if (effects & EF_ANIM_ALLFAST)
            ent.frame = cl.time / 100;
        else
            ent.frame = s1->frame;

        // quad and pent can do different things on client
        if (effects & EF_PENT) {
            effects &= ~EF_PENT;
            effects |= EF_COLOR_SHELL;
            renderfx |= RF_SHELL_RED;
        }

        if (effects & EF_QUAD) {
            effects &= ~EF_QUAD;
            effects |= EF_COLOR_SHELL;
            renderfx |= RF_SHELL_BLUE;
        }

        if (effects & EF_DOUBLE) {
            effects &= ~EF_DOUBLE;
            effects |= EF_COLOR_SHELL;
            renderfx |= RF_SHELL_DOUBLE;
        }

        if (effects & EF_HALF_DAMAGE) {
            effects &= ~EF_HALF_DAMAGE;
            effects |= EF_COLOR_SHELL;
            renderfx |= RF_SHELL_HALF_DAM;
        }

        if (s1->morefx & EFX_DUALFIRE) {
            effects |= EF_COLOR_SHELL;
            renderfx |= RF_SHELL_LITE_GREEN;
        }

        // optionally remove the glowing effect
        if (cl_noglow->integer && !(renderfx & RF_BEAM))
            renderfx &= ~RF_GLOW;

        ent.oldframe = cent->prev.frame;
        ent.backlerp = 1.0f - cl.lerpfrac;

        if (renderfx & RF_BEAM) {
            // interpolate start and end points for beams
            LerpVector(cent->prev.origin, cent->current.origin,
                       cl.lerpfrac, ent.origin);
            LerpVector(cent->prev.old_origin, cent->current.old_origin,
                       cl.lerpfrac, ent.oldorigin);
        } else {
            if (s1->number == cl.frame.clientNum + 1) {
                // use predicted origin
                VectorCopy(cl.playerEntityOrigin, ent.origin);
                VectorCopy(cl.playerEntityOrigin, ent.oldorigin);
            } else {
                // interpolate origin
                LerpVector(cent->prev.origin, cent->current.origin,
                           cl.lerpfrac, ent.origin);
                VectorCopy(ent.origin, ent.oldorigin);
            }
#if USE_FPS
            // run alias model animation
            if (cent->prev_frame != s1->frame) {
                int delta = cl.time - cent->anim_start;
                float frac;

                if (delta > BASE_FRAMETIME) {
                    cent->prev_frame = s1->frame;
                    frac = 1;
                } else if (delta > 0) {
                    frac = delta * BASE_1_FRAMETIME;
                } else {
                    frac = 0;
                }

                ent.oldframe = cent->prev_frame;
                ent.backlerp = 1.0f - frac;
            }
#endif
        }

        if (effects & EF_BOB && !cl_nobob->integer) {
            ent.origin[2] += autobob;
            ent.oldorigin[2] += autobob;
        }

        if (!cl_gibs->integer) {
            if (effects & EF_GIB && !(cl.csr.extended && effects & EF_ROCKET))
                goto skip;
            if (effects & EF_GREENGIB)
                goto skip;
        }

        // create a new entity

        if (cl.csr.extended) {
            if (renderfx & RF_FLARE) {
                if (!cl_flares->integer)
                    goto skip;
                float fade_start = s1->modelindex2;
                float fade_end = s1->modelindex3;
                float d = Distance(cl.refdef.vieworg, ent.origin);
                if (d < fade_start)
                    goto skip;
                if (d > fade_end)
                    ent.alpha = 1;
                else
                    ent.alpha = (d - fade_start) / (fade_end - fade_start);
                ent.skin = 0;
                if (renderfx & RF_CUSTOMSKIN && (unsigned)s1->frame < cl.csr.max_images)
                    ent.skin = cl.image_precache[s1->frame];
                if (!ent.skin)
                    ent.skin = cl_img_flare;
                ent.scale = s1->scale ? s1->scale : 1;
                ent.flags = renderfx | RF_TRANSLUCENT;
                if (!s1->skinnum)
                    ent.rgba.u32 = U32_WHITE;
                else
                    ent.rgba.u32 = BigLong(s1->skinnum);
                ent.skinnum = s1->number;
                V_AddEntity(&ent);
                goto skip;
            }

            if (renderfx & RF_CUSTOM_LIGHT) {
                color_t color;
                if (!s1->skinnum)
                    color.u32 = U32_WHITE;
                else
                    color.u32 = BigLong(s1->skinnum);
                V_AddLight(ent.origin, DLIGHT_CUTOFF + s1->frame,
                           color.u8[0] / 255.0f,
                           color.u8[1] / 255.0f,
                           color.u8[2] / 255.0f);
                goto skip;
            }

            if (renderfx & RF_BEAM && s1->modelindex > 1) {
                CL_DrawBeam(ent.oldorigin, ent.origin, cl.model_draw[s1->modelindex]);
                goto skip;
            }
        }

        // tweak the color of beams
        if (renderfx & RF_BEAM) {
            // the four beam colors are encoded in 32 bits of skinnum (hack)
            ent.alpha = 0.30f;
            ent.skinnum = (s1->skinnum >> ((Com_SlowRand() % 4) * 8)) & 0xff;
            ent.model = 0;
        } else {
            // set skin
            if (s1->modelindex == MODELINDEX_PLAYER) {
                CL_ApplyPlayerFrameStyle(&ent);
                // use custom player skin
                ent.skinnum = 0;
                ci = &cl.clientinfo[s1->skinnum & 0xff];
                ent.skin = ci->skin;
                ent.model = ci->model;
                if (!ent.skin || !ent.model) {
                    ent.skin = cl.baseclientinfo.skin;
                    ent.model = cl.baseclientinfo.model;
                    ci = &cl.baseclientinfo;
                }
                if (renderfx & RF_USE_DISGUISE) {
                    char buffer[MAX_QPATH];

                    Q_concat(buffer, sizeof(buffer), "players/", ci->model_name, "/disguise.pcx");
                    ent.skin = R_RegisterSkin(buffer);
                }
            } else {
                ent.skinnum = s1->skinnum;
                ent.skin = 0;
                ent.model = cl.model_draw[s1->modelindex];
                if (ent.model == cl_mod_laser || ent.model == cl_mod_dmspot)
                    renderfx |= RF_NOSHADOW;
            }
        }

        // allow skin override for remaster
        if (cl.csr.extended && renderfx & RF_CUSTOMSKIN && (unsigned)s1->skinnum < cl.csr.max_images) {
            ent.skin = cl.image_precache[s1->skinnum];
            ent.skinnum = 0;
        }

        // only used for black hole model right now, FIXME: do better
        if ((renderfx & RF_TRANSLUCENT) && !(renderfx & RF_BEAM))
            ent.alpha = 0.70f;

        // render effects (fullbright, translucent, etc)
        if (effects & EF_COLOR_SHELL)
            ent.flags = 0;  // renderfx go on color shell entity
        else
            ent.flags = renderfx;

        // calculate angles
        if (effects & EF_ROTATE) {  // some bonus items auto-rotate
            ent.angles[0] = 0;
            ent.angles[1] = autorotate;
            ent.angles[2] = 0;
        } else if (effects & EF_SPINNINGLIGHTS) {
            vec3_t forward;
            vec3_t start;

            ent.angles[0] = 0;
            ent.angles[1] = anglemod(cl.time / 2) + s1->angles[1];
            ent.angles[2] = 180;

            AngleVectors(ent.angles, forward, NULL, NULL);
            VectorMA(ent.origin, 64, forward, start);
            V_AddLight(start, 100, 1, 0, 0);
        } else if (s1->number == cl.frame.clientNum + 1) {
            VectorCopy(cl.playerEntityAngles, ent.angles);      // use predicted angles
        } else { // interpolate angles
            LerpAngles(cent->prev.angles, cent->current.angles,
                       cl.lerpfrac, ent.angles);
            // mimic original ref_gl "leaning" bug (uuugly!)
            if (s1->modelindex == MODELINDEX_PLAYER && cl_rollhack->integer)
                ent.angles[ROLL] = -ent.angles[ROLL];
        }

        // Local mesh transform only: retain the pre-camera player aim angles.
        if (cl.bodyTurnValid && s1->modelindex == MODELINDEX_PLAYER &&
            s1->number == cl.frame.clientNum + 1)
            ent.angles[YAW] = cl.bodyTurnYaw;

        if (cl_orientdebug->integer && s1->modelindex == MODELINDEX_PLAYER &&
            s1->number == cl.frame.clientNum + 1) {
            cl.orientBodyYaw = ent.angles[YAW];
            cl.orientBodyValid = true;
        }

        if (s1->morefx & EFX_FLASHLIGHT) {
            vec3_t forward, start, end;
            trace_t trace;
            const int mask = CONTENTS_SOLID | CONTENTS_MONSTER | CONTENTS_PLAYER;

            if (s1->number == cl.frame.clientNum + 1) {
                VectorMA(cl.refdef.vieworg, 256, cl.v_forward, end);
                VectorCopy(cl.refdef.vieworg, start);
            } else {
                AngleVectors(ent.angles, forward, NULL, NULL);
                VectorMA(ent.origin, 256, forward, end);
                VectorCopy(ent.origin, start);
            }

            CL_Trace(&trace, start, end, vec3_origin, vec3_origin, mask);
            LerpVector(start, end, cent->flashlightfrac, end);
            V_AddLight(end, 256, 1, 1, 1);

            // smooth out distance "jumps"
            CL_AdvanceValue(&cent->flashlightfrac, trace.fraction, 1);
        }

        if (s1->morefx & EFX_GRENADE_LIGHT)
            V_AddLight(ent.origin, 100, 1, 1, 0);

        if (s1->number == cl.frame.clientNum + 1 && !cl.thirdPersonView) {
            if (effects & EF_FLAG1)
                V_AddLight(ent.origin, 225, 1.0f, 0.1f, 0.1f);
            else if (effects & EF_FLAG2)
                V_AddLight(ent.origin, 225, 0.1f, 0.1f, 1.0f);
            else if (effects & EF_TAGTRAIL)
                V_AddLight(ent.origin, 225, 1.0f, 1.0f, 0.0f);
            else if (effects & EF_TRACKERTRAIL)
                V_AddLight(ent.origin, 225, -1.0f, -1.0f, -1.0f);
            goto skip;
        }

        // if set to invisible, skip
        if (!s1->modelindex)
            goto skip;

        if (effects & EF_BFG) {
            ent.flags |= RF_TRANSLUCENT;
            ent.alpha = 0.30f;
        }

        if (effects & EF_PLASMA) {
            ent.flags |= RF_TRANSLUCENT;
            ent.alpha = 0.6f;
        }

        if (effects & EF_SPHERETRANS) {
            ent.flags |= RF_TRANSLUCENT;
            if (effects & EF_TRACKERTRAIL)
                ent.alpha = 0.6f;
            else
                ent.alpha = 0.3f;
        }

        int sword_owner = CL_SetupHeldSword(&ent, s1);
        if (sword_owner < 0)
            goto skip;

        // custom alpha overrides any derived value
        custom_alpha = 1.0f;
        custom_flags = 0;
        has_alpha = false;

        if (s1->alpha) {
            custom_alpha = lerp_entity_alpha(cent);
            has_alpha = true;
        }

        if ((s1->number == cl.frame.clientNum + 1 || sword_owner == cl.frame.clientNum + 1) &&
            cl.thirdPersonView && cl.thirdPersonAlpha != 1.0f) {
            custom_alpha *= cl.thirdPersonAlpha;
            has_alpha = true;
        }

        if (has_alpha) {
            ent.alpha = custom_alpha;
            if (custom_alpha == 1.0f)
                ent.flags &= ~RF_TRANSLUCENT;
            else
                ent.flags |= RF_TRANSLUCENT;
            custom_flags = ent.flags & RF_TRANSLUCENT;
        }

        // tracker effect is duplicated for linked models
        if (IS_TRACKER(effects)) {
            ent.flags    |= RF_TRACKER;
            custom_flags |= RF_TRACKER;
        }

        ent.scale = s1->scale;

        // Roll is a full-body draw; split legs must not remain upright beneath it.
        bool rolling_body = CL_ApplyRogueRoll(&ent, s1);
        // Optional split replaces only the main draw, never linked effects.
        if (rolling_body || (!CL_AddSplitBodyPreview(&ent, s1->number, s1->modelindex, effects) &&
            !CL_AddRemoteBodyPreview(&ent, s1->number, s1->modelindex, effects))) {
            if (s1->modelindex == MODELINDEX_PLAYER)
                CL_CacheSwordOwner(&ent, s1->number);
            V_AddEntity(&ent);
        }

        CL_AddMeleeSwoosh(&ent, s1, cent, sword_owner, custom_alpha, &swoosh_budget);
        CL_AddMeleeHitFlash(&ent, cent, custom_alpha);

        // color shells generate a separate entity for the main model
        if (effects & EF_COLOR_SHELL) {
            // PMM - at this point, all of the shells have been handled
            // if we're in the rogue pack, set up the custom mixing, otherwise just
            // keep going
            if (!strcmp(fs_game->string, "rogue")) {
                // all of the solo colors are fine.  we need to catch any of the combinations that look bad
                // (double & half) and turn them into the appropriate color, and make double/quad something special
                if (renderfx & RF_SHELL_HALF_DAM) {
                    // ditch the half damage shell if any of red, blue, or double are on
                    if (renderfx & (RF_SHELL_RED | RF_SHELL_BLUE | RF_SHELL_DOUBLE))
                        renderfx &= ~RF_SHELL_HALF_DAM;
                }

                if (renderfx & RF_SHELL_DOUBLE) {
                    // lose the yellow shell if we have a red, blue, or green shell
                    if (renderfx & (RF_SHELL_RED | RF_SHELL_BLUE | RF_SHELL_GREEN))
                        renderfx &= ~RF_SHELL_DOUBLE;
                    // if we have a red shell, turn it to purple by adding blue
                    if (renderfx & RF_SHELL_RED)
                        renderfx |= RF_SHELL_BLUE;
                    // if we have a blue shell (and not a red shell), turn it to cyan by adding green
                    else if (renderfx & RF_SHELL_BLUE) {
                        // go to green if it's on already, otherwise do cyan (flash green)
                        if (renderfx & RF_SHELL_GREEN)
                            renderfx &= ~RF_SHELL_BLUE;
                        else
                            renderfx |= RF_SHELL_GREEN;
                    }
                }
            }
            ent.flags = renderfx | RF_TRANSLUCENT;
            ent.alpha = custom_alpha * 0.30f;
            V_AddEntity(&ent);
        }

        ent.skin = 0;       // never use a custom skin on others
        ent.skinnum = 0;
        ent.flags = custom_flags;
        ent.alpha = custom_alpha;

        // duplicate for linked models
        if (s1->modelindex2) {
            if (s1->modelindex2 == MODELINDEX_PLAYER) {
                // custom weapon
                ci = &cl.clientinfo[s1->skinnum & 0xff];
                i = (s1->skinnum >> 8); // 0 is default weapon model
                if (cl.csr.extended)
                    i &= 0xff;
                if (i < 0 || i > cl.numWeaponModels - 1)
                    i = 0;
                ent.model = ci->weaponmodel[i];
                if (!ent.model) {
                    if (i != 0)
                        ent.model = ci->weaponmodel[0];
                    if (!ent.model)
                        ent.model = cl.baseclientinfo.weaponmodel[0];
                }
            } else
                ent.model = cl.model_draw[s1->modelindex2];

            // PMM - check for the defender sphere shell .. make it translucent
            if (!Q_strcasecmp(cl.configstrings[cl.csr.models + s1->modelindex2], "models/items/shell/tris.md2")) {
                ent.alpha = custom_alpha * 0.32f;
                ent.flags = RF_TRANSLUCENT;
            }

            V_AddEntity(&ent);

            //PGM - make sure these get reset.
            ent.flags = custom_flags;
            ent.alpha = custom_alpha;
        }

        if (s1->modelindex3) {
            ent.model = cl.model_draw[s1->modelindex3];
            V_AddEntity(&ent);
        }

        if (s1->modelindex4) {
            ent.model = cl.model_draw[s1->modelindex4];
            V_AddEntity(&ent);
        }

        if (effects & EF_POWERSCREEN) {
            ent.model = cl_mod_powerscreen;
            ent.oldframe = 0;
            ent.frame = 0;
            ent.flags = RF_TRANSLUCENT;
            ent.alpha = custom_alpha * 0.30f;

            // remaster powerscreen is tiny and needs scaling
            if (cl.need_powerscreen_scale) {
                vec3_t forward, mid, tmp;
                VectorCopy(ent.origin, tmp);
                VectorAvg(cent->mins, cent->maxs, mid);
                VectorAdd(ent.origin, mid, ent.origin);
                AngleVectors(ent.angles, forward, NULL, NULL);
                VectorMA(ent.origin, cent->maxs[0], forward, ent.origin);
                ent.scale = cent->radius * 0.8f;
                ent.flags |= RF_FULLBRIGHT;
                V_AddEntity(&ent);
                VectorCopy(tmp, ent.origin);
            } else {
                ent.flags |= RF_SHELL_GREEN;
                V_AddEntity(&ent);
            }
        }

        if (s1->morefx & EFX_HOLOGRAM)
            CL_HologramParticles(ent.origin);

        // add automatic particle trails
        if (!(effects & EF_TRAIL_MASK))
            goto skip;

        if (effects & EF_ROCKET) {
            if (cl.csr.extended && effects & EF_GIB) {
                CL_DiminishingTrail(cent, ent.origin, DT_FIREBALL);
                has_trail = true;
            } else if (!(cl_disable_particles->integer & NOPART_ROCKET_TRAIL)) {
                CL_DiminishingTrail(cent, ent.origin, DT_ROCKET);
                has_trail = true;
            }
            if (cl_dlight_hacks->integer & DLHACK_ROCKET_COLOR)
                V_AddLight(ent.origin, 200, 1, 0.23f, 0);
            else
                V_AddLight(ent.origin, 200, 1, 1, 0);
        } else if (effects & EF_BLASTER) {
            if (effects & EF_TRACKER) {
                CL_BlasterTrail2(cent, ent.origin);
                V_AddLight(ent.origin, 200, 0, 1, 0);
                has_trail = true;
            } else {
                if (!(cl_disable_particles->integer & NOPART_BLASTER_TRAIL)) {
                    CL_BlasterTrail(cent, ent.origin);
                    has_trail = true;
                }
                V_AddLight(ent.origin, 200, 1, 1, 0);
            }
        } else if (effects & EF_HYPERBLASTER) {
            if (effects & EF_TRACKER)
                V_AddLight(ent.origin, 200, 0, 1, 0);
            else
                V_AddLight(ent.origin, 200, 1, 1, 0);
        } else if (effects & EF_GIB) {
            CL_DiminishingTrail(cent, ent.origin, DT_GIB);
            has_trail = true;
        } else if (effects & EF_GRENADE) {
            if (!(cl_disable_particles->integer & NOPART_GRENADE_TRAIL)) {
                CL_DiminishingTrail(cent, ent.origin, DT_GRENADE);
                has_trail = true;
            }
        } else if (effects & EF_FLIES) {
            CL_FlyEffect(cent, ent.origin);
        } else if (effects & EF_BFG) {
            static const uint16_t bfg_lightramp[6] = {300, 400, 600, 300, 150, 75};
            if (effects & EF_ANIM_ALLFAST) {
                CL_BfgParticles(&ent);
                i = 200;
            } else if (cl_smooth_explosions->integer) {
                i = bfg_lightramp[Q_clip(ent.oldframe, 0, 5)] * ent.backlerp +
                    bfg_lightramp[Q_clip(ent.frame,    0, 5)] * (1.0f - ent.backlerp);
            } else {
                i = bfg_lightramp[Q_clip(s1->frame, 0, 5)];
            }
            V_AddLight(ent.origin, i, 0, 1, 0);
        } else if (effects & EF_TRAP) {
            ent.origin[2] += 32;
            CL_TrapParticles(cent, ent.origin);
            i = (Com_SlowRand() % 100) + 100;
            V_AddLight(ent.origin, i, 1, 0.8f, 0.1f);
        } else if (effects & EF_FLAG1) {
            CL_FlagTrail(cent, ent.origin, 242);
            V_AddLight(ent.origin, 225, 1, 0.1f, 0.1f);
            has_trail = true;
        } else if (effects & EF_FLAG2) {
            CL_FlagTrail(cent, ent.origin, 115);
            V_AddLight(ent.origin, 225, 0.1f, 0.1f, 1);
            has_trail = true;
        } else if (effects & EF_TAGTRAIL) {
            CL_TagTrail(cent, ent.origin, 220);
            V_AddLight(ent.origin, 225, 1.0f, 1.0f, 0.0f);
            has_trail = true;
        } else if (effects & EF_TRACKERTRAIL) {
            if (effects & EF_TRACKER) {
                float intensity = 50 + (500 * (sinf(cl.time / 500.0f) + 1.0f));
                V_AddLight(ent.origin, intensity, -1.0f, -1.0f, -1.0f);
            } else {
                CL_Tracker_Shell(cent, ent.origin);
                V_AddLight(ent.origin, 155, -1.0f, -1.0f, -1.0f);
            }
        } else if (effects & EF_TRACKER) {
            CL_TrackerTrail(cent, ent.origin);
            V_AddLight(ent.origin, 200, -1, -1, -1);
            has_trail = true;
        } else if (effects & EF_GREENGIB) {
            CL_DiminishingTrail(cent, ent.origin, DT_GREENGIB);
            has_trail = true;
        } else if (effects & EF_IONRIPPER) {
            CL_IonripperTrail(cent, ent.origin);
            V_AddLight(ent.origin, 100, 1, 0.5f, 0.5f);
            has_trail = true;
        } else if (effects & EF_BLUEHYPERBLASTER) {
            V_AddLight(ent.origin, 200, 0, 0, 1);
        } else if (effects & EF_PLASMA) {
            if (effects & EF_ANIM_ALLFAST) {
                CL_BlasterTrail(cent, ent.origin);
                has_trail = true;
            }
            V_AddLight(ent.origin, 130, 1, 0.5f, 0.5f);
        }

skip:
        if (!has_trail)
            VectorCopy(ent.origin, cent->lerp_origin);
    }
}

static const centity_t *get_player_entity(void)
{
    const centity_t *ent = &cl_entities[cl.frame.clientNum + 1];

    if (ent->serverframe != cl.frame.number)
        return NULL;
    if (!ent->current.modelindex)
        return NULL;

    return ent;
}

static int shell_effect_hack(const centity_t *ent)
{
    int flags = 0;

    if (ent->current.effects & EF_PENT)
        flags |= RF_SHELL_RED;
    if (ent->current.effects & EF_QUAD)
        flags |= RF_SHELL_BLUE;
    if (ent->current.effects & EF_DOUBLE)
        flags |= RF_SHELL_DOUBLE;
    if (ent->current.effects & EF_HALF_DAMAGE)
        flags |= RF_SHELL_HALF_DAM;

    if (cl.csr.extended) {
        if (ent->current.morefx & EFX_DUALFIRE)
            flags |= RF_SHELL_LITE_GREEN;
        if (ent->current.effects & EF_COLOR_SHELL)
            flags |= ent->current.renderfx & RF_SHELL_MASK;
    }

    return flags;
}

/*
==============
CL_AddViewWeapon
==============
*/
static void CL_AddViewWeapon(void)
{
    const centity_t *ent;
    const player_state_t *ps, *ops;
    entity_t    gun;        // view model
    int         i, flags;

    // allow the gun to be completely removed
    if (cl_gun->integer < 1) {
        return;
    }

    if (cl_gun->integer == 1) {
        // don't draw gun if in wide angle view
        if (cls.demo.playback && cls.demo.compat && cl.frame.ps.fov > 90) {
            return;
        }
        // don't draw gun if center handed
        if (info_hand->integer == 2) {
            return;
        }
    }

    // find states to interpolate between
    ps = CL_KEYPS;
    ops = CL_OLDKEYPS;

    memset(&gun, 0, sizeof(gun));

    if (gun_model) {
        gun.model = gun_model;  // development tool
    } else {
        gun.model = cl.model_draw[ps->gunindex & GUNINDEX_MASK];
        gun.skinnum = ps->gunindex >> GUNINDEX_BITS;
    }
    if (!gun.model) {
        return;
    }

    // set up gun position
    for (i = 0; i < 3; i++) {
        gun.origin[i] = cl.refdef.vieworg[i] + ops->gunoffset[i] +
                        CL_KEYLERPFRAC * (ps->gunoffset[i] - ops->gunoffset[i]);
        gun.angles[i] = cl.refdef.viewangles[i] + LerpAngle(ops->gunangles[i],
                        ps->gunangles[i], CL_KEYLERPFRAC);
    }

    VectorMA(gun.origin, cl_gun_y->value, cl.v_forward, gun.origin);
    VectorMA(gun.origin, cl_gun_x->value, cl.v_right, gun.origin);
    VectorMA(gun.origin, cl_gun_z->value, cl.v_up, gun.origin);

    VectorCopy(gun.origin, gun.oldorigin);      // don't lerp at all

    if (gun_frame) {
        gun.frame = gun_frame;  // development tool
        gun.oldframe = gun_frame;   // development tool
    } else {
        gun.frame = ps->gunframe;
        if (gun.frame == 0) {
            gun.oldframe = 0;   // just changed weapons, don't lerp from old
        } else {
            gun.oldframe = ops->gunframe;
            gun.backlerp = 1.0f - CL_KEYLERPFRAC;
        }
    }

    gun.flags = RF_MINLIGHT | RF_DEPTHHACK | RF_WEAPONMODEL;
    gun.alpha = Cvar_ClampValue(cl_gunalpha, 0.1f, 1.0f);

    ent = get_player_entity();

    // add alpha from cvar or player entity
    if (ent && gun.alpha == 1.0f)
        gun.alpha = lerp_entity_alpha(ent);

    if (gun.alpha != 1.0f)
        gun.flags |= RF_TRANSLUCENT;

    V_AddEntity(&gun);

    // add shell effect from player entity
    if (ent && (flags = shell_effect_hack(ent))) {
        gun.alpha *= 0.30f;
        gun.flags |= flags | RF_TRANSLUCENT;
        V_AddEntity(&gun);
    }

    // add muzzle flash
    if (!cl.weapon.muzzle.model)
        return;

    if (cl.time - cl.weapon.muzzle.time > 50) {
        cl.weapon.muzzle.model = 0;
        return;
    }

    gun.flags = RF_FULLBRIGHT | RF_DEPTHHACK | RF_WEAPONMODEL | RF_TRANSLUCENT;
    gun.alpha = 1.0f;
    gun.model = cl.weapon.muzzle.model;
    gun.skinnum = 0;
    gun.scale = cl.weapon.muzzle.scale;
    gun.backlerp = 0.0f;
    gun.frame = gun.oldframe = 0;

    vec3_t forward, right, up;
    AngleVectors(gun.angles, forward, right, up);

    VectorMA(gun.origin, cl.weapon.muzzle.offset[0], forward, gun.origin);
    VectorMA(gun.origin, cl.weapon.muzzle.offset[1], right, gun.origin);
    VectorMA(gun.origin, cl.weapon.muzzle.offset[2], up, gun.origin);

    VectorCopy(cl.refdef.viewangles, gun.angles);
    gun.angles[2] += cl.weapon.muzzle.roll;

    V_AddEntity(&gun);
}

static void CL_SetupFirstPersonView(void)
{
    // add kick angles
    if (cl_kickangles->integer) {
        vec3_t kickangles;
        LerpAngles(CL_OLDKEYPS->kick_angles, CL_KEYPS->kick_angles, CL_KEYLERPFRAC, kickangles);
        VectorAdd(cl.refdef.viewangles, kickangles, cl.refdef.viewangles);
    }

    // add the weapon
    CL_AddViewWeapon();

    cl.thirdPersonView = false;
}

// need to interpolate bmodel positions, or third person view would be very jerky
static void CL_LerpedTrace(trace_t *tr, const vec3_t start, const vec3_t end,
                           const vec3_t mins, const vec3_t maxs, int contentmask)
{
    trace_t trace;
    const centity_t *ent;
    const mmodel_t *cmodel;
    vec3_t org, ang;

    // check against world
    CM_BoxTrace(tr, start, end, mins, maxs, cl.bsp->nodes, contentmask, cl.csr.extended);
    tr->ent = (struct edict_s *)cl_entities;
    if (tr->fraction == 0)
        return;     // blocked by the world

    // check all other solid models
    for (int i = 0; i < cl.numSolidEntities; i++) {
        ent = cl.solidEntities[i];

        // special value for bmodel
        if (ent->current.solid != PACKED_BSP)
            continue;

        cmodel = cl.model_clip[ent->current.modelindex];
        if (!cmodel)
            continue;

        LerpVector(ent->prev.origin, ent->current.origin, cl.lerpfrac, org);
        LerpAngles(ent->prev.angles, ent->current.angles, cl.lerpfrac, ang);

        CM_TransformedBoxTrace(&trace, start, end, mins, maxs, cmodel->headnode,
                               contentmask, org, ang, cl.csr.extended);

        CM_ClipEntity(tr, &trace, (struct edict_s *)ent);
    }
}

// World/brush-only eye ray, captured before shoulder-camera transformation.
// This is NOT a server hit test: no actors, muzzle clearance or damage logic.
static void CL_UpdateAimDebug(void)
{
    vec3_t end;
    trace_t trace;

    cl.aimDebugValid = false;
    if (!cl_aimdebug->integer || !cl.frame.valid || !cl.bsp ||
        !PM_PlayerMovement(cl.frame.ps.pmove.pm_type) || cl.frame.ps.stats[STAT_HEALTH] <= 0)
        return;

    VectorMA(cl.refdef.vieworg, 8192, cl.v_forward, end);
    CL_LerpedTrace(&trace, cl.refdef.vieworg, end, vec3_origin, vec3_origin,
                   CONTENTS_SOLID | CONTENTS_WINDOW);
    if (trace.startsolid || trace.allsolid || trace.fraction >= 1)
        return;

    // Display just off the surface so the camera visibility query does not
    // mistake the target surface itself for a foreground occluder.
    VectorMA(trace.endpos, 0.25f, trace.plane.normal, cl.aimDebugPoint);
    cl.aimDebugValid = true;
}

static void CL_CheckAimDebugVisibility(void)
{
    trace_t trace;

    if (!cl.aimDebugValid)
        return;

    CL_LerpedTrace(&trace, cl.refdef.vieworg, cl.aimDebugPoint,
                   vec3_origin, vec3_origin, CONTENTS_SOLID | CONTENTS_WINDOW);
    if (trace.startsolid || trace.allsolid || trace.fraction < 1)
        cl.aimDebugValid = false;
}

/*
===============
CL_SetupThirdPersionView
===============
*/
static void CL_SetupThirdPersionView(void)
{
    static const vec3_t mins = { -4, -4, -4 };
    static const vec3_t maxs = {  4,  4,  4 };
    vec3_t focus;
    float fscale, rscale;
    float dist, angle, range;
    trace_t trace;

    // if dead, set a nice view angle
    if (cl.frame.ps.stats[STAT_HEALTH] <= 0) {
        cl.refdef.viewangles[ROLL] = 0;
        cl.refdef.viewangles[PITCH] = 10;
    }

    VectorMA(cl.refdef.vieworg, 512, cl.v_forward, focus);
    // World-up lift from the current eye position, included in the sweep below.
    cl.refdef.vieworg[2] += UI_CameraValue(cl_thirdperson_height, 0, 64);

    cl.refdef.viewangles[PITCH] *= 0.5f;
    AngleVectors(cl.refdef.viewangles, cl.v_forward, cl.v_right, cl.v_up);

    angle = DEG2RAD(cl_thirdperson_angle->value);
    range = UI_CameraValue(cl_thirdperson_range, 40, 160);
    fscale = cosf(angle);
    rscale = sinf(angle);
    VectorMA(cl.refdef.vieworg, -range * fscale, cl.v_forward, cl.refdef.vieworg);
    VectorMA(cl.refdef.vieworg, -range * rscale, cl.v_right, cl.refdef.vieworg);

    // Visual shoulder offset only; weapon aiming still uses the player view.
    // Apply before tracing so lateral clearance is checked along with range.
    VectorMA(cl.refdef.vieworg, UI_CameraValue(cl_thirdperson_side, -64, 64),
             cl.v_right, cl.refdef.vieworg);

    CL_LerpedTrace(&trace, cl.playerEntityOrigin, cl.refdef.vieworg, mins, maxs, CONTENTS_SOLID);
    VectorCopy(trace.endpos, cl.refdef.vieworg);
    cl.thirdPersonAlpha = trace.fraction;

    VectorSubtract(focus, cl.refdef.vieworg, focus);
    dist = sqrtf(focus[0] * focus[0] + focus[1] * focus[1]);

    cl.refdef.viewangles[PITCH] = -RAD2DEG(atan2f(focus[2], dist));
    cl.refdef.viewangles[YAW] -= cl_thirdperson_angle->value;

    cl.thirdPersonView = true;
}

static void CL_FinishViewValues(void)
{
    if (UI_CameraValue(cl_thirdperson, 0, 1) != 0 && get_player_entity())
        CL_SetupThirdPersionView();
    else
        CL_SetupFirstPersonView();
}

static inline float lerp_client_fov(float ofov, float nfov, float lerp)
{
    if (cls.demo.playback && !cls.demo.compat) {
        int fov = info_fov->integer;

        if (fov < 1)
            fov = 90;
        else if (fov > 160)
            fov = 160;

        if (info_uf->integer & UF_LOCALFOV)
            return fov;

        if (!(info_uf->integer & UF_PLAYERFOV)) {
            if (ofov >= 90)
                ofov = fov;
            if (nfov >= 90)
                nfov = fov;
        }
    }

    return ofov + lerp * (nfov - ofov);
}

static inline void lerp_values(const void *from, const void *to, float lerp, void *out, int count)
{
    float backlerp = 1.0f - lerp;

    for (int i = 0; i < count; i++)
        ((float *)out)[i] = ((const float *)from)[i] * backlerp + ((const float *)to)[i] * lerp;
}

/*
===============
CL_CalcViewValues

Sets cl.refdef view values and sound spatialization params.
Usually called from CL_AddEntities, but may be directly called from the main
loop if rendering is disabled but sound is running.
===============
*/
void CL_CalcViewValues(void)
{
    const player_state_t *ps, *ops;
    vec3_t viewoffset;
    float lerp;

    if (!cl.frame.valid) {
        return;
    }

    // find states to interpolate between
    ps = &cl.frame.ps;
    ops = &cl.oldframe.ps;

    lerp = cl.lerpfrac;

    // calculate the origin
    if (!cls.demo.playback && cl_predict->integer && !(ps->pmove.pm_flags & PMF_NO_PREDICTION)) {
        // use predicted values
        unsigned delta = cls.realtime - cl.predicted_step_time;
        float backlerp = lerp - 1.0f;

        VectorMA(cl.predicted_origin, backlerp, cl.prediction_error, cl.refdef.vieworg);

        // smooth out stair climbing
        if (delta < 100) {
            cl.refdef.vieworg[2] -= cl.predicted_step * (100 - delta) * 0.01f;
        }
    } else {
        // just use interpolated values
        for (int i = 0; i < 3; i++) {
            cl.refdef.vieworg[i] = SHORT2COORD(ops->pmove.origin[i] +
                lerp * (ps->pmove.origin[i] - ops->pmove.origin[i]));
        }
    }

    // if not running a demo or on a locked frame, add the local angle movement
    if (cls.demo.playback) {
        if (cls.key_dest == KEY_GAME && Key_IsDown(K_SHIFT)) {
            VectorCopy(cl.viewangles, cl.refdef.viewangles);
        } else {
            LerpAngles(ops->viewangles, ps->viewangles, lerp,
                       cl.refdef.viewangles);
        }
    } else if (PM_LiveMovement(ps->pmove.pm_type)) {
        // use predicted values
        VectorCopy(cl.predicted_angles, cl.refdef.viewangles);
    } else if (PM_LiveMovement(ops->pmove.pm_type) && cls.serverProtocol > PROTOCOL_VERSION_DEFAULT) {
        // lerp from predicted angles, since enhanced servers
        // do not send viewangles each frame
        LerpAngles(cl.predicted_angles, ps->viewangles, lerp, cl.refdef.viewangles);
    } else {
        // just use interpolated values
        LerpAngles(ops->viewangles, ps->viewangles, lerp, cl.refdef.viewangles);
    }

    // interpolate blend
    if (cl.csr.extended && ops->blend[3])
        lerp_values(ops->blend, ps->blend, lerp, cl.refdef.screen_blend, 4);
    else
        Vector4Copy(ps->blend, cl.refdef.screen_blend);

    if (cl.csr.extended && ops->damage_blend[3])
        lerp_values(ops->damage_blend, ps->damage_blend, lerp, cl.refdef.damage_blend, 4);
    else
        Vector4Copy(ps->damage_blend, cl.refdef.damage_blend);

    // interpolate fog
    if (cl.psFlags & MSG_PS_MOREBITS) {
        lerp_values(&ops->fog, &ps->fog, lerp,
                    &cl.refdef.fog, sizeof(cl.refdef.fog) / sizeof(float));
        // no lerping if moved too far
        if (fabsf(ps->heightfog.start.dist - ops->heightfog.start.dist) > 512 ||
            fabsf(ps->heightfog.end  .dist - ops->heightfog.end  .dist) > 512)
            cl.refdef.heightfog = ps->heightfog;
        else
            lerp_values(&ops->heightfog, &ps->heightfog, lerp,
                        &cl.refdef.heightfog, sizeof(cl.refdef.heightfog) / sizeof(float));
    }

#if USE_FPS
    ps = &cl.keyframe.ps;
    ops = &cl.oldkeyframe.ps;

    lerp = cl.keylerpfrac;
#endif

    // interpolate field of view
    cl.fov_x = lerp_client_fov(ops->fov, ps->fov, lerp);
    cl.fov_y = V_CalcFov(cl.fov_x, 4, 3);

    LerpVector(ops->viewoffset, ps->viewoffset, lerp, viewoffset);

    AngleVectors(cl.refdef.viewangles, cl.v_forward, cl.v_right, cl.v_up);

    VectorCopy(cl.refdef.vieworg, cl.playerEntityOrigin);
    VectorCopy(cl.refdef.viewangles, cl.playerEntityAngles);

    if (cl.playerEntityAngles[PITCH] > 180) {
        cl.playerEntityAngles[PITCH] -= 360;
    }

    cl.playerEntityAngles[PITCH] = cl.playerEntityAngles[PITCH] / 3;

    VectorAdd(cl.refdef.vieworg, viewoffset, cl.refdef.vieworg);

    VectorCopy(cl.refdef.vieworg, listener_origin);
    VectorCopy(cl.v_forward, listener_forward);
    VectorCopy(cl.v_right, listener_right);
    VectorCopy(cl.v_up, listener_up);
}

/*
===============
CL_AddEntities

Emits all entities, particles, and lights to the refresh
===============
*/
void CL_AddEntities(void)
{
    cl.orientBodyValid = false;
    CL_CalcViewValues();
    CL_UpdateAimDebug();
    CL_FinishViewValues();
    CL_CheckAimDebugVisibility();
    CL_UpdateBodyTurnPreview();
    CL_AddPacketEntities();
    CL_AddTEnts();
    CL_AddParticles();
    CL_AddDLights();
    CL_AddLightStyles();
    LOC_AddLocationsToScene();
}

/*
===============
CL_GetEntitySoundOrigin

Called to get the sound spatialization origin
===============
*/
void CL_GetEntitySoundOrigin(unsigned entnum, vec3_t org)
{
    const centity_t *ent;
    const mmodel_t  *mod;
    vec3_t          mid;

    if (entnum >= cl.csr.max_edicts)
        Com_Error(ERR_DROP, "%s: bad entity", __func__);

    if (!entnum || entnum == listener_entnum) {
        // should this ever happen?
        VectorCopy(listener_origin, org);
        return;
    }

    // interpolate origin
    // FIXME: what should be the sound origin point for RF_BEAM entities?
    ent = &cl_entities[entnum];
    LerpVector(ent->prev.origin, ent->current.origin, cl.lerpfrac, org);

    // offset the origin for BSP models
    if (ent->current.solid == PACKED_BSP) {
        mod = cl.model_clip[ent->current.modelindex];
        if (mod) {
            VectorAvg(mod->mins, mod->maxs, mid);
            VectorAdd(org, mid, org);
        }
    }
}
