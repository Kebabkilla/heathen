/* Opt-in transient sword selection/attachment. GPL-2.0-or-later.
 * Placeholder hand transform, not a bone/socket or mesh-driven damage source.
 */
#include "g_local.h"

static bool Sword_Active(const edict_t *ent)
{
    if (!ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->health <= 0 || ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

static bool Sword_Owned(const edict_t *prop, const edict_t *ent)
{
    return prop->inuse && prop->classname &&
           !strcmp(prop->classname, "heathen_sword_held") && prop->activator == ent;
}

static bool Shield_Owned(const edict_t *prop, const edict_t *ent)
{
    return prop->inuse && prop->classname &&
           !strcmp(prop->classname, "heathen_shield_held") && prop->activator == ent;
}

// Cosmetic only: original test shield, not inventory ownership or a hitbox.
static void Shield_Update(edict_t *ent)
{
    edict_t *held = NULL;
    gclient_t *client = ent->client;
    bool visible = client->pers.character.class_id == 1 && G_MeleeEquipped(client->sword_selection);
    vec3_t angles = { 0 }, forward, right, up;

    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *prop = &g_edicts[i];
        if (!Shield_Owned(prop, ent))
            continue;
        if (!visible || held)
            G_FreeEdict(prop);
        else
            held = prop;
    }
    if (!visible)
        return;
    if (!held) {
        // An optional attachment must not turn edict exhaustion into a fatal.
        bool room = globals.num_edicts < game.maxentities;
        for (int i = game.maxclients + 1; !room && i < globals.num_edicts; i++)
            room = !g_edicts[i].inuse && (!g_edicts[i].freetime || level.time - g_edicts[i].freetime > .5f);
        if (!room)
            return;
        held = G_Spawn();
        held->classname = "heathen_shield_held";
        held->activator = ent;
        held->movetype = MOVETYPE_NONE;
        held->solid = SOLID_NOT;
        held->s.skinnum = ent - g_edicts;
        held->s.modelindex = gi.modelindex("models/heathen_shield/model.md2");
    }
    held->s.frame = client->sword_guard.bash_until > level.framenum ? 3 : client->sword_guard.held ? 2 : 0;
    angles[YAW] = client->v_angle[YAW];
    AngleVectors(angles, forward, right, up);
    VectorMA(ent->s.origin, held->s.frame == 3 ? 23 : held->s.frame == 2 ? 15 : 3, forward, held->s.origin);
    VectorMA(held->s.origin, held->s.frame ? -7 : -15, right, held->s.origin);
    VectorMA(held->s.origin, client->ps.pmove.pm_flags & PMF_DUCKED ? -10 : 0, up, held->s.origin);
    VectorCopy(angles, held->s.angles);
    gi.linkentity(held);
}

bool G_SwordWeaponOverride(const edict_t *ent)
{
    // Keep suppressing until the frame cleanup restores stock, even if the host
    // switches the option off between input and the end-of-frame update.
    return ent->client && (G_MeleeEquipped(ent->client->sword_selection) || ent->client->sword_selection == SWORD_EQUIP_UNARMED);
}

void G_ClearSwordEquipment(edict_t *ent)
{
    gclient_t *client = ent->client;
    bool restore;

    if (!client)
        return;
    G_ClearSwordGuard(ent);
    restore = G_SwordWeaponOverride(ent) || (!client->resp.spectator &&
              (HeathenMeleeEquipment(client->ps.stats[STAT_HEATHEN_EQUIPMENT]) ||
               client->ps.stats[STAT_HEATHEN_EQUIPMENT] == HEATHEN_EQUIP_UNARMED));
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++)
        if (Sword_Owned(&g_edicts[i], ent) || Shield_Owned(&g_edicts[i], ent))
            G_FreeEdict(&g_edicts[i]);
    client->sword_selection = 0;
    client->ps.stats[STAT_HEATHEN_EQUIPMENT] = 0;
    if (restore) {
        G_CancelMeleeTest(ent);
        client->latched_buttons &= ~BUTTON_ATTACK;
        client->ps.gunindex = client->pers.weapon && ent->health > 0 && !client->resp.spectator ?
                             gi.modelindex(client->pers.weapon->view_model) : 0;
        ent->s.modelindex2 = client->pers.weapon && ent->health > 0 && !client->resp.spectator ? MODELINDEX_PLAYER : 0;
    }
}

void G_SelectSword(edict_t *ent, int selection)
{
    gclient_t *client = ent->client;

    if (selection < SWORD_EQUIP_STOCK || selection > SWORD_EQUIP_AXE || !Sword_Active(ent))
        return;
    if (selection && !g_swordequip->value) {
        gi.cprintf(ent, PRINT_HIGH, "Equipment disabled; host must set g_swordequip 1.\n");
        return;
    }
    if (client->melee_attack.active || client->ps.pmove.pm_type == PM_HEATHEN_ROLL || client->sword_guard.bash_until > level.framenum || client->grenade_framenum || client->weaponstate == WEAPON_FIRING) {
        gi.cprintf(ent, PRINT_HIGH, "Finish the current attack before changing equipment.\n");
        return;
    }
    client->sword_initialized = true;
    if (selection == client->sword_selection)
        return;
    G_StopSwordPractice(ent);
    G_ClearSwordEquipment(ent);
    client->sword_selection = (sword_equipment_t)selection;
    G_UpdateSwordEquipment(ent);
    gi.cprintf(ent, PRINT_HIGH, "Equipment: %s.\n",
               selection == SWORD_EQUIP_AXE ? "axe (shorter, wider, slower; secondary: defense)" :
               selection == SWORD_EQUIP_SWORD ? "sword (primary: timed melee; secondary: defense)" :
               selection == SWORD_EQUIP_UNARMED ? "unarmed (no attack yet)" : "stock weapon restored");
}

void G_UpdateSwordEquipment(edict_t *ent)
{
    gclient_t *client = ent->client;
    edict_t *held = NULL;
    vec3_t angles = { 0 }, forward, right, up;
    float sweep = 0, pitch = 0, body_pitch;

    if (!client)
        return;
    if (!client->sword_initialized && g_combatdefaults->value && g_swordequip->value && Sword_Active(ent)) {
        client->sword_initialized = true;
        client->sword_selection = SWORD_EQUIP_SWORD;
    }
    if (!G_SwordWeaponOverride(ent) || !g_swordequip->value || !Sword_Active(ent)) {
        G_ClearSwordEquipment(ent);
        return;
    }
    client->ps.gunindex = 0;
    client->weapon_sound = 0;
    ent->s.sound = 0;
    ent->s.modelindex2 = 0;
    client->ps.stats[STAT_HEATHEN_EQUIPMENT] = client->sword_selection == SWORD_EQUIP_AXE ? HEATHEN_EQUIP_AXE :
                                            G_MeleeEquipped(client->sword_selection) ? HEATHEN_EQUIP_SWORD : HEATHEN_EQUIP_UNARMED;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *prop = &g_edicts[i];
        if (!Sword_Owned(prop, ent))
            continue;
        if (client->sword_selection == SWORD_EQUIP_UNARMED || held)
            G_FreeEdict(prop);
        else
            held = prop;
    }
    Shield_Update(ent);
    if (client->sword_selection == SWORD_EQUIP_UNARMED)
        return;
    if (!held) {
        held = G_Spawn();
        held->classname = "heathen_sword_held";
        held->activator = ent;
        held->movetype = MOVETYPE_NONE;
        held->solid = SOLID_NOT;
        // Owner number is scoped to this fixed model, not a real skin index.
        held->s.skinnum = ent - g_edicts;
        held->s.modelindex = gi.modelindex(G_MeleeWeapon(client->sword_selection)->model);
    }
    angles[YAW] = client->v_angle[YAW];
    body_pitch = (client->v_angle[PITCH] > 180 ? client->v_angle[PITCH] - 360 : client->v_angle[PITCH]) / 3;
    pitch = body_pitch;
    if (client->melee_attack.active && !client->melee_attack.defense_cancelled) {
        const melee_test_attack_t *attack = &client->melee_attack;
        int age = level.framenum - attack->start_frame;
        float side = attack->reverse ? -1 : 1;
        const melee_weapon_t *weapon = G_MeleeWeapon(attack->weapon_selection);

        angles[YAW] = RAD2DEG(atan2f(attack->direction[1], attack->direction[0]));
        if (age < weapon->windup) {
            float windup = age / (float)(weapon->windup - 1);
            sweep = -side * (weapon->arc / 2 + 10 * windup);
            pitch = 30 + 25 * windup;
        } else if (age < weapon->contact_end) {
            float group = (age - weapon->windup) / 2.0f;
            sweep = side * weapon->arc * (-.375f + group * .75f);
            pitch = 80;
        } else {
            float recovery = Q_clipf((weapon->complete - age) / (float)(weapon->complete - weapon->contact_end), 0, 1);
            sweep = side * weapon->arc / 2 * recovery;
            pitch = 80 * recovery;
        }
        // Keep the visual stroke near the committed vertical aim too. This
        // still doesn't turn the rendered mesh into an authoritative hitbox.
        float stroke = pitch / 80;
        pitch += RAD2DEG(atan2f(-attack->direction[2],
                               hypotf(attack->direction[0], attack->direction[1]))) * stroke;
        pitch += body_pitch * (1 - stroke);
    }
    held->s.frame = client->melee_attack.active && !client->melee_attack.defense_cancelled ? 1 : client->sword_guard.held ? 2 : 0;
    if (held->s.frame == 2)
        pitch += 35;
    // Grip follows the current upper body even while blade facing is committed.
    vec3_t hand_angles = {
        body_pitch, client->v_angle[YAW], 0
    };
    AngleVectors(hand_angles, forward, right, up);
    VectorMA(ent->s.origin, 5, forward, held->s.origin);
    VectorMA(held->s.origin, 13, right, held->s.origin);
    VectorMA(held->s.origin, client->ps.pmove.pm_flags & PMF_DUCKED ? -16 : -8, up, held->s.origin);
    held->s.angles[YAW] = angles[YAW] + sweep;
    held->s.angles[PITCH] = pitch;
    held->s.angles[ROLL] = held->s.frame == 2 ? -40 : 0;
    gi.linkentity(held);
}
