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
    character->might = Q_clip(character->might, 0, CHARACTER_MAX_RANK);
    character->fortitude = Q_clip(character->fortitude, 0, CHARACTER_MAX_RANK);
    character->technique = Q_clip(character->technique, 0, CHARACTER_MAX_RANK);
    if (character->might + character->fortitude + character->technique > G_CharacterLevel(character) - 1)
        character->might = character->fortitude = character->technique = 0;
}

static bool Character_Player(const edict_t *ent)
{
    if (!ent || !ent->inuse || !ent->client || !ent->client->pers.connected ||
        ent->health <= 0 || ent->deadflag || ent->client->resp.spectator ||
        ent->client->ps.pmove.pm_type != PM_NORMAL || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i]) || !isfinite(ent->client->v_angle[i]))
            return false;
    return true;
}

static int Character_Points(const heathen_character_t *character)
{
    return G_CharacterLevel(character) - 1 - character->might - character->fortitude - character->technique;
}

void G_UpdateCharacter(edict_t *ent)
{
    heathen_character_t *character = &ent->client->pers.character;
    int level;

    G_ValidateCharacter(character);
    for (int i = STAT_HEATHEN_CHARACTER; i <= STAT_HEATHEN_POINTS; i++)
        ent->client->ps.stats[i] = 0;
    if (!g_progression->value || !ent->client->pers.connected || ent->client->resp.spectator)
        return;
    level = G_CharacterLevel(character);
    ent->client->ps.stats[STAT_HEATHEN_CHARACTER] = HEATHEN_CLASS_BASE + character->class_id;
    ent->client->ps.stats[STAT_HEATHEN_LEVEL] = level;
    ent->client->ps.stats[STAT_HEATHEN_XP] = character->xp;
    ent->client->ps.stats[STAT_HEATHEN_NEXT_XP] = level < CHARACTER_MAX_LEVEL ? 50 * level * (level + 1) : 0;
    ent->client->ps.stats[STAT_HEATHEN_POINTS] = Character_Points(character);
}

static void Character_Status(edict_t *ent)
{
    const heathen_character_t *character = &ent->client->pers.character;
    int level = G_CharacterLevel(character);

    gi.centerprintf(ent, "%s - level %d\nXP %d / %d | free points %d\nMight %d | Fortitude %d | Technique %d\nClass ability kits are not implemented yet.\n",
                    Character_ClassName(character->class_id), level, character->xp,
                    level < CHARACTER_MAX_LEVEL ? 50 * level * (level + 1) : CHARACTER_MAX_XP,
                    Character_Points(character), character->might, character->fortitude, character->technique);
}

void G_CharacterCommand(edict_t *ent)
{
    heathen_character_t *character;
    const char *action = gi.argv(1), *choice = gi.argv(2);
    int id = 0, *rank = NULL;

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
    if (gi.argc() != 3 || (strcmp(action, "class") && strcmp(action, "skill"))) {
        gi.cprintf(ent, PRINT_HIGH, "Usage: cmd character status | class warrior|rogue|mage | skill might|fortitude|technique\n");
        return;
    }
    if (!Character_Player(ent) || ent->client->melee_attack.active || (ent->client->buttons & BUTTON_USE)) {
        gi.centerprintf(ent, "Finish recovery and lower guard before character changes.\n");
        return;
    }
    if (!strcmp(action, "class")) {
        id = !strcmp(choice, "warrior") ? 1 : !strcmp(choice, "rogue") ? 2 : !strcmp(choice, "mage") ? 3 : 0;
        if (!id || character->xp) {
            gi.centerprintf(ent, "Choose Warrior, Rogue or Mage before earning XP.\nClass does not reset progress or grant a new kit.\n");
            return;
        }
        character->class_id = id;
    } else {
        if (!strcmp(choice, "might")) rank = &character->might;
        else if (!strcmp(choice, "fortitude")) rank = &character->fortitude;
        else if (!strcmp(choice, "technique")) rank = &character->technique;
        if (!rank || Character_Points(character) <= 0 || *rank >= CHARACTER_MAX_RANK) {
            gi.centerprintf(ent, "Need a free skill point and a rank below 5.\nMight / Fortitude / Technique only.\n");
            return;
        }
        (*rank)++;
    }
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
        gi.cprintf(player, PRINT_HIGH, "Character: +%d XP, total %d, level %d, free points %d.\n",
                   award, character->xp, G_CharacterLevel(character), Character_Points(character));
        if (G_CharacterLevel(character) > old_level)
            gi.centerprintf(player, "LEVEL %d - skill point earned!\nEscape > Character to spend.\n", G_CharacterLevel(character));
    }
}

static heathen_character_t Character_Read(const edict_t *ent)
{
    heathen_character_t character = { 0 };

    if (ent && ent->client && g_progression->value)
        character = ent->client->pers.character;
    G_ValidateCharacter(&character);
    return character;
}

int G_CharacterSwordDamage(const edict_t *ent, int base)
{
    heathen_character_t character = Character_Read(ent);
    return base + 2 * character.might;
}

int G_CharacterIncomingDamage(const edict_t *ent, int base)
{
    heathen_character_t character = Character_Read(ent);
    return max(1, base - character.fortitude);
}

int G_CharacterParryFrames(const edict_t *ent)
{
    heathen_character_t character = Character_Read(ent);
    return BASE_FRAMERATE - character.technique;
}
