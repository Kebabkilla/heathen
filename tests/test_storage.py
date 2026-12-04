"""Server-owned shared storage: conservation, visibility, gating and save codec."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_exterior_map
import test_exploration_map
import test_player_collision
import test_supplies
from test_prop_hulls import hulls

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'mygame/maps/tpp_camp.map'


def storage_harness():
    source=test_supplies.supplies_harness()
    source=source.replace('assert(!strcmp(name,"models/heathen_loot/model.md2"));',
                          'assert(!strcmp(name,"models/heathen_loot/model.md2") || !strcmp(name,"models/heathen_crate/model.md2"));')
    source+=(ROOT/'src/game/g_storage.c').read_text().replace('#include "g_local.h"','')
    source+=r'''
static bool storage_hidden[80],storage_start,storage_all;
static trace_t q_gameabi storage_trace(const vec3_t a,const vec3_t lo,const vec3_t hi,
                                     const vec3_t b,edict_t *ignore,int mask) {
 if(mask!=MASK_SHOT)return loot_trace(a,lo,hi,b,ignore,mask);
 trace_t t={0};queries++;assert(!lo && !hi && ignore->client);t.fraction=1;
 for(int i=3;i<80;i++)if(Storage_Chest(&edicts[i]) && edicts[i].s.origin[0]==b[0] && edicts[i].s.origin[1]==b[1]) {
  t.fraction=.5f;t.ent=storage_hidden[i]?edicts:&edicts[i];break;
 }
 t.startsolid=storage_start;t.allsolid=storage_all;return t;
}
static void setup(void) {
 prepare();memset(storage_hidden,0,sizeof(storage_hidden));storage_start=storage_all=false;
 gi.trace=storage_trace;
}
static edict_t *chest(void) {
 edict_t *e=G_Spawn();e->count=999;e->s.angles[YAW]=45;e->s.origin[0]=40;
 SP_misc_heathen_storage(e);return e;
}
static void storage(edict_t *e,const char *action) {
 arguments=2;words[0]="storage";words[1]=action;G_StorageCommand(e);
}
'''
    return source


class StorageTests(unittest.TestCase):
    compile_run=test_player_collision.PlayerCollisionTests.compile_run

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_spawn_empty_inspect_and_shared_single_claim_conservation_both_abis(self):
        main=r'''
int main(void) {
 setup();edict_t *e=chest();assert(Storage_Chest(e) && e->count==0 && !e->s.angles[YAW]);
 assert(e->x.scale==1 && e->s.modelindex==77 && !e->think && !e->use && !e->touch && !e->die);
 storage(&edicts[1],"inspect");assert(strstr(last_notice,"stored: 0") && !e->count);
 storage(&edicts[1],"take");storage(&edicts[1],"deposit");assert(!e->count);
 clients[0].pers.healing_draughts=1;
 int hp=edicts[1].health,xp=clients[0].pers.character.xp,alloc=bag_allocations,freed=bag_frees;
 storage(&edicts[1],"deposit");assert(e->count==1 && !clients[0].pers.healing_draughts);
 storage(&edicts[2],"take");storage(&edicts[1],"take");
 assert(!e->count && clients[1].pers.healing_draughts==1 && !clients[0].pers.healing_draughts);
 for(int i=0;i<1000;i++) {
  storage(&edicts[1+(i%2)],i%3?"take":"deposit");
  assert(e->count+clients[0].pers.healing_draughts+clients[1].pers.healing_draughts==1);
 }
 assert(edicts[1].health==hp && clients[0].pers.character.xp==xp);
 assert(bag_allocations==alloc && bag_frees==freed && e->inuse);
 return 0;
}
'''
        for abi in (0,1):self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+storage_harness()+main)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_caps_overflow_invalid_requests_and_no_refill_or_callback(self):
        self.compile_run(storage_harness()+r'''
int main(void) {
 setup();edict_t *e=chest();e->count=1;clients[0].pers.healing_draughts=HEATHEN_DRAUGHT_CAP;
 storage(&edicts[1],"take");assert(e->count==1 && clients[0].pers.healing_draughts==HEATHEN_DRAUGHT_CAP);
 e->count=INT_MAX;storage(&edicts[1],"deposit");assert(e->count==INT_MAX && clients[0].pers.healing_draughts==9);
 clients[0].pers.healing_draughts=0;storage(&edicts[1],"take");
 assert(e->count==INT_MAX-1 && clients[0].pers.healing_draughts==1);
 for(int i=0;i<4;i++) {
  words[0]="storage";words[1]=i==0?"give":i==1?"take 999":i==2?"take":"deposit";
  arguments=i<2?2:3;words[2]="999";G_StorageCommand(&edicts[1]);
  assert(e->count==INT_MAX-1 && clients[0].pers.healing_draughts==1);
 }
 // Gate toggles do not erase stored supplies or bypass inventory bounds.
 loot_gate.value=0;storage(&edicts[1],"take");assert(e->count==INT_MAX-1);
 loot_gate.value=1;storage(&edicts[1],"inspect");assert(e->count==INT_MAX-1);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_nearest_visible_chest_self_hit_occlusion_distance_and_malformed_state(self):
        self.compile_run(storage_harness()+r'''
int main(void) {
 setup();edict_t *e=chest();e->count=3;edict_t *near=chest();near->s.origin[0]=20;near->count=2;
 storage(&edicts[1],"take");assert(near->count==1 && e->count==3); // Trace hits solid chest itself.
 storage_hidden[near-edicts]=true;storage(&edicts[1],"take");assert(e->count==2 && near->count==1);
 storage_hidden[e-edicts]=true;storage(&edicts[1],"take");assert(clients[0].pers.healing_draughts==2);
 storage_hidden[e-edicts]=false;e->s.origin[0]=81;storage(&edicts[1],"take");assert(e->count==2);
 e->s.origin[0]=40;storage_start=true;storage(&edicts[1],"take");assert(e->count==2);
 storage_start=false;storage_all=true;storage(&edicts[1],"take");assert(e->count==2);
 for(int reason=0;reason<8;reason++) {
  setup();e=chest();e->count=1;
  if(reason==0)e->count=-1;
  if(reason==1)e->s.origin[0]=NAN;
  if(reason==2)e->solid=SOLID_NOT;
  if(reason==3)e->movetype=MOVETYPE_TOSS;
  if(reason==4)e->takedamage=DAMAGE_YES;
  if(reason==5)e->maxs[2]=64;
  if(reason==6)e->classname="misc_heathen_crate";
  if(reason==7)e->svflags|=SVF_NOCLIENT;
  storage(&edicts[1],"take");assert(!clients[0].pers.healing_draughts);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_invalid_player_and_busy_transfers_preserve_every_timer_and_quantity(self):
        self.compile_run(storage_harness()+r'''
int main(void) {
 for(int reason=0;reason<16;reason++) {
  setup();edict_t *e=chest();e->count=3;clients[0].pers.healing_draughts=1;
  if(reason==0)clients[0].resp.spectator=true;
  if(reason==1)clients[0].pers.connected=false;
  if(reason==2)edicts[1].deadflag=DEAD_DEAD;
  if(reason==3)clients[0].melee_attack.active=true;
  if(reason==4)clients[0].ps.pmove.pm_type=PM_HEATHEN_ROLL;
  if(reason==5)clients[0].buttons=BUTTON_USE;
  if(reason==6)clients[0].grenade_framenum=1;
  if(reason==7)clients[0].weaponstate=WEAPON_FIRING;
  if(reason==8)loot_gate.value=0;
  if(reason==9)level.intermission_framenum=1;
  if(reason==10)edicts[1].health=0;
  if(reason==11)edicts[1].inuse=false;
  if(reason==12)edicts[1].s.origin[0]=NAN;
  if(reason==13)clients[0].ps.pmove.pm_type=PM_FREEZE;
  if(reason==14)clients[0].pers.healing_draughts=-1;
  if(reason==15)clients[0].pers.healing_draughts=HEATHEN_DRAUGHT_CAP+1;
  gclient_t before=clients[0];
  storage(&edicts[1],"deposit");storage(&edicts[1],"take");
  assert(!memcmp(&before,&clients[0],sizeof(before)) && e->count==3);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_loot_claim_then_storage_does_not_award_or_heal_and_bag_never_becomes_storage(self):
        self.compile_run(storage_harness()+r'''
int main(void) {
 setup();edict_t *bag=drop();assert(bag);supply(&edicts[1],"take");
 assert(clients[0].pers.healing_draughts==1);edict_t *e=chest();
 int xp=clients[0].pers.character.xp,hp=edicts[1].health;
 storage(&edicts[1],"deposit");assert(e->count==1 && !clients[0].pers.healing_draughts);
 G_UpdateSupplies();assert(e->inuse && e->count==1 && !Supplies_Bag(e));
 supply(&edicts[1],"take");assert(e->count==1 && !clients[0].pers.healing_draughts);
 storage(&edicts[1],"take");assert(!e->count && clients[0].pers.healing_draughts==1);
 assert(clients[0].pers.character.xp==xp && edicts[1].health==hp);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_existing_entity_and_client_supply_save_codec_roundtrip_both_abis(self):
        save=(ROOT/'src/game/g_save.c').read_text()
        codec=save[save.index('#if USE_ZLIB'):save.index('static const save_field_t levelfields[]')]
        codec+=save[save.index('static const save_field_t supplyfields[]'):save.index('static const save_field_t gamefields[]')]
        codec+=save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        support=r'''
static void *saved_strings[16];static int strings;
static void *tag_alloc(unsigned n,unsigned tag) {
 assert(strings<16);void *p=calloc(1,n);assert(p);saved_strings[strings++]=p;return p;
}
static q_noreturn void save_error(const char *fmt,...) {abort();}
const gitem_t itemlist[1]={{0}};const save_ptr_t save_ptrs[1]={{0}};const int num_save_ptrs=0;
'''
        main=r'''
int main(void) {
 setup();gi.TagMalloc=tag_alloc;gi.error=save_error;game.csr.max_edicts=80;
 edict_t *e=chest();e->count=3;clients[0].pers.healing_draughts=2;clients[1].pers.healing_draughts=4;
 FILE *f=tmpfile();assert(f);write_fields(f,entityfields,e);
 write_fields(f,supplyfields,&clients[0]);write_fields(f,supplyfields,&clients[1]);rewind(f);
 storage(&edicts[1],"take");assert(e->count==2);
 memset(e,0,sizeof(*e));read_fields(f,entityfields,e);e->inuse=true;
 read_fields(f,supplyfields,&clients[0]);read_fields(f,supplyfields,&clients[1]);fclose(f);
 assert(Storage_Chest(e) && e->count==3 && !e->think && !e->use);
 assert(clients[0].pers.healing_draughts==2 && clients[1].pers.healing_draughts==4);
 storage(&edicts[2],"take");storage(&edicts[1],"deposit");
 assert(e->count==3 && clients[0].pers.healing_draughts==1 && clients[1].pers.healing_draughts==5);
 for(int i=0;i<strings;i++)free(saved_strings[i]);return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+storage_harness()+
                             '#include "'+str(ROOT/'src/game/g_ptrs.h')+'"\n'+support+codec+main)

    def test_map_editor_menu_command_and_no_new_saved_fields_or_callback(self):
        data=SOURCE.read_bytes();baseline=(ROOT/'mygame/maps/tpp_exploration.map').read_bytes()
        self.assertEqual(test_exterior_map.world_brushes(data),test_exterior_map.world_brushes(baseline))
        props=lambda s:[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(s)]
        self.assertEqual(props(data)[1:-1],props(baseline)[1:])
        self.assertEqual(props(data)[-1],{b'classname':b'misc_heathen_storage',b'origin':b'224 -1152 0'})
        self.assertEqual(hulls.bake(data)[1],5)
        self.assertIn('= misc_heathen_storage :',(ROOT/'game.fgd').read_text())
        self.assertIn('{ "misc_heathen_storage", SP_misc_heathen_storage }',(ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn("'src/game/g_storage.c'",(ROOT/'meson.build').read_text())
        self.assertIn('G_StorageCommand(ent);',(ROOT/'src/game/g_cmds.c').read_text())
        for action in ('inspect','deposit','take'):
            self.assertIn('cmd storage '+action,(ROOT/'mygame/q2pro.menu').read_text())
        self.assertNotIn('SP_misc_heathen_storage',(ROOT/'src/game/g_save.c').read_text())
        self.assertNotIn('Storage_',(ROOT/'src/game/g_ptrs.c').read_text())
        self.assertNotIn('tpp_camp',(ROOT/'mygame/heathen-test.cfg').read_text())

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_shared_movement_camp_world_retains_accepted_routes(self):
        with patch.object(test_exploration_map,'SOURCE',SOURCE):
            test=test_exploration_map.ExplorationMapTests('test_actual_native_shelter_rejoin_viewpoint_and_return_no_jumping')
            test.test_actual_native_shelter_rejoin_viewpoint_and_return_no_jumping()

    @unittest.skipUnless(os.environ.get('HEATHEN_QBSP'),'Optional real ericw QBSP')
    def test_real_qbsp_camp_seals_and_has_one_empty_storage(self):
        from generate_blockout import generate_assets
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);game=root/'mygame';generate_assets(game)
            path=root/'tpp_camp.map';path.write_bytes(hulls.bake(SOURCE.read_bytes())[0])
            result=subprocess.run([os.environ['HEATHEN_QBSP'],'-q2bsp','-leaktest','-nodefaultpaths',
                                   '-path',str(game),str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertTrue(path.with_suffix('.prt').is_file());self.assertFalse(path.with_suffix('.pts').exists())
            data=path.with_suffix('.bsp').read_bytes();self.assertEqual(data[:8],b'IBSP'+struct.pack('<i',38))
            start,length=struct.unpack_from('<ii',data,8)
            props=[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(data[start:start+length].rstrip(b'\x00'))]
            chests=[p for p in props if p[b'classname']==b'misc_heathen_storage']
            self.assertEqual(chests,[{b'classname':b'misc_heathen_storage',b'origin':b'224 -1152 0'}])
            self.assertEqual(sum(p[b'classname']==b'monster_heathen_sentinel' for p in props),1)
            if os.environ.get('HEATHEN_VIS'):
                result=subprocess.run([os.environ['HEATHEN_VIS'],str(path.with_suffix('.bsp'))],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':
    unittest.main()
