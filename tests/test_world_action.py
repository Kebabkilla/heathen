"""One-shot shared map interactions, including real entity save codec."""
from pathlib import Path
import shutil
import unittest

import test_player_collision
from test_world_note import note_harness
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]

EXTRA = r'''
static edict_t *action(float x) {
 edict_t *e=G_Spawn();e->s.origin[0]=x;e->target="door";SP_misc_heathen_action(e);return e;
}
static void activate(edict_t *e) {
 arguments=2;words[0]="interact";words[1]="activate";G_ReadNoteCommand(e);
}
'''

class WorldActionTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_shared_once_visibility_range_and_reentrant_dispatch_both_abis(self):
        main = r'''
int main(void) {
 setup_note();edict_t *far=action(50), *near=action(20);
 blocked[near-edicts]=true;activate(&edicts[1]);
 assert(far->count==1 && near->count==0 && activations==1 && last_activator==&edicts[1]);
 blocked[near-edicts]=false;reenter=true;activate(&edicts[2]);
 assert(near->count==1 && activations==2 && last_activator==&edicts[2]);
 activate(&edicts[1]);assert(activations==2 && strstr(last_notice,"No available"));
 setup_note();near=action(80);startsolid=true;activate(&edicts[1]);assert(!activations);
 startsolid=false;allsolid=true;activate(&edicts[1]);assert(!activations);
 allsolid=false;near->s.origin[0]=80.01f;activate(&edicts[1]);assert(!activations);
 near->s.origin[0]=80;remove_action=true;activate(&edicts[1]);assert(activations==1 && !near->inuse);
 return 0;
}
'''
        for abi in (0, 1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+note_harness()+EXTRA+main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_invalid_spawn_player_and_command(self):
        self.compile_run(note_harness()+EXTRA+r'''
int main(void) {
 setup_note();edict_t *e=G_Spawn();SP_misc_heathen_action(e);assert(!e->inuse);
 e=G_Spawn();e->target="door";e->delay=1;SP_misc_heathen_action(e);assert(!e->inuse);
 e=G_Spawn();e->target="door";e->killtarget="other";SP_misc_heathen_action(e);assert(!e->inuse);
 e=G_Spawn();e->target="door";e->message="hi";SP_misc_heathen_action(e);assert(!e->inuse);
 e=G_Spawn();e->target="door";e->s.origin[0]=NAN;SP_misc_heathen_action(e);assert(!e->inuse);
 e=action(20);clients[0].resp.spectator=true;activate(&edicts[1]);assert(!activations && !e->count);
 clients[0].resp.spectator=false;arguments=3;words[1]="activate";words[2]="extra";G_ReadNoteCommand(&edicts[1]);
 assert(!activations && !e->count);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_save_restores_available_and_used_states_both_abis(self):
        save=(ROOT/'src/game/g_save.c').read_text()
        codec=save[save.index('#if USE_ZLIB'):save.index('static const save_field_t levelfields[]')]
        codec+=save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        support=r'''
static void *saved_strings[32];static int strings;
static void *tag_alloc(unsigned n,unsigned tag) {assert(strings<32);void *p=calloc(1,n);assert(p);saved_strings[strings++]=p;return p;}
static q_noreturn void save_error(const char *fmt,...) {abort();}
const gitem_t itemlist[1]={{0}};const save_ptr_t save_ptrs[1]={{0}};const int num_save_ptrs=0;
'''
        main=r'''
static void roundtrip(edict_t *e) {
 FILE *f=tmpfile();assert(f);write_fields(f,entityfields,e);rewind(f);
 memset(e,0,sizeof(*e));read_fields(f,entityfields,e);fclose(f);e->inuse=true;
}
int main(void) {
 setup_note();gi.TagMalloc=tag_alloc;gi.error=save_error;game.csr.max_edicts=80;
 edict_t *e=action(30);roundtrip(e);assert(Action_Valid(e));
 activate(&edicts[1]);assert(activations==1 && e->count==1);
 roundtrip(e);assert(!Action_Valid(e));activate(&edicts[2]);assert(activations==1);
 assert(!e->use && !e->touch && !e->think);
 for(int i=0;i<strings;i++)free(saved_strings[i]);return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+note_harness()+EXTRA+
                             '#include "'+str(ROOT/'src/game/g_ptrs.h')+'"\n'+support+codec+main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_native_target_dispatch(self):
        utils=(ROOT/'src/game/g_utils.c').read_text()
        source=note_harness()
        source=source.replace(extract_function(source, 'void G_UseTargets('), '')
        source += '\n'.join(extract_function(utils,name) for name in
                            ('edict_t *G_Find(', 'void Think_Delay(', 'void G_UseTargets('))
        source += EXTRA + r'''
static void target_use(edict_t *self,edict_t *other,edict_t *activator) {
 assert(other->count==1 && activator==&edicts[1]);activations++;
 G_ActivateActionCommand(activator);
}
int main(void) {
 setup_note();edict_t *marker=action(30),*target=G_Spawn();
 target->classname="test_target";target->targetname="door";target->use=target_use;
 activate(&edicts[1]);assert(marker->count==1 && activations==1);
 activate(&edicts[2]);assert(activations==1);return 0;
}
'''
        for abi in (0,1): self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+source)

    def test_wiring(self):
        self.assertIn('= misc_heathen_action :', (ROOT/'game.fgd').read_text())
        self.assertIn('{ "misc_heathen_action", SP_misc_heathen_action }', (ROOT/'src/game/g_spawn.c').read_text())
        self.assertEqual((ROOT/'mygame/q2pro.menu').read_text().count('cmd interact activate'),2)
        self.assertNotIn('G_ActivateActionCommand', (ROOT/'src/game/g_ptrs.c').read_text())

if __name__ == '__main__': unittest.main()
