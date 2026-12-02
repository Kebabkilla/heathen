/* Host-owned character progression foundation. GPL-2.0-or-later.
 * Session/host-save persistence only: no accounts or client XP claims.
 */
#include "g_local.h"

static const char *Character_ClassName(int id)
{
    switch (id) {
    case 2: return "Rogue";
    case 3: return "Mage";
    default: return "Warrior";
    }
}

int G_CharacterLevel(const heathen_character_t *character)
{
    int level = 1;
    int xp = Q_clip(character->xp, 0, CHARACTER_MAX_XP);

    while (level < CHARACTER_MAX_LEVEL && xp >= 50 * level * (level + 1))
        level++;
    return level;
}

void G_ValidateCharacter(heathen_character_t *character)
{
    if (character->class_id < 1 || character->class_id > 3)
        character->class_id = 1;
    character->xp = Q_clip(character->xp, 0, CHARACTER_MAX_XP);
}

static bool Character_Player(const edict_t *ent)
{
    if (!ent || !ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->health <= 0 || ent->deadflag || ent->client->resp.spectator ||
        !PM_PlayerMovement(ent->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

void G_UpdateCharacter(edict_t *ent)
{
    heathen_character_t *character = &ent->client->pers.character;
    int level;

    G_ValidateCharacter(character);
    for (int i = STAT_HEATHEN_CHARACTER; i <= STAT_HEATHEN_RESERVED; i++)
        ent->client->ps.stats[i] = 0;
    if (!g_progression->value || !ent->client->pers.connected || ent->client->resp.spectator)
        return;
    level = G_CharacterLevel(character);
    ent->client->ps.stats[STAT_HEATHEN_CHARACTER] = HEATHEN_CLASS_BASE + character->class_id;
    ent->client->ps.stats[STAT_HEATHEN_LEVEL] = level;
    ent->client->ps.stats[STAT_HEATHEN_XP] = character->xp;
    ent->client->ps.stats[STAT_HEATHEN_NEXT_XP] = level < CHARACTER_MAX_LEVEL ? 50 * level * (level + 1) : 0;
}

// No offline/dead/spectator catch-up. Only the small passive floor is free;
// changing class/equipment cannot refill either saved pool to its capacity.
void G_UpdateMageResources(edict_t *ent)
{
    mage_resources_t *resources = &ent->client->pers.mage_resources;
    int *tick = &ent->client->mage_resource_tick;

    ent->client->ps.stats[STAT_HEATHEN_RESOURCES] = 0;
    ent->client->ps.stats[STAT_HEATHEN_MANA] = 0;
    ent->client->ps.stats[STAT_HEATHEN_CONC] = 0;
    G_ValidateMageResources(resources);
    if (!g_progression->value || !Character_Player(ent) || ent->client->pers.character.class_id != 3) {
        *tick = 0;
        return;
    }
    if (!*tick || level.framenum < *tick - BASE_FRAMERATE)
        *tick = level.framenum + BASE_FRAMERATE;
    if (level.framenum >= *tick) {
        if (resources->mana < MAGE_RESOURCE_FLOOR)
            resources->mana++;
        if (resources->concentration < MAGE_RESOURCE_FLOOR)
            resources->concentration++;
        *tick = level.framenum + BASE_FRAMERATE;
    }
    ent->client->ps.stats[STAT_HEATHEN_RESOURCES] = HEATHEN_MAGE_RESOURCES;
    ent->client->ps.stats[STAT_HEATHEN_MANA] = resources->mana;
    ent->client->ps.stats[STAT_HEATHEN_CONC] = resources->concentration;
}

static void Character_Status(edict_t *ent)
{
    const heathen_character_t *character = &ent->client->pers.character;
    int level = G_CharacterLevel(character);

    gi.centerprintf(ent, "%s - level %d\nXP %d / %d\n"
                    "Temporary stat ranks have been removed.\n"
                    "Skill trees and passive bonuses are future work.\n",
                    Character_ClassName(character->class_id), level, character->xp,
                    level < CHARACTER_MAX_LEVEL ? 50 * level * (level + 1) : CHARACTER_MAX_XP);
}

void G_CharacterCommand(edict_t *ent)
{
    heathen_character_t *character;
    const char *action = gi.argv(1), *choice = gi.argv(2);
    int id;

    if (!ent->client || !ent->client->pers.connected)
        return;
    if (!g_progression->value) {
        gi.centerprintf(ent, "Character progression disabled.\nHost: set g_progression 1\n");
        return;
    }
    character = &ent->client->pers.character;
    G_ValidateCharacter(character);
    if (gi.argc() == 1 || (gi.argc() == 2 && !strcmp(action, "status"))) {
        Character_Status(ent);
        return;
    }
    if (gi.argc() == 2 && !strcmp(action, "skills")) {
        gi.centerprintf(ent, "FUTURE SKILL TREE PLAN\n"
                        "Basic skills at the top; advanced skills below.\n"
                        "Every 3 points spent in a tree: a passive bonus.\n"
                        "Trees, bonus choices and values are not implemented.\n");
        return;
    }
    if (gi.argc() == 3 && !strcmp(action, "trial")) {
        sword_guard_t *guard = &ent->client->sword_guard;
        int defender = -1, acrobatics = -1;

        if (!Character_Player(ent) || ent->client->melee_attack.active ||
            ent->client->ps.pmove.pm_type != PM_NORMAL || guard->held ||
            guard->ready_frame > level.framenum || guard->evade_ready_frame > level.framenum ||
            guard->repulse_ready_frame > level.framenum || guard->bash_until > level.framenum ||
            guard->bash_window_until > level.framenum || ent->client->grenade_framenum ||
            ent->client->weaponstate == WEAPON_FIRING) {
            gi.centerprintf(ent, "Finish recovery, refill dodge charges and lower block before test changes.\n");
            return;
        }
        if (character->class_id == 1) {
            if (!strcmp(choice, "block")) defender = 0;
            else if (!strcmp(choice, "parry")) defender = 1;
            else if (!strcmp(choice, "bash")) defender = 2;
        } else if (character->class_id == 2) {
            if (!strcmp(choice, "locked")) acrobatics = 0;
            else if (!strcmp(choice, "dodge1")) acrobatics = 1;
            else if (!strcmp(choice, "dodge2")) acrobatics = 2;
            else if (!strcmp(choice, "dodge3")) acrobatics = 3;
        }
        if (defender < 0 && acrobatics < 0) {
            gi.centerprintf(ent, "SKILL GAMEPLAY TEST - free, not purchases\n"
                            "Warrior: block / parry / bash (includes Parry)\n"
                            "Rogue: locked / dodge1 / dodge2 / dodge3\n"
                            "Choose your class first. No Mage trial skills yet.\n");
            return;
        }
        if (defender >= 0) ent->client->skill_trial.defender = defender;
        if (acrobatics >= 0) {
            ent->client->skill_trial.acrobatics = acrobatics;
            guard->dodge_initialized = false;
        }
        gi.centerprintf(ent, "SKILL GAMEPLAY TEST: %s\nFree selection; no XP or points spent.\n"
                        "Resets on respawn, map change or load.\n", choice);
        return;
    }
    if (gi.argc() != 3 || strcmp(action, "class")) {
        gi.cprintf(ent, PRINT_HIGH, "Usage: cmd character status|skills | class warrior|rogue|mage | trial choice\n");
        return;
    }
    if (!Character_Player(ent)) {
        gi.centerprintf(ent, "Character changes require a living, active player.\nStatus remains available after loading.\n");
        return;
    }
    if (ent->client->melee_attack.active || ent->client->ps.pmove.pm_type == PM_HEATHEN_ROLL ||
        ent->client->sword_guard.bash_until > level.framenum ||
        ent->client->sword_guard.evade_ready_frame > level.framenum ||
        (ent->client->buttons & BUTTON_USE)) {
        gi.centerprintf(ent, "Finish recovery and lower guard before character changes.\n");
        return;
    }
    id = !strcmp(choice, "warrior") ? 1 : !strcmp(choice, "rogue") ? 2 : !strcmp(choice, "mage") ? 3 : 0;
    if (!id) {
        gi.centerprintf(ent, "Class choices: Warrior / Rogue / Mage.\n");
        return;
    }
    if (id != character->class_id && character->xp) {
        gi.centerprintf(ent, "Class locked: you have earned XP.\nYour saved class is %s. Loading does not reset it.\n", Character_ClassName(character->class_id));
        return;
    }
    character->class_id = id;
    G_UpdateCharacter(ent);
    Character_Status(ent);
}

void G_CharacterKilled(edict_t *target, edict_t *attacker)
{
    if (!g_progression->value || !g_sentinels->value || !target || !target->inuse ||
        target->client || !target->classname || strcmp(target->classname, "monster_heathen_sentinel") ||
        target->health > 0 || target->count || !Character_Player(attacker))
        return;
    for (int i = 0; i < 3; i++)
        if (!isfinite(target->s.origin[i]))
            return;
    target->count = 1; // Saved sentinel-only death receipt, before any free/reuse.
    G_DropSentinelLoot(target);
    for (int i = 1; i <= game.maxclients; i++) {
        edict_t *player = &g_edicts[i];
        heathen_character_t *character;
        trace_t sight;
        int old_level, award;

        if (!Character_Player(player) || DistanceSquared(player->s.origin, target->s.origin) > 512 * 512)
            continue;
        // BSP occlusion, not an owned-entity exemption or a camera visibility claim.
        sight = gi.trace(target->s.origin, NULL, NULL, player->s.origin, target, MASK_SOLID);
        if (sight.startsolid || sight.allsolid || sight.fraction < 1)
            continue;
        character = &player->client->pers.character;
        G_ValidateCharacter(character);
        old_level = G_CharacterLevel(character);
        award = min(50, CHARACTER_MAX_XP - character->xp);
        character->xp += award;
        G_UpdateCharacter(player);
        gi.cprintf(player, PRINT_HIGH, "Character: +%d XP, total %d, level %d.\n",
                   award, character->xp, G_CharacterLevel(character));
        if (G_CharacterLevel(character) > old_level)
            gi.centerprintf(player, "LEVEL %d\nSkill-tree progression is not implemented yet.\n", G_CharacterLevel(character));
    }
}
