"""Original outdoor slice: source safety, sealed real BSP and native traversal."""
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

import test_player_collision
from test_prop_hulls import hulls

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'mygame/maps/tpp_exterior.map'
import check_exterior_assets as assets


def world_brushes(data):
    _, end = next(hulls.entities(data))
    result = []
    pattern = rb'\{\s*\n((?:\([^\n]+\n)+)\}'
    for brush in re.finditer(pattern, data[:end]):
        planes, vertices = [], []
        for line in brush[1].splitlines():
            points = [tuple(map(float, point.split())) for point in re.findall(rb'\(\s*([^()]+)\s*\)', line)]
            if len(points) != 3 or any(len(point) != 3 for point in points):
                raise AssertionError('Expected three finite plane points')
            vertices.extend(points)
            p0, p1, p2 = points
            a = [x-y for x,y in zip(p0,p1)]
            b = [x-y for x,y in zip(p2,p1)]
            normal = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
            length = math.sqrt(sum(n*n for n in normal))
            if length == 0:
                raise AssertionError('Degenerate plane')
            normal = [n/length for n in normal]
            planes.append((*normal, sum(x*y for x,y in zip(normal,p0))))
        if len(planes) != 6:
            raise AssertionError('Expected six authored hull faces')
        for axis in range(3):
            for sign in (-1,1):
                normal = [0,0,0];normal[axis] = sign
                plane = (*normal, max(sign*p[axis] for p in vertices))
                if not any(all(abs(a-b)<.000001 for a,b in zip(plane,other)) for other in planes):
                    planes.append(plane)  # Native QBSP axial swept-box bevels.
        result.append(planes)
    return result


class ExteriorMapTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    def test_isolated_map_assets_spawns_and_static_props_no_campaign_or_auto_combat(self):
        data = SOURCE.read_bytes()
        entities = list(hulls.entities(data))
        props = [dict((k,v) for k,v,_,_ in pairs) for pairs,_ in entities]
        self.assertEqual(props[0][b'classname'], b'worldspawn')
        self.assertEqual(props[0][b'sky'], b'heathen_sunny_v2')
        self.assertEqual(sum(p[b'classname']==b'info_player_start' for p in props),1)
        self.assertEqual(sum(p[b'classname']==b'info_player_coop' for p in props),3)
        self.assertEqual({p[b'classname'] for p in props},
                         {b'worldspawn',b'info_player_start',b'info_player_coop',b'misc_heathen_crate'})
        spawns = [tuple(map(float,p[b'origin'].split())) for p in props if p[b'classname'].startswith(b'info_player_')]
        for i,spawn in enumerate(spawns):
            self.assertEqual(spawn[2],24)
            for other in spawns[i+1:]:
                self.assertGreaterEqual(math.dist(spawn,other),64)
        textures = {line.rsplit(b')',1)[1].split()[0] for line in data.splitlines() if line.startswith(b'(')}
        self.assertEqual(textures,{b'imported/dirt_2',b'heathen/rock',b'heathen/stone',b'heathen/wood',b'heathen/sky'})
        for line in data.splitlines():
            if b') imported/dirt_2 ' in line:
                self.assertIn(b'0 0 0 1.5 1.5 1 0 0', line)
        compiled,count = hulls.bake(data)
        self.assertEqual(count,5)
        self.assertNotEqual(compiled,data)
        self.assertEqual(SOURCE.read_bytes(),data)
        for prop in props:
            if prop[b'classname']==b'misc_heathen_crate':
                self.assertEqual(prop[b'crate_collision'],b'1')
                self.assertNotIn(b'spawnflags',prop)
        brushes = world_brushes(compiled)
        self.assertGreater(len(brushes),40)
        for planes in brushes:
            for plane in planes:
                self.assertTrue(all(math.isfinite(value) and abs(value)<=4096 for value in plane))
        # This map must never replace the accepted startup map or auto-run here.
        self.assertNotIn('tpp_exterior', (ROOT/'mygame/heathen-test.cfg').read_text())
        self.assertTrue((ROOT/'mygame/maps/tpp_test.map').is_file())

    def test_read_only_asset_preflight_missing_native_size_mismatch_and_invalid_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runtime=root/'build-runtime-exterior-test';runtime.mkdir()
            paths=assets.required_assets(root,runtime)
            tga=bytearray(18);tga[2]=2;struct.pack_into('<HHB',tga,12,64,64,24)
            tga=bytes(tga)+bytes((120,90,60))*(64*64)
            wal=bytearray(100);struct.pack_into('<II',wal,32,64,64)
            for path in paths:
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(tga if path.suffix=='.tga' else bytes(wal) if path.suffix=='.wal'
                                 else b'IDP2'+struct.pack('<I',8)+bytes(60))
            before={path:path.read_bytes() for path in paths}
            self.assertEqual(len(assets.check_assets(root,runtime.name)),15)
            self.assertEqual({path:path.read_bytes() for path in paths},before)
            source=root/'mygame/textures/imported/dirt_2.tga'
            source.write_bytes(tga[:18]+bytes((121,90,60))*(64*64))
            with self.assertRaisesRegex(RuntimeError,'differs'):
                assets.check_assets(root,runtime.name)
            source.write_bytes(tga)
            bad=bytearray(tga);struct.pack_into('<H',bad,12,128);source.write_bytes(bad)
            with self.assertRaisesRegex(RuntimeError,'native 64x64'):
                assets.check_assets(root,runtime.name)
            source.write_bytes(tga)
            paths[-1].unlink()
            with self.assertRaisesRegex(RuntimeError,'Missing'):
                assets.check_assets(root,runtime.name)
            self.assertFalse(paths[-1].exists())  # No fallback generation/copy.
            for name in ('../build-runtime-exterior-test','/tmp/build-runtime','other'):
                with self.assertRaisesRegex(RuntimeError,'Runtime name'):
                    assets.check_assets(root,name)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival(self):
        compiled,_ = hulls.bake(SOURCE.read_bytes())
        brushes = world_brushes(compiled)
        planes = [plane for brush in brushes for plane in brush]
        entries = ',\n'.join('{'+','.join(f'{value:.9f}f' for value in plane)+'}' for plane in planes)
        spans,first = [],0
        for brush in brushes:
            spans.append((first,len(brush)));first+=len(brush)
        source = ('#include "'+str(ROOT/'src/common/cmodel.c')+'"\n' +
                  '#include "'+str(ROOT/'src/common/pmove/common.c')+'"\n' +
                  '#include "'+str(ROOT/'src/common/pmove/new.c')+'"\n#include <assert.h>\n')
        source += 'static const float input[][4]={'+entries+'};\n'
        source += 'static const int spans[][2]={'+','.join('{%d,%d}'%span for span in spans)+'};\n'
        source += r'''
void q_noreturn Com_Error(error_type_t code,const char *fmt,...) {abort();}
void Com_LPrintf(print_type_t type,const char *fmt,...) {}
static cplane_t planes[q_countof(input)];static mbrushside_t sides[q_countof(input)];
static mbrush_t brushes[q_countof(spans)],*list[q_countof(spans)];static mleaf_t leaf;
static trace_t collide(const vec3_t start,const vec3_t lo,const vec3_t hi,const vec3_t end,int mask) {
 trace_t t;CM_BoxTrace(&t,start,end,lo,hi,(mnode_t *)&leaf,mask?mask:MASK_PLAYERSOLID,true);
 if(t.fraction<1 || t.startsolid)t.ent=(void *)1;return t;
}
static int contents(const vec3_t p){return 0;}
static void build_world(void) {
 for(int i=0;i<q_countof(input);i++) {
  for(int j=0;j<3;j++){planes[i].normal[j]=input[i][j];if(input[i][j]<0)planes[i].signbits|=1<<j;}
  planes[i].type=3;planes[i].dist=input[i][3];sides[i].plane=&planes[i];sides[i].texinfo=&nulltexinfo;
 }
 for(int i=0;i<q_countof(spans);i++) {
  brushes[i]=(mbrush_t){.contents=CONTENTS_SOLID,.numsides=spans[i][1],.firstbrushside=sides+spans[i][0]};
  list[i]=&brushes[i];
 }
 leaf=(mleaf_t){.contents={CONTENTS_SOLID,CONTENTS_SOLID},.numleafbrushes=q_countof(spans),.firstleafbrush=list};
}
static void walk(pmove_new_t *player,const pmoveParams_t *params,float x,float y) {
 for(int i=0;i<1500;i++) {
  float dx=x-player->s.origin[0]*.125f,dy=y-player->s.origin[1]*.125f;
  if(hypotf(dx,dy)<8)return;
  player->cmd=(usercmd_t){.msec=16,.forwardmove=180};
  player->cmd.angles[YAW]=ANGLE2SHORT(RAD2DEG(atan2f(dy,dx)));
  PmoveNew(player,params);
  assert(player->s.origin[2]>=24*8 && player->s.origin[2]<300*8);
 }
 fprintf(stderr,"Blocked at %.2f %.2f %.2f toward %.0f %.0f\n",player->s.origin[0]*.125f,
         player->s.origin[1]*.125f,player->s.origin[2]*.125f,x,y);abort();
}
int main(void) {
 build_world();pmoveParams_t params;PmoveInit(&params);PmoveEnableExt(&params);
 pmove_new_t player={0};player.trace=collide;player.pointcontents=contents;
 player.s.pm_type=PM_NORMAL;VectorSet(player.s.origin,-96*8,-1216*8,24*8);player.s.gravity=800;
 walk(&player,&params,-512,-1152);walk(&player,&params,-512,-704);
 assert(fabsf(player.s.origin[2]*.125f-88)<.3f);
 walk(&player,&params,-512,128);walk(&player,&params,-512,576);
 assert(fabsf(player.s.origin[2]*.125f-152)<.3f);
 walk(&player,&params,-512,800);walk(&player,&params,0,896);
 walk(&player,&params,576,896);walk(&player,&params,576,480);
 walk(&player,&params,576,-256);assert(fabsf(player.s.origin[2]*.125f-24)<.3f);
 walk(&player,&params,448,-832);walk(&player,&params,256,-1216);walk(&player,&params,-96,-1216);
 assert(fabsf(player.s.origin[2]*.125f-24)<.3f && player.maxs[0]==12);
 // Co-op spawn positions and the open combat floor are not inside geometry.
 vec3_t lo={-12,-12,-24},hi={12,12,32};
 for(int x=-96;x<=96;x+=64) {
  vec3_t p={x,-1216,24.125f};trace_t t=collide(p,lo,hi,p,0);assert(!t.startsolid);
 }
 vec3_t p={0,896,152.125f};trace_t t=collide(p,lo,hi,p,0);assert(!t.startsolid);
 return 0;
}
'''
        self.compile_run(source,client=True)

    @unittest.skipUnless(os.environ.get('HEATHEN_QBSP'),'Optional real ericw QBSP')
    def test_real_qbsp_seals_with_five_hulls_and_optional_vis(self):
        from generate_blockout import generate_assets
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);game=root/'mygame';generate_assets(game)
            compiled,count=hulls.bake(SOURCE.read_bytes());self.assertEqual(count,5)
            path=root/'tpp_exterior.map';path.write_bytes(compiled)
            run=subprocess.run([os.environ['HEATHEN_QBSP'],'-q2bsp','-leaktest','-nodefaultpaths',
                                '-path',str(game),str(path)],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertFalse(path.with_suffix('.pts').exists(),run.stdout+run.stderr)
            self.assertFalse(path.with_suffix('.lin').exists(),run.stdout+run.stderr)
            self.assertTrue(path.with_suffix('.prt').is_file(),run.stdout+run.stderr)
            bsp=path.with_suffix('.bsp')
            data=bsp.read_bytes();self.assertEqual(data[:8],b'IBSP'+struct.pack('<i',38))
            start,length=struct.unpack_from('<ii',data,8)
            entities=data[start:start+length]
            self.assertEqual(entities.count(b'"crate_collision" "1"'),5)
            self.assertEqual(entities.count(b'"spawnflags" "1"'),5)
            if os.environ.get('HEATHEN_VIS'):
                run=subprocess.run([os.environ['HEATHEN_VIS'],str(bsp)],capture_output=True,text=True)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                data=bsp.read_bytes();_,length=struct.unpack_from('<ii',data,8+3*8)
                self.assertGreater(length,0)


if __name__=='__main__':
    unittest.main()
