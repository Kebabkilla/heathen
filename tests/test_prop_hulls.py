"""Compiled static hulls: map preservation, native CM traces, optional real QBSP."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_camera_shoulder import extract_function
import test_camera_aim
import test_map_tools
import test_runtime_tools

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import prop_hulls as hulls
import build_test_map
import stage_runtime
from generate_blockout import generate_assets


def crate(properties=b'', origin=b'0 0 64', yaw=b'45', scale=b'2'):
    return (b'{\n"classname" "misc_heathen_crate"\n"crate_collision" "1"\n' +
            b'"origin" "'+origin+b'"\n"angle" "'+yaw+b'"\n"crate_scale" "'+scale+b'"\n'+properties+b'\n}\n')


def planes_for(data):
    pairs, _ = list(hulls.entities(data))[0]
    faces = hulls.crate_geometry(pairs)
    result = []
    for p0,p1,p2 in faces:
        a = [x-y for x,y in zip(p0,p1)]
        b = [x-y for x,y in zip(p2,p1)]
        n = [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
        length = math.sqrt(sum(x*x for x in n))
        n = [x/length for x in n]
        result.append((*n,sum(x*y for x,y in zip(n,p0))))
    # QBSP supplies axial bevels for swept axis-aligned player boxes.
    for axis in range(3):
        for sign in (-1,1):
            n = [0,0,0];n[axis] = sign
            result.append((*n,max(sign*p[axis] for f in faces for p in f)))
    return result


class PropHullTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    def test_byte_preservation_parser_comments_strings_valve_brushes_and_generated_flag(self):
        original = (b'// editor settings\r\n{\r\n"classname" "worldspawn"\r\n'
                    b'"message" "{ not a brace } \\"quoted\\""\r\n'
                    b'{ ( 0 0 0 ) [ 1 0 0 0 ] /* } ignored */ }\r\n}\r\n' +
                    crate(b'"spawnflags" "0"\n"_tb_name" "preserve me"'))
        before = bytes(original)
        output,count = hulls.bake(original)
        self.assertEqual(original,before)
        self.assertEqual(count,1)
        parsed = list(hulls.entities(output))
        self.assertEqual(dict((k,v) for k,v,_,_ in parsed[1][0])[b'spawnflags'],b'1')
        self.assertIn(b'"_tb_name" "preserve me"',output)
        self.assertEqual(output.count(b'heathen/blockout 0 0 0 1 1 1 128 0'),6)
        self.assertLess(output.index(b'// Heathen compiled'),output.index(b'"classname" "misc_heathen_crate"'))
        with self.assertRaisesRegex(RuntimeError,'spawnflags 0'):
            hulls.bake(output)  # Never double-bake an already generated map.
        for data in (b'// no opt-in', original.replace(b'"crate_collision" "1"',b'"crate_collision" "0"')):
            self.assertEqual(hulls.bake(data),(data,0))

    def test_scale_rounding_yaw_origin_bounds_and_plane_winding(self):
        for scale,expected in ((b'.5',.5),(b'1.25',1.5),(b'1.24999999',1.5),
                               (b'0',1),(b'-1',1),(b'100',4),(b'.01',.5)):
            for yaw in (b'0',b'45',b'-45',b'90',b'405'):
                pairs,_ = list(hulls.entities(crate(origin=b'12 -7 64',yaw=yaw,scale=scale)))[0]
                faces = hulls.crate_geometry(pairs)
                self.assertAlmostEqual(min(p[2] for f in faces for p in f),64)
                self.assertAlmostEqual(max(p[2] for f in faces for p in f),64+32*expected)
                if yaw == b'0':
                    self.assertAlmostEqual(max(p[0] for f in faces for p in f),12+16*expected-hulls.HORIZONTAL_INSET)
                center = (12,-7,64+16*expected)
                for n in planes_for(crate(origin=b'12 -7 64',yaw=yaw,scale=scale)):
                    self.assertLess(sum(x*y for x,y in zip(n[:3],center))-n[3],0)

    def test_invalid_geometry_conditional_spawns_duplicate_keys_and_malformed_maps_fail(self):
        world = b'{"classname" "worldspawn"}\n'
        invalid = [crate(origin=b'0 0'),crate(origin=b'20000 0 0'),crate(scale=b'nan'),
                   crate(yaw=b'inf'),crate(b'"angles" "30 45 0"'),crate(b'"spawnflags" "256"'),
                   crate(b'"spawnflags" "1"'),crate(b'"origin" "1 2 3"'),
                   crate().replace(b'"crate_collision" "1"',b'"crate_collision" "2"'),
                   crate().replace(b'"origin" "0 0 64"',b'"origin" "bad"')]
        for item in invalid:
            with self.assertRaises(RuntimeError):
                hulls.bake(world+item)
        for data in (crate(),world+crate()[:-2],world+crate()+b'"unterminated',world+world+crate()):
            with self.assertRaises(RuntimeError):
                hulls.bake(data)
        with self.assertRaises(RuntimeError):
            hulls.bake(b' '*(hulls.MAX_BYTES+1))

    def native_trace(self, planes):
        # Execute the actual shared engine collision implementation, not a new
        # gameplay approximation. Feeding a leaf directly isolates brush traces.
        source = '#include "'+str(ROOT/'src/common/cmodel.c')+'"\n#include <assert.h>\n'
        source += '''
void q_noreturn Com_Error(error_type_t code,const char *fmt,...) { abort(); }
static const float input[][4]={
''' + ',\n'.join('{'+','.join(f'{x:.9f}f' for x in p)+'}' for p in planes) + '''
};
int main(void) {
 cplane_t planes[q_countof(input)];mbrushside_t sides[q_countof(input)];
 memset(planes,0,sizeof(planes));memset(sides,0,sizeof(sides));
 for(int i=0;i<q_countof(input);i++) {
  for(int j=0;j<3;j++) {planes[i].normal[j]=input[i][j];if(input[i][j]<0)planes[i].signbits|=1<<j;}
  planes[i].type=3;planes[i].dist=input[i][3];sides[i].plane=&planes[i];sides[i].texinfo=&nulltexinfo;
 }
 mbrush_t brush={.contents=CONTENTS_SOLID,.numsides=q_countof(input),.firstbrushside=sides};
 mbrush_t *list[]={&brush};
 mleaf_t leaf={.contents={CONTENTS_SOLID,CONTENTS_SOLID},.numleafbrushes=1,.firstleafbrush=list};
 vec3_t zero={0},mins={-16,-16,-24},maxs={16,16,32};
 for(int ext=0;ext<2;ext++) {
  trace_t t;
  // The old yaw-expanded AABB would block this empty diagonal corner.
  vec3_t a={44,44,96},b={43,44,96};
  CM_BoxTrace(&t,a,b,mins,maxs,(mnode_t *)&leaf,MASK_PLAYERSOLID,ext);assert(t.fraction==1 && !t.startsolid);
  vec3_t p={40,40,96},q={39,40,96};
  CM_BoxTrace(&t,p,q,zero,zero,(mnode_t *)&leaf,MASK_SHOT,ext);assert(t.fraction==1);
  vec3_t c={-100,0,96},d={100,0,96};
  CM_BoxTrace(&t,c,d,mins,maxs,(mnode_t *)&leaf,MASK_PLAYERSOLID,ext);
  assert(t.fraction>0 && t.fraction<1 && fabsf(t.endpos[0]+60.5477f)<.1f);
  CM_BoxTrace(&t,c,d,zero,zero,(mnode_t *)&leaf,MASK_SHOT,ext);
  assert(t.fraction>0 && t.fraction<1 && fabsf(t.endpos[0]+44.5477f)<.1f);
  vec3_t above={0,0,200},below={0,0,50};
  CM_BoxTrace(&t,above,below,mins,maxs,(mnode_t *)&leaf,MASK_PLAYERSOLID,ext);
  assert(t.fraction>0 && t.fraction<1 && fabsf(t.endpos[2]-152)<.1f && t.plane.normal[2]==1);
 }
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory);(path/'test.c').write_text(source)
            command = ['cc','-std=c11','-fms-extensions','-ffunction-sections','-fdata-sections',
                       '-Wl,--gc-sections','-DUSE_CLIENT=1','-DUSE_PROTOCOL_EXTENSIONS=1',
                       '-DUSE_'+sys.byteorder.upper()+'_ENDIAN=1','-I',str(ROOT/'inc'),
                       str(path/'test.c'),str(ROOT/'src/shared/shared.c'),str(ROOT/'src/common/math.c'),'-lm','-o',str(path/'test')]
            if os.environ.get('HEATHEN_SANITIZE'):
                command[1:1]=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie']
            result = subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            result = subprocess.run([str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_shared_native_collision_clears_diagonal_corner_hits_sides_and_top(self):
        self.native_trace(planes_for(crate()))

    @unittest.skipUnless(os.environ.get('HEATHEN_QBSP') and shutil.which('cc'),'Optional real ericw QBSP')
    def test_real_qbsp_planes_nodraw_and_native_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);game=root/'mygame';generate_assets(game)
            original = (ROOT/'mygame/maps/tpp_test.map').read_bytes()+b'\n'+crate()
            data,count = hulls.bake(original);self.assertEqual(count,1)
            source=root/'hulls.map';source.write_bytes(data)
            result=subprocess.run([os.environ['HEATHEN_QBSP'],'-q2bsp','-leaktest','-nodefaultpaths',
                                   '-path',str(game),str(source)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            bsp=source.with_suffix('.bsp').read_bytes()
            self.assertEqual(bsp[:8],b'IBSP'+struct.pack('<i',38))
            def lump(index):
                start,length=struct.unpack_from('<ii',bsp,8+index*8)
                return bsp[start:start+length]
            allplanes=list(struct.iter_unpack('<4fi',lump(1)))
            sides=list(struct.iter_unpack('<Hh',lump(15)))
            texinfos=list(struct.iter_unpack('<8fii32si',lump(5)))
            candidates=[]
            for first,count,contents in struct.iter_unpack('<iii',lump(14)):
                planes=[allplanes[sides[i][0]][:4] for i in range(first,first+count)]
                if contents & 1 and all(n[2]*96-n[3]<=.001 for n in planes):
                    candidates.append(planes)
                    self.assertTrue(all(sides[i][1]<0 or texinfos[sides[i][1]][8] & 128
                                        for i in range(first,first+count)))
                    drawn_planes={struct.unpack_from('<H',lump(6),offset)[0]
                                  for offset in range(0,len(lump(6)),20)}
                    for i in range(first,first+count):
                        plane_index=sides[i][0]
                        normal=allplanes[plane_index][:3]
                        if abs(normal[0])>.1 and abs(normal[1])>.1:
                            self.assertNotIn(plane_index,drawn_planes)
            self.assertEqual(len(candidates),1)
            self.assertGreaterEqual(len(candidates[0]),10)  # axial swept-box bevels
            self.native_trace(candidates[0])

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_game_spawn_baked_nonsolid_unbaked_fallback_and_legacy_error(self):
        misc=(ROOT/'src/game/g_misc.c').read_text()
        funcs='\n'.join(extract_function(misc,n) for n in
                        ('static void SetCrateScale(', 'void SP_misc_heathen_crate('))
        source='#include "'+str(ROOT/'src/game/g_local.h')+'"\n#include <assert.h>\n#include <setjmp.h>\n'
        source+='''
game_import_t gi;game_locals_t game;spawn_temp_t st;
static int links,errors,warnings;
static jmp_buf fatal;
static int model(const char *p) {return 7;}
static void link_prop(edict_t *e) { links++; }
static void warning(const char *fmt,...) {warnings++;}
static void q_noreturn error(const char *fmt,...) {errors++;longjmp(fatal,1);}
'''+funcs+'''
int main(void) {
 gi.modelindex=model;gi.linkentity=link_prop;gi.dprintf=warning;gi.error=error;
 game.csr.extended=true;st.crate_scale=2;st.crate_collision=1;
 edict_t e={0};e.spawnflags=1;e.s.angles[YAW]=405;SP_misc_heathen_crate(&e);
 assert(e.solid==SOLID_NOT && e.movetype==MOVETYPE_NONE && e.x.scale==2 && e.s.angles[YAW]==45);
 assert(links==1 && !errors && !warnings);
 e.spawnflags=0;SP_misc_heathen_crate(&e);assert(e.solid==SOLID_BBOX && warnings==1 && links==2);
 e.spawnflags=1;game.csr.extended=false;
 if(!setjmp(fatal)) {SP_misc_heathen_crate(&e);abort();}
 assert(errors==1 && links==2);
 game.csr.extended=true;st.crate_collision=0;SP_misc_heathen_crate(&e);assert(e.solid==SOLID_BBOX && links==3);
 return 0;
}
'''
        self.compile_run(source)
        self.assertIn('crate_collision(choices)',(ROOT/'game.fgd').read_text())
        self.assertIn('{ "crate_collision", STOFS(crate_collision), F_INT }',(ROOT/'src/game/g_spawn.c').read_text())

    def test_invalid_preprocessing_clears_stale_receipt_and_never_runs_compiler(self):
        fixture=test_map_tools.BuildTests('test_success_stages_paths_source_and_logs')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.bsp.parent.mkdir(parents=True)
        receipt=fixture.bsp.parent/'build-success.json';receipt.write_text('{"stale":true}')
        original=b'{"classname" "worldspawn"}\n'+crate(b'"spawnflags" "256"')
        fixture.source.write_bytes(original)
        with patch.object(build_test_map.subprocess,'run') as run:
            with self.assertRaisesRegex(RuntimeError,'spawnflags 0'):
                build_test_map.build_map(fixture.tools,fixture.root)
            run.assert_not_called()
        self.assertFalse(receipt.exists())
        self.assertEqual(fixture.source.read_bytes(),original)

    def test_build_and_stage_receipts_track_original_and_generated_map(self):
        fixture=test_map_tools.BuildTests('test_success_stages_paths_source_and_logs')
        # Reuse only fixture setup, never its test assertions.
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        original=b'{"classname" "worldspawn"}\n'+crate()
        fixture.source.write_bytes(original)
        with patch.object(build_test_map.subprocess,'run',side_effect=fixture.compiler_success):
            build_test_map.build_map(fixture.tools,fixture.root)
        receipt=json.loads((fixture.bsp.parent/'build-success.json').read_text())
        prepared,count=hulls.bake(original)
        self.assertEqual(fixture.source.read_bytes(),original)
        self.assertEqual(fixture.bsp.with_suffix('.map').read_bytes(),prepared)
        self.assertEqual(receipt['map_sha256'],hashlib.sha256(original).hexdigest())
        expected={'version':hulls.VERSION,'count':count,'compiled_map_sha256':hashlib.sha256(prepared).hexdigest()}
        self.assertEqual(receipt['prop_hulls'],expected)
        stage=test_runtime_tools.StagingTests('test_existing_runtime_is_never_overwritten')
        stage.setUp();self.addCleanup(stage.doCleanups)
        (stage.root/'mygame/maps/tpp_test.map').write_bytes(original)
        receipt['bsp_sha256']=hashlib.sha256(stage.bsp.read_bytes()).hexdigest()
        stage.receipt.write_text(json.dumps(receipt))
        stage_runtime.stage_runtime(stage.root,'build-runtime-hulls')
        receipt['prop_hulls']['version']=hulls.VERSION-1
        stage.receipt.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(RuntimeError,'hull receipt'):
            stage_runtime.stage_runtime(stage.root,'build-runtime-old-hull-version')
        self.assertFalse((stage.root/'build-runtime-old-hull-version').exists())
        receipt['prop_hulls']['version']=hulls.VERSION
        receipt['prop_hulls']['count']=999
        stage.receipt.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(RuntimeError,'hull receipt'):
            stage_runtime.stage_runtime(stage.root,'build-runtime-stale-hulls')
        self.assertFalse((stage.root/'build-runtime-stale-hulls').exists())


if __name__=='__main__':
    unittest.main()
