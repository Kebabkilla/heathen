/* Map-authored shared, level-local flags and conditional target dispatch.
 * No campaign policy, rewards, new save fields, or client-side authority.
 * GPL-2.0-or-later.
 */
#include "g_local.h"

#define FLAG_CLASS "target_heathen_flag"
#define GATE_CLASS "target_heathen_gate"
#define GATE_MAX_DEPTH 16

/* The server runs target dispatch synchronously. This stack prevents target
 * cycles without storing transient recursion state in saved entity fields. */
static edict_t *gate_stack[GATE_MAX_DEPTH];
static int gate_depth;

void G_SetWorldFlag(edict_t *self, edict_t *other, edict_t *activator)
{
    (void)other;
    (void)activator;
    if (self->inuse && self->classname && !strcmp(self->classname, FLAG_CLASS) &&
        (self->count == 0 || self->count == 1))
        self->count = 1;
}

/*QUAKED target_heathen_flag (0.5 0.8 0.5) (-8 -8 -8) (8 8 8)
Shared level-local boolean, initially unset. A native use sets it permanently
for this level/save. Give it a unique targetname.
*/
void SP_target_heathen_flag(edict_t *ent)
{
    if (!ent->targetname || !*ent->targetname || ent->count != 0) {
        gi.dprintf("World flag needs a name and initial count 0; removed.\n");
        G_FreeEdict(ent);
        return;
    }
    ent->classname = FLAG_CLASS;
    ent->svflags |= SVF_NOCLIENT;
    ent->solid = SOLID_NOT;
    ent->movetype = MOVETYPE_NONE;
    ent->use = G_SetWorldFlag;
    gi.linkentity(ent);
}

void G_CheckWorldFlag(edict_t *self, edict_t *other, edict_t *activator)
{
    edict_t *found = NULL;
    (void)other;
    if (!self->inuse || !self->classname || strcmp(self->classname, GATE_CLASS) ||
        !self->pathtarget || !*self->pathtarget || !self->target || !*self->target ||
        self->message || self->killtarget || self->delay != 0 ||
        !activator || !activator->inuse || gate_depth >= GATE_MAX_DEPTH)
        return;
    for (int i = 0; i < gate_depth; i++)
        if (gate_stack[i] == self)
            return;
    for (int i = game.maxclients + 1; i < globals.num_edicts; i++) {
        edict_t *flag = &g_edicts[i];
        if (!flag->inuse || !flag->classname || strcmp(flag->classname, FLAG_CLASS) ||
            !flag->targetname || Q_stricmp(flag->targetname, self->pathtarget))
            continue;
        if (found)  /* Ambiguous authored names always fail closed. */
            return;
        found = flag;
    }
    if (!found || found->count != 1)
        return;
    gate_stack[gate_depth++] = self;
    G_UseTargets(self, activator);
    /* A target can remove or replace self; do not access the edict afterward. */
    gate_stack[--gate_depth] = NULL;
}

/*QUAKED target_heathen_gate (0.7 0.8 0.4) (-8 -8 -8) (8 8 8)
On native use, forward to target only while the named pathtarget flag is set.
*/
void SP_target_heathen_gate(edict_t *ent)
{
    if (!ent->targetname || !*ent->targetname || !ent->pathtarget || !*ent->pathtarget ||
        !ent->target || !*ent->target || ent->message || ent->killtarget || ent->delay != 0) {
        gi.dprintf("World flag gate needs name, flag and target; no message/delay/killtarget. Removed.\n");
        G_FreeEdict(ent);
        return;
    }
    ent->classname = GATE_CLASS;
    ent->svflags |= SVF_NOCLIENT;
    ent->solid = SOLID_NOT;
    ent->movetype = MOVETYPE_NONE;
    ent->use = G_CheckWorldFlag;
    gi.linkentity(ent);
}
