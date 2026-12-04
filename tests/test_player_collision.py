"""Tighter extended player bounds through production movement and native traces."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function
import test_character
import test_mage_resources

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
class PlayerCollisionTests(unittest.TestCase):
    def compile_run(self, source, client=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'test.c').write_text(source)
            command = ['cc', '-std=c11', '-fms-extensions', '-ffunction-sections', '-fdata-sections',
                       '-Wl,--gc-sections', '-DUSE_PROTOCOL_EXTENSIONS=1', '-DUSE_CLIENT='+str(int(client)),
                       '-DUSE_'+sys.byteorder.upper()+'_ENDIAN=1', '-I', str(ROOT/'inc'),
                       str(root/'test.c'),
                       '-lm', '-o', str(root/'test')]
            if 'src/common/cmodel.c' in source:
                command[1:1] = [str(ROOT/'src/shared/shared.c'), str(ROOT/'src/common/math.c')]
            if '/* CROSS_ABI */' in source:
                command[1:1] = [str(ROOT/'src/common/pmove/old.c'), str(ROOT/'src/common/pmove/new.c')]
            if os.environ.get('HEATHEN_SANITIZE'):
                command[1:1] = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            result = subprocess.run([str(root/'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def movement_harness(self, new):
        return ('#include "'+str(ROOT/'src/common/cmodel.c')+'"\n#include <assert.h>\n' +
                '#include "'+str(ROOT/'src/common/pmove/common.c')+'"\n' +
                '#include "'+str(ROOT/('src/common/pmove/new.c' if new else 'src/common/pmove/old.c'))+'"\n'+r'''
void q_noreturn Com_Error(error_type_t code,const char *fmt,...) { abort(); }
void Com_LPrintf(print_type_t type,const char *fmt,...) {}
static cplane_t planes[4][6];
static mbrushside_t sides[4][6];
static mbrush_t brushes[4],*brushlist[4];
static mleaf_t leaf;
static void box(int index,float x0,float y0,float z0,float x1,float y1,float z1) {
 float lo[3]={x0,y0,z0},hi[3]={x1,y1,z1};
 for(int axis=0;axis<3;axis++)for(int sign=0;sign<2;sign++) {
  int side=2*axis+sign;cplane_t *p=&planes[index][side];
  p->normal[axis]=sign?1:-1;p->dist=sign?hi[axis]:-lo[axis];
  p->type=sign?axis:3;p->signbits=sign?0:1<<axis;
  sides[index][side].plane=p;sides[index][side].texinfo=&nulltexinfo;
 }
 brushes[index]=(mbrush_t){.contents=CONTENTS_SOLID,.numsides=6,.firstbrushside=sides[index]};
 brushlist[index]=&brushes[index];
}
static void world(void) {
 box(0,-2048,-2048,-128,2048,2048,0);
 box(1,32,-128,0,192,-13,128);
 box(2,32,13,0,192,128,128);
 box(3,256,-2048,0,300,2048,128);
 leaf=(mleaf_t){.contents={CONTENTS_SOLID,CONTENTS_SOLID},.numleafbrushes=4,.firstleafbrush=brushlist};
}
static trace_t collide(const vec3_t start,const vec3_t mins,const vec3_t maxs,const vec3_t end) {
 trace_t t;CM_BoxTrace(&t,start,end,mins,maxs,(mnode_t *)&leaf,MASK_PLAYERSOLID,pmp->extended);
 if(t.fraction<1 || t.startsolid)t.ent=(void *)1;
 return t;
}
static trace_t trace_old(const vec3_t s,const vec3_t mi,const vec3_t ma,const vec3_t e){return collide(s,mi,ma,e);}
static trace_t trace_new(const vec3_t s,const vec3_t mi,const vec3_t ma,const vec3_t e,int mask){return collide(s,mi,ma,e);}
static int contents(const vec3_t p){return 0;}
''')

    def test_native_corridor_wall_jump_and_authoritative_snapshot_replay(self):
        for variant in ('old', 'old_ext_params', 'new', 'new_ext_v1', 'extended'):
            new = variant in ('new', 'new_ext_v1', 'extended')
            source = self.movement_harness(new)+r'''
int main(void) {
 world();pmoveParams_t params;PmoveInit(&params);SET_EXT
 PM_T server={0},predicted={0},replay={0};
 server.trace=TRACE;server.pointcontents=contents;server.s.pm_type=PM_NORMAL;
 server.s.origin[2]=24*8;server.s.gravity=800;server.s.pm_flags=PMF_ON_GROUND;
 predicted=server;
 for(int i=0;i<100;i++) {
  server.cmd=(usercmd_t){.msec=16,.forwardmove=300};predicted.cmd=server.cmd;
  CALL(&server,&params);CALL(&predicted,&params);
  assert(!memcmp(&server.s,&predicted.s,sizeof(server.s)));
  assert(server.mins[0]==-EXPECTED && server.maxs[1]==EXPECTED);
  assert(server.mins[2]==-24 && server.maxs[2]==32 && server.viewheight==22);
  if(i==40)replay=server;
  if(i>40){replay.cmd=server.cmd;CALL(&replay,&params);assert(!memcmp(&replay.s,&server.s,sizeof(server.s)));}
 }
 if(EXPECTED==12)assert(server.s.origin[0]>192*8 && server.s.origin[0]<=244*8);
 else assert(server.s.origin[0]<=16*8);
 // Jump and land in open space: unchanged 56-unit standing height, 22 viewheight.
 server=(PM_T){0};server.trace=TRACE;server.pointcontents=contents;
 server.s.origin[0]=-100*8;server.s.origin[2]=24*8;server.s.gravity=800;
 server.s.pm_type=PM_NORMAL;server.s.pm_flags=PMF_ON_GROUND;
 server.cmd=(usercmd_t){.msec=16,.upmove=300};CALL(&server,&params);
 assert(server.s.origin[2]>24*8 && server.s.velocity[2]>0);
 for(int i=0;i<100;i++){server.cmd=(usercmd_t){.msec=16};CALL(&server,&params);}
 assert(server.s.origin[2]>=24*8 && server.s.origin[2]<=24*8+2 && (server.s.pm_flags & PMF_ON_GROUND));
 return 0;
}
'''
            source = source.replace('PM_T', 'pmove_new_t' if new else 'pmove_old_t')
            source = source.replace('TRACE', 'trace_new' if new else 'trace_old')
            source = source.replace('CALL', 'PmoveNew' if new else 'PmoveOld')
            source = source.replace('SET_EXT', 'PmoveEnableExt(&params);' if variant == 'extended' else 'params.extended=true;' if 'ext' in variant else '')
            source = source.replace('EXPECTED', '12' if 'ext' in variant else '16')
            with self.subTest(variant=variant):
                self.compile_run(source, client=True)

    def test_original_api_server_and_new_api_predictor_match_extended_v1_native_traces(self):
        source = self.movement_harness(False)
        source = source.replace('#include "'+str(ROOT/'src/common/pmove/old.c')+'"', '')
        source = source.replace('pmp->extended', 'true')
        source += r'''
/* CROSS_ABI */
static void snapshot(pmove_new_t *to,const pmove_old_t *from) {
 to->s.pm_type=from->s.pm_type;to->s.pm_flags=from->s.pm_flags;to->s.pm_time=from->s.pm_time;
 to->s.gravity=from->s.gravity;
 VectorCopy(from->s.origin,to->s.origin);VectorCopy(from->s.velocity,to->s.velocity);
 VectorCopy(from->s.delta_angles,to->s.delta_angles);
}
static void compare(const pmove_old_t *a,const pmove_new_t *b) {
 assert(VectorCompare(a->s.origin,b->s.origin) && VectorCompare(a->s.velocity,b->s.velocity));
 assert(a->s.pm_flags==b->s.pm_flags && a->s.pm_time==b->s.pm_time && a->s.pm_type==b->s.pm_type);
 assert(VectorCompare(a->mins,b->mins) && VectorCompare(a->maxs,b->maxs));
}
int main(void) {
 world();pmoveParams_t params;PmoveInit(&params);assert(!params.extended);
 params.extended=true;assert(params.coord_bits==16 && params.time_shift==3);
 for(int combat=0;combat<3;combat++) {
  pmove_old_t server={0};pmove_new_t predicted={0},replayed={0};
  server.trace=trace_old;server.pointcontents=contents;
  predicted.trace=replayed.trace=trace_new;predicted.pointcontents=replayed.pointcontents=contents;
  server.s.pm_type=combat==1?PM_HEATHEN_ATTACK:combat==2?PM_HEATHEN_ROLL:PM_NORMAL;
  server.s.pm_time=combat?100:0;server.s.velocity[0]=combat?60*8:0;
  server.s.origin[2]=24*8;server.s.gravity=800;server.s.pm_flags=PMF_ON_GROUND;
  snapshot(&predicted,&server);
  for(int i=0;i<200;i++) {
   server.cmd=(usercmd_t){.msec=16,.forwardmove=300,.upmove=i<10?-300:0};
   predicted.cmd=server.cmd;PmoveOld(&server,&params);PmoveNew(&predicted,&params);
   compare(&server,&predicted);assert(server.maxs[0]==12);
   if(i==40)snapshot(&replayed,&server);
   if(i>40){replayed.cmd=server.cmd;PmoveNew(&replayed,&params);compare(&server,&replayed);}
  }
 }
 PmoveInit(&params);assert(!params.extended && params.coord_bits==16);
 PmoveEnableExt(&params);assert(params.extended && params.coord_bits==23);
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_actual_yawed_crate_side_closer_without_shrinking_the_crate(self):
        from test_prop_hulls import planes_for, crate
        entries = ',\n'.join('{'+','.join(f'{value:.9f}f' for value in plane)+'}'
                              for plane in planes_for(crate()))
        source = self.movement_harness(True)+"\nstatic const float input[][4]={"+entries+"};\n"+r'''
int main(void) {
 cplane_t hullplanes[q_countof(input)]={0};mbrushside_t hullsides[q_countof(input)]={0};
 for(int i=0;i<q_countof(input);i++) {
  for(int j=0;j<3;j++){hullplanes[i].normal[j]=input[i][j];if(input[i][j]<0)hullplanes[i].signbits|=1<<j;}
  hullplanes[i].type=3;hullplanes[i].dist=input[i][3];
  hullsides[i].plane=&hullplanes[i];hullsides[i].texinfo=&nulltexinfo;
 }
 mbrush_t brush={.contents=CONTENTS_SOLID,.numsides=q_countof(input),.firstbrushside=hullsides};
 mbrush_t *list[]={&brush};mleaf_t native={.contents={CONTENTS_SOLID,CONTENTS_SOLID},.numleafbrushes=1,.firstleafbrush=list};
 vec3_t a={-100,-100,96},b={0,0,96},zero={0};float previous=0;
 for(int ext=0;ext<2;ext++) {
  float half=PM_PlayerHalfWidth(ext);vec3_t lo={-half,-half,-24},hi={half,half,32};trace_t t;
  CM_BoxTrace(&t,a,b,lo,hi,(mnode_t *)&native,MASK_PLAYERSOLID,true);
  assert(t.fraction>0 && t.fraction<1 && !t.startsolid);
  assert(fabsf(t.endpos[0]-(-22.627417f-half))<.1f);
  if(ext)assert(fabsf(t.endpos[0]-previous-4)<.01f);
  previous=t.endpos[0];
  vec3_t corner={37,37,96},corner_end={36,37,96};
  CM_BoxTrace(&t,corner,corner_end,lo,hi,(mnode_t *)&native,MASK_PLAYERSOLID,true);
  if(ext)assert(t.fraction==1 && !t.startsolid);else assert(t.startsolid);
  // Same physical crate surface for shots in both cases; only player width changed.
  CM_BoxTrace(&t,a,b,zero,zero,(mnode_t *)&native,MASK_SHOT,true);
  assert(fabsf(t.endpos[0]+22.627417f)<.1f);
  vec3_t top={0,0,200},bottom={0,0,50};
  CM_BoxTrace(&t,top,bottom,lo,hi,(mnode_t *)&native,MASK_PLAYERSOLID,true);
  assert(fabsf(t.endpos[2]-152)<.1f && t.plane.normal[2]==1);
 }
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_standing_crouched_combat_dead_gib_and_blocked_uncrouch_preserve_height(self):
        for new in (False, True):
            source = self.movement_harness(new)+r'''
int main(void) {
 world();pmoveParams_t params;PmoveInit(&params);pmp=&params;SET_EXT
 PM_T state={0};pm=&state;state.trace=TRACE;
 for(int type=PM_NORMAL;type<=PM_HEATHEN_ROLL;type++) {
  if(type==PM_SPECTATOR || type==PM_FREEZE)continue;
  for(int duck=0;duck<2;duck++) {
   state.s.pm_type=type;state.s.pm_flags=PMF_ON_GROUND;state.cmd.upmove=duck?-300:0;
   PM_CheckDuck();
   assert(state.mins[0]==-EXPECTED && state.mins[1]==-EXPECTED);
   assert(state.maxs[0]==EXPECTED && state.maxs[1]==EXPECTED);
   if(type==PM_GIB)assert(state.mins[2]==0 && state.maxs[2]==16 && state.viewheight==8);
   else if(type==PM_DEAD || duck)assert(state.mins[2]==-24 && state.maxs[2]==4 && state.viewheight==-2);
   else assert(state.mins[2]==-24 && state.maxs[2]==32 && state.viewheight==22);
  }
 }
 // A low ceiling still prevents standing. Native trace; no fit-check approximation.
 box(3,-100,-100,40,100,100,128);VectorSet(pml.origin,0,0,24);
 state.s.pm_type=PM_NORMAL;state.s.pm_flags=PMF_DUCKED|PMF_ON_GROUND;state.cmd.upmove=0;
 PM_CheckDuck();assert((state.s.pm_flags & PMF_DUCKED) && state.maxs[2]==4);
 return 0;
}
'''
            source = source.replace('PM_T', 'pmove_new_t' if new else 'pmove_old_t')
            source = source.replace('TRACE', 'trace_new' if new else 'trace_old')
            source = source.replace('SET_EXT', 'PmoveEnableExt(&params);')
            source = source.replace('EXPECTED', '12')
            self.compile_run(source, client=True)

    def test_production_coop_respawn_uses_same_bounds_before_link_and_spawn_trace_both_abis(self):
        def compile_spawn(source, client=False):
            source = source.replace('static void link_mock(edict_t *ent) {}', r'''
static void link_mock(edict_t *ent) {
 assert(ent->mins[0]==-G_PlayerHalfWidth() && ent->maxs[1]==G_PlayerHalfWidth());
 assert(ent->mins[2]==-24 && ent->maxs[2]==32 && ent->viewheight==22);
}
''')
            source = source.replace(' reset();gi.trace=spawn_trace;', ' reset();game.csr.extended=true;gi.trace=spawn_trace;')
            self.compile_run(source)
            self.compile_run('#define USE_NEW_GAME_API 1\n'+source)
        test = test_character.CharacterTests('test_actual_coop_respawn_and_client_wipe_preserve_latest_progress')
        test.compile_run = compile_spawn
        test.test_actual_coop_respawn_and_client_wipe_preserve_latest_progress()

    def test_production_save_codec_migrates_only_xy_and_packs_exact_remote_bounds_both_abis(self):
        def compile_save(source, client=False):
            save = (ROOT/'src/game/g_save.c').read_text()
            fields = save[save.index('static const save_field_t entityfields[]'):save.index('static const save_field_t levelfields[]')]
            msg = (ROOT/'inc/common/msg.h').read_text()
            funcs = '\n'.join(extract_function(msg, name) for name in
                              ('static inline uint32_t MSG_PackSolid32_Ver2(',
                               'static inline void MSG_UnpackSolid32_Ver2('))
            source = source.replace('allocated[4]', 'allocated[32]').replace('allocation_count<4', 'allocation_count<32')
            source = source.replace('int main(void) {', fields+'\n'+funcs+'\nint main(void) {', 1)
            source = source.replace('assert(!game.clients[0].mage_resource_tick', r'''
 for(int ext=0;ext<2;ext++)for(int height=-8;height<=32;height+=12) {
  game.csr.extended=ext;edict_t player={0},loaded={0};
  VectorSet(player.mins,-16,-16,-24);VectorSet(player.maxs,16,16,height);
  player.viewheight=22;player.solid=SOLID_BBOX;player.s.modelindex=77;player.health=43;
  FILE *level_file=tmpfile();assert(level_file);write_fields(level_file,entityfields,&player);rewind(level_file);
  read_fields(level_file,entityfields,&loaded);fclose(level_file);
  G_SetPlayerHorizontalBounds(&loaded);
  assert(loaded.mins[0]==-G_PlayerHalfWidth() && loaded.maxs[1]==G_PlayerHalfWidth());
  assert(loaded.mins[2]==-24 && loaded.maxs[2]==height && loaded.viewheight==22);
  assert(loaded.health==43 && loaded.s.modelindex==77 && loaded.solid==SOLID_BBOX);
  vec3_t lo,hi;MSG_UnpackSolid32_Ver2(MSG_PackSolid32_Ver2(loaded.mins,loaded.maxs),lo,hi);
  assert(VectorCompare(loaded.mins,lo) && VectorCompare(loaded.maxs,hi));
  G_SetPlayerHorizontalBounds(&loaded);assert(loaded.maxs[0]==G_PlayerHalfWidth());
 }
 assert(!game.clients[0].mage_resource_tick''', 1)
            self.compile_run(source)
        test = test_mage_resources.MageResourceTests('test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis')
        test.compile_run = compile_save
        test.test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis()

    def test_integration_scopes_and_editor_markers(self):
        server = (ROOT/'src/server/init.c').read_text()
        self.assertIn('svs.pmp.extended = svs.csr.extended;', server)
        parser = (ROOT/'src/client/parse.c').read_text()
        self.assertIn('cl.csr = cs_remap_new;\n                cl.pmp.extended = true;', parser)
        self.assertIn('newcl->pmp = svs.pmp;', (ROOT/'src/server/main.c').read_text())
        save = extract_function((ROOT/'src/game/g_save.c').read_text(), 'void ReadLevel(')
        self.assertIn('entnum > 0 && entnum <= game.maxclients && ent->solid == SOLID_BBOX', save)
        self.assertLess(save.index('G_SetPlayerHorizontalBounds(ent);'), save.index('gi.linkentity(ent);'))
        view = extract_function((ROOT/'src/client/view.c').read_text(), 'static void V_CharacterPreview_f(')
        self.assertIn('PM_PlayerHalfWidth(cl.pmp.extended)', view)
        fgd = (ROOT/'game.fgd').read_text()
        self.assertIn('@BaseClass size(-12 -12 -24, 12 12 32) = PlayerStart', fgd)
        self.assertIn('@PointClass size(-16 -16 -24, 16 16 32) color(255 160 0) = misc_heathen_dummy', fgd)


if __name__ == '__main__':
    unittest.main()
