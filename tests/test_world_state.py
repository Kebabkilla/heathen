"""Shared level flags and conditional native dispatch, using production C."""
from pathlib import Path
import shutil
import unittest

from test_camera_shoulder import extract_function
from test_world_note import note_harness
import test_player_collision

ROOT = Path(__file__).resolve().parents[1]


def harness():
    source = note_harness()
    source = source.replace(extract_function(source, 'void G_UseTargets('), '')
    shared = (ROOT/'src/shared/shared.c').read_text()
    source = source.replace('int Q_strcasecmp(const char *a,const char *b) { return strcmp(a,b); }',
                            extract_function(shared, 'int Q_strcasecmp('))
    utils = (ROOT/'src/game/g_utils.c').read_text()
    source += '\n'.join(extract_function(utils, name) for name in
                        ('edict_t *G_Find(', 'void Think_Delay(', 'void G_UseTargets('))
    source += (ROOT/'src/game/g_world_state.c').read_text().replace('#include "g_local.h"', '')
    source += r'''
static edict_t *flag(const char *name) {
 edict_t *e=G_Spawn();e->targetname=(char *)name;SP_target_heathen_flag(e);return e;
}
static edict_t *gate(const char *name,const char *required,const char *target) {
 edict_t *e=G_Spawn();e->targetname=(char *)name;e->pathtarget=(char *)required;
 e->target=(char *)target;SP_target_heathen_gate(e);return e;
}
static void result_use(edict_t *self,edict_t *other,edict_t *activator) {
 assert(self->inuse && other->inuse && activator->inuse);activations++;last_activator=activator;
}
'''
    return source


class WorldStateTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_native_action_flag_and_repeatable_gate_shared_both_abis(self):
        main = r'''
int main(void) {
 setup_note();edict_t *f=flag("farm_done"),*g=gate("gate","FARM_DONE","result");
 edict_t *out=G_Spawn();out->classname="test_result";out->targetname="result";out->use=result_use;
 g->use(g,NULL,&edicts[1]);assert(!activations && !f->count);
 edict_t *a=G_Spawn();a->s.origin[0]=30;a->target="farm_done";SP_misc_heathen_action(a);
 arguments=2;words[1]="activate";G_ReadNoteCommand(&edicts[1]);
 assert(f->count==1 && a->count==1 && !activations);
 g->use(g,NULL,&edicts[2]);assert(activations==1 && last_activator==&edicts[2]);
 g->use(g,NULL,&edicts[1]);assert(activations==2 && last_activator==&edicts[1]);
 f->use(f,NULL,&edicts[2]);assert(f->count==1);
 edict_t *dup=flag("FARM_DONE");dup->count=1;g->use(g,NULL,&edicts[1]);assert(activations==2);
 G_FreeEdict(dup);f->count=2;g->use(g,NULL,&edicts[1]);assert(activations==2);
 f->count=1;g->use(g,NULL,NULL);assert(activations==2);
 return 0;
}
'''
        for abi in (0,1): self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+harness()+main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_invalid_spawns_and_native_cycle(self):
        self.compile_run(harness()+r'''
int main(void) {
 setup_note();edict_t *e=G_Spawn();SP_target_heathen_flag(e);assert(!e->inuse);
 e=G_Spawn();e->targetname="f";e->count=1;SP_target_heathen_flag(e);assert(!e->inuse);
 e=G_Spawn();e->targetname="g";e->pathtarget="f";e->target="g";e->delay=1;
 SP_target_heathen_gate(e);assert(!e->inuse);
 e=G_Spawn();e->targetname="g";e->pathtarget="f";e->target="g";e->message="bad";
 SP_target_heathen_gate(e);assert(!e->inuse);
 edict_t *f=flag("f"),*g=gate("g","f","g");f->use(f,NULL,&edicts[1]);
 g->use(g,NULL,&edicts[1]);assert(gate_depth==0 && f->count==1);
 g->target="result";edict_t *out=G_Spawn();out->classname="out";out->targetname="result";out->use=result_use;
 g->use(g,NULL,&edicts[1]);assert(activations==1 && gate_depth==0);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_gate_chains_depth_limit_and_removal_during_dispatch(self):
        self.compile_run(harness()+r'''
static void remove_gate(edict_t *self,edict_t *other,edict_t *activator) {G_FreeEdict(other);}
int main(void) {
 setup_note();edict_t *f=flag("f");f->use(f,NULL,&edicts[1]);
 char names[17][16];edict_t *gates[17];
 for(int i=0;i<17;i++)snprintf(names[i],sizeof(names[i]),"gate_%d",i);
 for(int i=0;i<17;i++)gates[i]=gate(names[i],"f",i==16?"result":names[i+1]);
 edict_t *out=G_Spawn();out->classname="out";out->targetname="result";out->use=result_use;
 gates[0]->use(gates[0],NULL,&edicts[1]);assert(!activations && gate_depth==0);
 gates[15]->target="result";gates[0]->use(gates[0],NULL,&edicts[2]);
 assert(activations==1 && last_activator==&edicts[2] && gate_depth==0);
 gates[15]->target="gate_0";gates[0]->use(gates[0],NULL,&edicts[1]);
 assert(activations==1 && gate_depth==0);
 out->use=remove_gate;gates[0]->target="result";gates[0]->use(gates[0],NULL,&edicts[1]);
 assert(!gates[0]->inuse && gate_depth==0);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_save_codec_preserves_flag_gate_and_callbacks_both_abis(self):
        save=(ROOT/'src/game/g_save.c').read_text()
        codec=save[save.index('#if USE_ZLIB'):save.index('static const save_field_t levelfields[]')]
        codec+=save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        support=r'''
static void *saved_strings[64];static int strings;
static void *tag_alloc(unsigned n,unsigned tag) {assert(strings<64);void *p=calloc(1,n);assert(p);saved_strings[strings++]=p;return p;}
static q_noreturn void save_error(const char *fmt,...) {abort();}
const gitem_t itemlist[1]={{0}};
const save_ptr_t save_ptrs[606]={[604]={P_use,G_SetWorldFlag},[605]={P_use,G_CheckWorldFlag}};
const int num_save_ptrs=606;
'''
        main=r'''
static void roundtrip(edict_t *e) {
 FILE *f=tmpfile();assert(f);write_fields(f,entityfields,e);rewind(f);
 memset(e,0,sizeof(*e));read_fields(f,entityfields,e);fclose(f);e->inuse=true;
}
int main(void) {
 setup_note();gi.TagMalloc=tag_alloc;gi.error=save_error;game.csr.max_edicts=80;
 edict_t *f=flag("f"),*g=gate("g","f","result");
 edict_t *out=G_Spawn();out->classname="out";out->targetname="result";out->use=result_use;
 roundtrip(f);roundtrip(g);assert(!f->count && f->use==G_SetWorldFlag && g->use==G_CheckWorldFlag);
 g->use(g,NULL,&edicts[1]);assert(!activations);
 f->use(f,NULL,&edicts[2]);roundtrip(f);roundtrip(g);
 assert(f->count==1 && f->use==G_SetWorldFlag && g->use==G_CheckWorldFlag);
 g->use(g,NULL,&edicts[1]);assert(activations==1);
 for(int i=0;i<strings;i++)free(saved_strings[i]);return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+harness()+
                             '#include "'+str(ROOT/'src/game/g_ptrs.h')+'"\n'+support+codec+main)

    def test_wiring(self):
        for name in ('flag', 'gate'):
            self.assertIn('= target_heathen_'+name+' :', (ROOT/'game.fgd').read_text())
            self.assertIn('{ "target_heathen_'+name+'", SP_target_heathen_'+name+' }',
                          (ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn("'src/game/g_world_state.c'",(ROOT/'meson.build').read_text())

if __name__ == '__main__': unittest.main()
