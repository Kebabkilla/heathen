/* Map-authored readable notes: server-owned, optional, no quest/reward state.
 * No saved callback pointers or new save fields. GPL-2.0-or-later.
 */
#include "g_local.h"

#define NOTE_CLASS "misc_heathen_note"
#define NOTE_RANGE 80
#define NOTE_MAX_TEXT 160

static bool Note_TextValid(const char *text)
{
    size_t length = 0;

    if (!text || !*text)
        return false;
    while (*text) {
        unsigned char ch = (unsigned char)*text++;
        if (ch < 32 || ch > 126 || ++length > NOTE_MAX_TEXT)
            return false;
    }
    return true;
}

static bool Note_PlayerValid(const edict_t *player)
{
    if (!player || !player->inuse || !player->client || !player->client->pers.connected ||
        player->client->resp.spectator || player->health <= 0 || player->deadflag ||
        !PM_PlayerMovement(player->client->ps.pmove.pm_type) || level.intermission_framenum)
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(player->s.origin[i]))
            return false;
    return true;
}

static bool Note_Valid(const edict_t *note)
{
    if (!note->inuse || note->client || !note->classname || strcmp(note->classname, NOTE_CLASS) ||
        !(note->svflags & SVF_NOCLIENT) || note->solid != SOLID_NOT ||
        note->movetype != MOVETYPE_NONE || !Note_TextValid(note->message))
        return false;
    for (int i = 0; i < 3; i++)
        if (!isfinite(note->s.origin[i]))
            return false;
    return true;
}

/*QUAKED misc_heathen_note (0.4 0.8 1) (-8 -8 -8) (8 8 8)
Invisible readable marker. Put it in open air near an authored sign or object.
"message" Printable ASCII, 1-160 characters. Read via World interaction menu.
*/
void SP_misc_heathen_note(edict_t *ent)
{
    for (int i = 0; i < 3; i++)
        if (!isfinite(ent->s.origin[i])) {
            gi.dprintf("Invalid readable note origin; removed.\n");
            G_FreeEdict(ent);
            return;
        }
    if (!Note_TextValid(ent->message)) {
        gi.dprintf("Readable note needs 1-160 printable ASCII characters; removed.\n");
        G_FreeEdict(ent);
        return;
    }
    ent->classname = NOTE_CLASS;
    ent->svflags |= SVF_NOCLIENT;
    ent->solid = SOLID_NOT;
    ent->movetype = MOVETYPE_NONE;
    gi.linkentity(ent);
}

void G_ReadNoteCommand(edict_t *player)
{
    edict_t *nearest = NULL;
    float distance = NOTE_RANGE * NOTE_RANGE;
    vec3_t eye;

    if (gi.argc() != 2 || Q_stricmp(gi.argv(1), "read")) {
        gi.cprintf(player, PRINT_HIGH, "Usage: cmd interact read\n");
        return;
    }
    if (!Note_PlayerValid(player))
        return;
    VectorCopy(player->s.origin, eye);
    eye[2] += player->viewheight;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *note = &g_edicts[i];
        trace_t sight;
        float d;

        if (!Note_Valid(note))
            continue;
        d = DistanceSquared(player->s.origin, note->s.origin);
        if (!isfinite(d) || d > distance)
            continue;
        sight = gi.trace(eye, NULL, NULL, note->s.origin, player, MASK_SHOT);
        if (sight.startsolid || sight.allsolid || sight.fraction < 1)
            continue;
        // Equal-distance markers keep the lower entity index deterministically.
        if (!nearest || d < distance) {
            nearest = note;
            distance = d;
        }
    }
    if (!nearest) {
        gi.centerprintf(player, "No visible note nearby.\n");
        return;
    }
    gi.centerprintf(player, "%s", nearest->message);
}
