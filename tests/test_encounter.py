"""Authored one-shot encounter; production AI/save codec, no renderer required."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

import test_exterior_map
import test_player_collision
import test_sentinel
from test_camera_shoulder import extract_function
from test_prop_hulls import hulls

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'mygame/maps/tpp_encounter.map'


def harness():
    source = test_sentinel.sentinel_harness().split('int main(void)')[0]
    # Match actual floor contact, and distinguish occupied geometry/player hulls.
    source = source.replace('VectorCopy(start, t.endpos);',
                            'VectorCopy(start, t.endpos); t.endpos[2] = 24;')
    source += r'''
static int placement_failure;
static trace_t q_gameabi placement(const vec3_t a,const vec3_t lo,const vec3_t hi,
                                   const vec3_t b,edict_t *ignore,int mask) {
 trace_t t=trace_mock(a,lo,hi,b,ignore,mask);
 if(a[2]>b[2]) {
  if(placement_failure==1)t.startsolid=true;
  if(placement_failure==2)t.allsolid=true;
  if(placement_failure==3)t.fraction=1;
  if(placement_failure==4)t.ent=NULL;
  if(placement_failure==5)t.plane.normal[2]=.69f;
  if(placement_failure==6)t.ent=&edicts[1];
 } else {
  if(placement_failure==7)t.startsolid=true;
  if(placement_failure==8)t.allsolid=true;
  if(placement_failure==9)t.fraction=.5f;
 }
 return t;
}
static edict_t *dormant(void) {
 edict_t *e=G_Spawn();e->spawnflags=SF_SENTINEL_DORMANT;
 e->targetname="guard";SP_monster_heathen_sentinel(e);return e;
}
'''
    return source


class EncounterTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    def test_save_callback_ordinals_append_only(self):
        table = (ROOT/'src/game/g_ptrs.c').read_text()
        entries = re.findall(r'^\{ (P_\w+), ([^}]+) \},$', table, re.M)
        digest = hashlib.sha256('\n'.join(f'{a}:{b}' for a,b in entries[:603]).encode()).hexdigest()
        self.assertEqual(digest,'12b6b457aa533ee3ca8442dca9c6aa417ec96894fd4543674d1ffad378833897')
        self.assertEqual(entries[603:], [('P_use','G_ActivateSentinel'),
                                        ('P_use','G_SetWorldFlag'), ('P_use','G_CheckWorldFlag')])

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_dormant_activation_fail_closed_retry_and_shared_one_shot_both_abis(self):
        main = r'''
int main(void) {
 for(int reason=0;reason<20;reason++) {
  reset();placement_failure=0;gi.trace=placement;edict_t *e=dormant();
  assert(e->solid==SOLID_NOT && e->takedamage==DAMAGE_NO && (e->svflags&SVF_NOCLIENT));
  assert(e->use==G_ActivateSentinel && !e->owner && !e->style);
  ticks(30);assert(!player_damage && !e->enemy && !queries);
  repulse.value=progression.value=1;clients[0].pers.character.class_id=3;
  clients[0].v_angle[YAW]=180;
  assert(!G_RepelSentinel(&edicts[1]) && !queries);
  edict_t *activator=&edicts[1];
  if(reason<9)placement_failure=reason+1;
  if(reason==9)activator=NULL;
  if(reason==10)activator=&edicts[0];
  if(reason==11)clients[0].pers.connected=false;
  if(reason==12)clients[0].resp.spectator=true;
  if(reason==13)edicts[1].health=0;
  if(reason==14)edicts[1].inuse=false;
  if(reason==15)gate.value=0;
  if(reason==16)equipment.value=0;
  if(reason==17)melee.value=1;
  if(reason==18)e->s.origin[0]=NAN;
  if(reason==19)e->health=0;
  G_ActivateSentinel(e,NULL,activator);
  assert((e->spawnflags&SF_SENTINEL_DORMANT) && e->solid==SOLID_NOT && e->use);
  assert(allocations==1 && !frees && !player_damage);
  // A valid second player can retry the same preauthored entity.
  placement_failure=0;gate.value=equipment.value=1;melee.value=2;
  e->health=137;e->count=1;e->s.origin[0]=0;
  G_ActivateSentinel(e,NULL,&edicts[2]);
  assert(!e->spawnflags && !(e->svflags&SVF_NOCLIENT) && !e->use);
  assert(e->solid==SOLID_BBOX && e->takedamage==DAMAGE_YES && e->health==137 && e->count==1);
  assert(e->s.origin[2]==24.125f && e->sentinel.home[2]==24.125f);
  assert(e->sentinel.phase==SENTINEL_IDLE && !e->enemy);
  vec3_t position;VectorCopy(e->s.origin,position);e->health=60;
  int before=queries;
  G_ActivateSentinel(e,NULL,&edicts[2]);G_ActivateSentinel(e,NULL,&edicts[1]);
  assert(e->health==60 && queries==before && allocations==1 && !frees && e->count==1);
  assert(VectorCompare(position,e->s.origin));
  G_ClearSentinels(&edicts[2]);assert(e->inuse); // Runtime stop is not map ownership.
  e->die(e,e,&edicts[2],150,position);assert(!e->inuse && frees==1);
  G_ActivateSentinel(e,NULL,&edicts[2]);assert(!e->inuse && allocations==1);
 }
 return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+harness()+main)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_entity_save_codec_retains_dormant_active_and_cleared_states_both_abis(self):
        save=(ROOT/'src/game/g_save.c').read_text()
        codec=save[save.index('#if USE_ZLIB'):save.index('static const save_field_t levelfields[]')]
        codec+=save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        support=r'''
static void *saved_strings[32];static int strings;
static void *tag_alloc(unsigned n,unsigned tag) {
 assert(strings<32);void *p=calloc(1,n);assert(p);saved_strings[strings++]=p;return p;
}
static q_noreturn void save_error(const char *fmt,...) {abort();}
const gitem_t itemlist[1]={{0}};
// The separately hashed production table fixes activation at ordinal 603.
const save_ptr_t save_ptrs[604]={[0]={P_die,debris_die},[603]={P_use,G_ActivateSentinel}};
const int num_save_ptrs=604;
'''
        main=r'''
int main(void) {
 reset();gi.TagMalloc=tag_alloc;gi.error=save_error;gi.trace=placement;
 game.maxentities=32;game.csr.max_edicts=32;
 edict_t *e=dormant();
 for(int state=0;state<3;state++) {
  if(state==1){G_ActivateSentinel(e,NULL,&edicts[2]);e->health=83;e->count=1;}
  if(state==2){G_FreeEdict(e);assert(!e->inuse);}
  FILE *f=tmpfile();assert(f);write_fields(f,entityfields,e);rewind(f);
  edict_t loaded={0};read_fields(f,entityfields,&loaded);fclose(f);
  loaded.inuse=state!=2;
  if(loaded.inuse)G_ResetSentinel(&loaded); // Actual ReadLevel map-sentinel policy.
  assert(loaded.spawnflags==e->spawnflags && loaded.solid==e->solid);
  assert(loaded.use==e->use && loaded.health==e->health && loaded.count==e->count);
  assert(loaded.takedamage==e->takedamage && loaded.svflags==e->svflags);
  if(state==0)assert(loaded.use==G_ActivateSentinel && loaded.solid==SOLID_NOT);
  if(state==1)assert(!loaded.use && loaded.health==83 && loaded.count==1);
  if(state==2)assert(!loaded.inuse && !loaded.use);
 }
 for(int i=0;i<strings;i++)free(saved_strings[i]);
 return 0;
}
'''
        for abi in (0,1):
            self.compile_run(f'#define USE_NEW_GAME_API {abi}\n'+harness()+
                             '#include "'+str(ROOT/'src/game/g_ptrs.h')+'"\n'+support+codec+main)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_native_trigger_touch_target_dispatch_and_occupied_retry(self):
        utils=(ROOT/'src/game/g_utils.c').read_text()
        trigger=(ROOT/'src/game/g_trigger.c').read_text()
        shared=(ROOT/'src/shared/shared.c').read_text()
        source=harness()+extract_function(shared,'int Q_strcasecmp(')
        source+='\n'.join(extract_function(utils,name) for name in
                          ('edict_t *G_Find(', 'void Think_Delay(', 'void G_UseTargets('))
        source+='\n'.join(extract_function(trigger,name) for name in
                          ('void multi_wait(', 'static void multi_trigger(', 'void Touch_Multi('))
        source+=r'''
int main(void) {
 reset();placement_failure=7;gi.trace=placement;edict_t *e=dormant();
 edict_t *volume=G_Spawn();volume->classname="trigger_multiple";
 volume->target="guard";volume->wait=1;
 Touch_Multi(volume,&edicts[1],NULL,NULL);
 assert(e->use && e->solid==SOLID_NOT && volume->nextthink==level.framenum+10);
 int before=queries;Touch_Multi(volume,&edicts[2],NULL,NULL);
 assert(queries==before && allocations==2); // Second guest cannot bypass wait.
 level.framenum+=10;multi_wait(volume);placement_failure=0;
 Touch_Multi(volume,&edicts[2],NULL,NULL);
 assert(!e->use && e->solid==SOLID_BBOX && allocations==2 && !frees);
 e->health=45;e->count=1;before=queries;
 level.framenum+=10;multi_wait(volume);Touch_Multi(volume,&edicts[1],NULL,NULL);
 assert(queries==before && e->health==45 && e->count==1 && allocations==2);
 return 0;
}
'''
        self.compile_run(source)

    def test_map_is_separate_geometry_identical_single_guard_and_silent_retry_volume(self):
        data=SOURCE.read_bytes()
        props=[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(data)]
        baseline=test_exterior_map.SOURCE.read_bytes()
        old=[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(baseline)]
        self.assertEqual(props[1:-2],old[1:])
        self.assertEqual(test_exterior_map.world_brushes(data),test_exterior_map.world_brushes(baseline))
        self.assertEqual(props[-2],{b'classname':b'trigger_multiple',b'target':b'upper_clearing_guard',b'wait':b'1'})
        self.assertEqual(props[-1],{b'classname':b'monster_heathen_sentinel',b'targetname':b'upper_clearing_guard',
                                   b'spawnflags':b'1',b'origin':b'0 896 152',b'angle':b'270'})
        self.assertEqual(hulls.bake(data)[1],5)
        # Reuse plane parser on the trigger as a standalone brush entity.
        trigger=data[data.index(b'// Shared authored encounter:'):data.index(b'"classname" "monster_heathen_sentinel"')]
        trigger=trigger[:trigger.rfind(b'{')]
        brush=test_exterior_map.world_brushes(trigger)[0]
        self.assertEqual(len(brush),6)
        for x in (-512,576):
            p=(x,512,152)
            self.assertTrue(all(sum(n*v for n,v in zip(face[:3],p))<=face[3] for face in brush))
        self.assertNotIn('tpp_encounter',(ROOT/'mygame/heathen-test.cfg').read_text())

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_shared_movement_traverses_unchanged_encounter_world(self):
        previous=test_exterior_map.SOURCE
        try:
            test_exterior_map.SOURCE=SOURCE
            test=test_exterior_map.ExteriorMapTests('test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival')
            test.test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival()
        finally:
            test_exterior_map.SOURCE=previous

    @unittest.skipUnless(os.environ.get('HEATHEN_QBSP'),'Optional real ericw QBSP')
    def test_real_qbsp_encounter_seal_trigger_model_and_guard(self):
        from generate_blockout import generate_assets
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);game=root/'mygame';generate_assets(game)
            path=root/'tpp_encounter.map';path.write_bytes(hulls.bake(SOURCE.read_bytes())[0])
            result=subprocess.run([os.environ['HEATHEN_QBSP'],'-q2bsp','-leaktest','-nodefaultpaths',
                                   '-path',str(game),str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertTrue(path.with_suffix('.prt').is_file())
            self.assertFalse(path.with_suffix('.pts').exists())
            data=path.with_suffix('.bsp').read_bytes()
            self.assertEqual(data[:8],b'IBSP'+struct.pack('<i',38))
            start,length=struct.unpack_from('<ii',data,8)
            entities=data[start:start+length]
            props=[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(entities.rstrip(b'\x00'))]
            trigger=next(p for p in props if p[b'classname']==b'trigger_multiple')
            self.assertEqual(trigger[b'model'],b'*1')
            self.assertEqual(sum(p[b'classname']==b'monster_heathen_sentinel' for p in props),1)
            if os.environ.get('HEATHEN_VIS'):
                result=subprocess.run([os.environ['HEATHEN_VIS'],str(path.with_suffix('.bsp'))],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':
    unittest.main()
