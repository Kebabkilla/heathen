"""Map-authored read-only interaction: server range, visibility, saves and co-op."""
from pathlib import Path
import shutil
import unittest

import test_player_collision
import test_supplies

ROOT = Path(__file__).resolve().parents[1]


def note_harness():
    source = test_supplies.supplies_harness()
    source += '\nint Q_strcasecmp(const char *a,const char *b) { return strcmp(a,b); }\n'
    source += (ROOT/'src/game/g_interaction.c').read_text().replace('#include "g_local.h"', '')
    source += r'''
static int activations; static edict_t *last_activator; static bool reenter, remove_action;
void G_UseTargets(edict_t *e, edict_t *activator) {
 assert(e->count==1 && !strcmp(e->target, "door")); activations++; last_activator=activator;
 if(reenter) G_ActivateActionCommand(activator);
 if(remove_action) G_FreeEdict(e);
}
'''
    source += r'''
static bool blocked[80], startsolid, allsolid;
static trace_t q_gameabi note_trace(const vec3_t a,const vec3_t lo,const vec3_t hi,
                                    const vec3_t b,edict_t *ignore,int mask) {
 trace_t t={0};assert(mask==MASK_SHOT && !lo && !hi && ignore->client);
 t.fraction=1;t.startsolid=startsolid;t.allsolid=allsolid;
 for(int i=11;i<80;i++) if(edicts[i].inuse && VectorCompare(edicts[i].s.origin,b) && blocked[i]) t.fraction=.5f;
 return t;
}
static void note_debug(const char *format, ...) {}
static void setup_note(void) {
 prepare();gi.trace=note_trace;gi.dprintf=note_debug;memset(blocked,0,sizeof(blocked));startsolid=allsolid=false;activations=0;last_activator=NULL;reenter=remove_action=false;
}
static edict_t *note(float x, const char *message) {
 edict_t *e=G_Spawn();e->s.origin[0]=x;e->message=(char *)message;SP_misc_heathen_note(e);return e;
}
static void read_note(edict_t *e) {arguments=2;words[0]="interact";words[1]="read";G_ReadNoteCommand(e);}
'''
    return source


class WorldNoteTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_spawn_read_nearest_visible_and_two_players_both_abis(self):
        main = r'''
int main(void) {
 setup_note();edict_t *far=note(40,"Far sign"),*near=note(20,"Home is 100% safe.");
 assert(Note_Valid(near) && near->solid==SOLID_NOT && (near->svflags&SVF_NOCLIENT));
 assert(!near->touch && !near->use && !near->think && !near->s.modelindex);
 read_note(&edicts[1]);assert(!strcmp(last_notice,"Home is 100% safe."));
 read_note(&edicts[2]);assert(!strcmp(last_notice,"Far sign"));
 blocked[near-edicts]=true;read_note(&edicts[1]);assert(!strcmp(last_notice,"Far sign"));
 blocked[far-edicts]=true;read_note(&edicts[1]);assert(strstr(last_notice,"No visible note"));
 assert(far->inuse && near->inuse && bag_allocations==2 && !bag_frees);
 return 0;
}
'''
        for abi in (0, 1): self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+note_harness()+main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_invalid_text_origin_range_vision_and_malformed_commands(self):
        self.compile_run(note_harness()+r'''
int main(void) {
 setup_note();edict_t *bad=note(0,"");assert(!bad->inuse);
 bad=note(0,"bad\ntext");assert(!bad->inuse);bad=note(0,"bad\177text");assert(!bad->inuse);
 char longtext[162];memset(longtext,'x',161);longtext[161]=0;
 bad=note(0,longtext);assert(!bad->inuse);longtext[160]=0;
 edict_t *e=note(80,longtext);assert(Note_Valid(e));read_note(&edicts[1]);assert(strlen(last_notice)==160);
 e->s.origin[0]=80.01f;read_note(&edicts[1]);assert(strstr(last_notice,"No visible note"));
 e->s.origin[0]=40;startsolid=true;read_note(&edicts[1]);assert(strstr(last_notice,"No visible note"));
 startsolid=false;allsolid=true;read_note(&edicts[1]);assert(strstr(last_notice,"No visible note"));
 allsolid=false;int n=notices;arguments=3;words[1]="read";words[2]="11";G_ReadNoteCommand(&edicts[1]);assert(notices==n);
 arguments=2;words[1]="read 11";G_ReadNoteCommand(&edicts[1]);assert(notices==n);
 e->s.origin[0]=NAN;read_note(&edicts[1]);assert(strstr(last_notice,"No visible note"));
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_invalid_players_and_reads_have_no_gameplay_side_effects(self):
        self.compile_run(note_harness()+r'''
int main(void) {
 for(int reason=0;reason<9;reason++) {
  setup_note();note(40,"Read only");
  if(reason==0)edicts[1].inuse=false;
  if(reason==1)clients[0].pers.connected=false;
  if(reason==2)clients[0].resp.spectator=true;
  if(reason==3)edicts[1].health=0;
  if(reason==4)edicts[1].deadflag=DEAD_DEAD;
  if(reason==5)clients[0].ps.pmove.pm_type=PM_DEAD;
  if(reason==6)level.intermission_framenum=1;
  if(reason==7)edicts[1].s.origin[1]=NAN;
  if(reason==8)edicts[1].client=NULL;
  int before=notices;read_note(&edicts[1]);assert(before==notices);
 }
 setup_note();edict_t *e=note(30,"Read only");clients[0].pers.healing_draughts=3;
 gclient_t original=clients[0];edict_t before=*e;
 for(int i=0;i<10;i++)read_note(&edicts[1]);
 assert(!memcmp(&original,&clients[0],sizeof(original)) && !memcmp(&before,e,sizeof(before)));
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_existing_entity_save_codec_restores_text_and_marker_both_abis(self):
        save=(ROOT/'src/game/g_save.c').read_text()
        codec=save[save.index('#if USE_ZLIB'):save.index('static const save_field_t levelfields[]')]
        codec+=save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        support=r'''
static void *saved_strings[16];static int strings;
static void *tag_alloc(unsigned n,unsigned tag) {assert(strings<16);void *p=calloc(1,n);assert(p);saved_strings[strings++]=p;return p;}
static q_noreturn void save_error(const char *fmt,...) {abort();}
const gitem_t itemlist[1]={{0}};const save_ptr_t save_ptrs[1]={{0}};const int num_save_ptrs=0;
'''
        main=r'''
int main(void) {
 setup_note();gi.TagMalloc=tag_alloc;gi.error=save_error;game.csr.max_edicts=80;
 edict_t *e=note(35,"Saved readable text");FILE *f=tmpfile();assert(f);
 write_fields(f,entityfields,e);rewind(f);memset(e,0,sizeof(*e));read_fields(f,entityfields,e);fclose(f);e->inuse=true;
 assert(Note_Valid(e) && !e->use && !e->touch && !e->think);
 read_note(&edicts[1]);assert(!strcmp(last_notice,"Saved readable text"));
 for(int i=0;i<strings;i++)free(saved_strings[i]);return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+note_harness()+
                             '#include "'+str(ROOT/'src/game/g_ptrs.h')+'"\n'+support+codec+main)

    def test_wiring_and_no_change_to_save_schema(self):
        self.assertIn('= misc_heathen_note :', (ROOT/'game.fgd').read_text())
        self.assertIn('{ "misc_heathen_note", SP_misc_heathen_note }', (ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn("'src/game/g_interaction.c'", (ROOT/'meson.build').read_text())
        self.assertIn('G_ReadNoteCommand(ent);', (ROOT/'src/game/g_cmds.c').read_text())
        self.assertEqual((ROOT/'mygame/q2pro.menu').read_text().count('cmd interact read'),2)
        self.assertNotIn('G_ReadNoteCommand', (ROOT/'src/game/g_ptrs.c').read_text())


if __name__ == '__main__':
    unittest.main()
