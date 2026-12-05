"""Opt-in single-sample masonry variation, independent of the accepted paths."""
from pathlib import Path
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function
import test_camera_aim
from test_sky_clouds import shader_harness

ROOT = Path(__file__).resolve().parents[1]


class MasonryVariationTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_gate_and_priority(self):
        tess = (ROOT / 'src/refresh/tess.c').read_text()
        header = (ROOT / 'src/refresh/gl.h').read_text()
        defines = header[header.index('#define GLS_DEFAULT '):header.index('typedef enum {\n    VERT_ATTR_POS')]
        gate = extract_function(tess, 'static bool GL_HeathenSurfaceMaterial(')
        gate += extract_function(tess, 'static bool GL_UseHeathenMasonry(')
        gate += extract_function(tess, 'static glStateBits_t GL_HeathenMasonryState(')
        source = '#define USE_NEW_GAME_API 1\n#include "shared/shared.h"\n#include <assert.h>\n' + defines + '''
struct image { unsigned texnum2; } image;
struct tex { const char *name; void *next; struct image *image; } tex;
typedef uint64_t glStateBits_t;
typedef struct { uint64_t statebits; struct tex *texinfo; } mface_t;
static int backend_shader, legacy_backend, gl_world, other_entity;
static int *gl_backend=&backend_shader;
static struct { int *ent; } glr;
static cvar_t enabled, selected, lightmap;
static cvar_t *gl_heathen_masonry=&enabled,*gl_heathen_masonrytexture=&selected,*gl_lightmap=&lightmap;
''' + gate + '''
int main(void) {
 mface_t s={.texinfo=&tex}; tex.name="imported/masonry_dark_v1"; tex.image=&image;
 glr.ent=&gl_world; enabled.integer=1; selected.string="imported/masonry_dark_v1";
 assert(GL_UseHeathenMasonry(&s));
 assert(GL_HeathenMasonryState()==GLS_HEATHEN_MASONRY);
 enabled.integer=2; assert(GL_UseHeathenMasonry(&s)); assert(GL_HeathenMasonryState()==GLS_HEATHEN_MASONRY_WARP); enabled.integer=1;
 tex.name="imported/masonry_dark_v10"; assert(!GL_UseHeathenMasonry(&s));
 tex.name="imported/masonry_dark_v1"; enabled.integer=0; assert(!GL_UseHeathenMasonry(&s)); enabled.integer=1;
 selected.string=""; assert(!GL_UseHeathenMasonry(&s)); selected.string="  imported/masonry_dark_v1 ";
 gl_backend=&legacy_backend; assert(!GL_UseHeathenMasonry(&s)); gl_backend=&backend_shader;
 glr.ent=&other_entity; assert(!GL_UseHeathenMasonry(&s)); glr.ent=&gl_world;
 lightmap.integer=1; assert(!GL_UseHeathenMasonry(&s)); lightmap.integer=0;
 tex.next=&image; assert(!GL_UseHeathenMasonry(&s)); tex.next=NULL;
 image.texnum2=1; assert(!GL_UseHeathenMasonry(&s)); image.texnum2=0;
 uint64_t excluded[]={GLS_WARP_ENABLE,GLS_SCROLL_ENABLE,GLS_ALPHATEST_ENABLE,
 GLS_BLEND_BLEND,GLS_BLEND_ADD,GLS_BLEND_MODULATE,GLS_CLASSIC_SKY,GLS_DEFAULT_SKY};
 for(int i=0;i<q_countof(excluded);i++) {s.statebits=excluded[i];assert(!GL_UseHeathenMasonry(&s));}
 return 0;
}
'''
        self.compile_run(source)
        draw = extract_function(tess, 'static void GL_DrawFace(')
        self.assertLess(draw.index('GL_UseHeathenGround(surf)'), draw.index('GL_UseHeathenSurface(surf)'))
        self.assertLess(draw.index('GL_UseHeathenSurface(surf)'), draw.index('GL_UseHeathenMasonry(surf)'))
        self.assertLess(draw.index('state |= GL_HeathenMasonryState()'), draw.index('tess.flags != state'))
        self.assertIn('GLS_HEATHEN_MASONRY_WARP', header[header.index('#define GLS_SHADER_MASK'):header.index('#define GLS_UNIFORM_MASK')])

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_shaders_and_optional_link(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = shader_harness(path).replace('GLS_MESH_MD5|GLS_MESH_SHADE};', '''GLS_MESH_MD5|GLS_MESH_SHADE,
 GLS_HEATHEN_MASONRY,
 GLS_HEATHEN_MASONRY|GLS_LIGHTMAP_ENABLE|GLS_TEXTURE_REPLACE,
 GLS_HEATHEN_MASONRY|GLS_LIGHTMAP_ENABLE|GLS_FOG_HEIGHT|GLS_FOG_GLOBAL|GLS_BLOOM_GENERATE,
 GLS_HEATHEN_MASONRY_WARP,
 GLS_HEATHEN_MASONRY_WARP|GLS_LIGHTMAP_ENABLE|GLS_TEXTURE_REPLACE,
 GLS_HEATHEN_MASONRY_WARP|GLS_LIGHTMAP_ENABLE|GLS_FOG_HEIGHT|GLS_FOG_GLOBAL|GLS_BLOOM_GENERATE};''')
            source = source.replace('k<7;', 'k<13;')
            source = source.replace('data[buf.cursize]=0;', '''data[buf.cursize]=0;
 if(k>=7 && k<10 && stage) {
  assert(strstr((char *)data,"texture(u_texture, v_tc)"));
  assert(strstr((char *)data,"vec4 diffuse = hf_masonry()"));
  assert(!strstr((char *)data,"hs_sample"));
  if(k>=8)assert(strstr((char *)data,"diffuse.rgb *= (lightmap.rgb + u_add) * u_modulate"));
 }
 if(k>=10 && stage) {
  assert(strstr((char *)data,"return texture(u_texture, v_tc + offset)"));
  assert(strstr((char *)data,"vec4 diffuse = hf_masonry_warp()"));
  assert(!strstr((char *)data,"hs_sample"));
  if(k>=11)assert(strstr((char *)data,"diffuse.rgb *= (lightmap.rgb + u_add) * u_modulate"));
 }''')
            (path / 'test.c').write_text(source)
            command = ['cc', '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1', '-DUSE_PROTOCOL_EXTENSIONS=1',
                       '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                       str(path / 'test.c'), '-lm', '-o', str(path / 'test')]
            if os.environ.get('HEATHEN_SANITIZE'):
                command[1:1] = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(len(list(path.glob('*.frag'))), 39)
            validator = os.environ.get('GLSLANG_VALIDATOR') or shutil.which('glslangValidator') or shutil.which('glslang')
            if validator:
                for vertex in path.glob('*.vert'):
                    if vertex.name.startswith('0-'):
                        continue
                    result = subprocess.run([validator, '-l', str(vertex), str(vertex.with_suffix('.frag'))], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, vertex.name + '\n' + result.stdout + result.stderr)

    def test_defaults_and_no_shifted_or_blended_samples(self):
        main = (ROOT / 'src/refresh/main.c').read_text()
        self.assertIn('Cvar_Get("gl_heathen_masonry", "0", 0)', main)
        self.assertIn('Cvar_Get("gl_heathen_masonrytexture", "", 0)', main)
        shader = (ROOT / 'src/refresh/shader.c').read_text()
        function = extract_function(shader, 'static void write_heathen_masonry(')
        self.assertEqual(function.count('texture(u_texture, v_tc)'), 1)
        self.assertIn('hm_broad(v_tc / 6.0)', function)
        self.assertIn('* 0.08', function)
        self.assertNotIn('textureGrad', function)
        self.assertNotIn('base.a', function)
        self.assertIn('set gl_heathen_groundscale 0.75', (ROOT / 'mygame/heathen-ground-preview.cfg').read_text())

    def test_smooth_bounded_macro_at_cell_edges(self):
        def fract(x): return x - math.floor(x)
        def h(x, y): return fract(math.sin(x*127.1 + y*311.7)*43758.5453)
        def noise(x, y):
            a, b = math.floor(x), math.floor(y)
            fx, fy = fract(x), fract(y)
            fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
            return ((1-fx)*(1-fy)*h(a,b)+fx*(1-fy)*h(a+1,b)+
                    (1-fx)*fy*h(a,b+1)+fx*fy*h(a+1,b+1))
        for axis in (0, 1):
            for boundary in (-8, -1, 0, 1, 8):
                for other in (-4.17, 0.0, 1.29):
                    lo, hi = [other, other], [other, other]
                    lo[axis], hi[axis] = boundary-1e-7, boundary+1e-7
                    self.assertAlmostEqual(noise(*lo), noise(*hi), places=6)
                    for p in (lo, hi):
                        factor = 1 + (noise(*p)*2-1)*.08
                        self.assertTrue(.92 <= factor <= 1.08)


    def test_warp_continuity_bounds_and_nonperiodicity(self):
        shader = (ROOT / 'src/refresh/shader.c').read_text()
        function = extract_function(shader, 'static void write_heathen_masonry_warp(')
        self.assertIn('hmw_field(v_tc / 2.5)', function)
        self.assertIn('* 0.15', function)
        self.assertEqual(function.count('texture(u_texture, v_tc + offset)'), 1)
        self.assertNotIn('textureGrad', function)
        def fract(x): return x - math.floor(x)
        def h(x, y, a, b): return fract(math.sin(x*a + y*b)*43758.5453)
        def field(u, v, a, b):
            x, y = u/2.5, v/2.5
            i, j = math.floor(x), math.floor(y)
            fx, fy = fract(x), fract(y)
            fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
            return ((1-fx)*(1-fy)*h(i,j,a,b)+fx*(1-fy)*h(i+1,j,a,b)+
                    (1-fx)*fy*h(i,j+1,a,b)+fx*fy*h(i+1,j+1,a,b))
        def offset(u, v):
            return tuple((field(u,v,a,b)*2-1)*.15 for a,b in ((127.1,311.7),(269.5,183.3)))
        for axis in (0, 1):
            for boundary in (-10.0, -2.5, 0.0, 2.5, 10.0):
                for other in (-4.17, 0.0, 1.29):
                    lo, hi = [other,other], [other,other]
                    lo[axis], hi[axis] = boundary-1e-7, boundary+1e-7
                    for x,y in zip(offset(*lo), offset(*hi)):
                        self.assertAlmostEqual(x,y,places=6)
                        self.assertTrue(-.15 <= x <= .15)
        # Maximum partial derivative is 2*amplitude*1.5/lattice scale.
        # Each row's perturbation sum stays below one, so no local fold.
        self.assertLess(2 * (2*.15*1.5/2.5), 1)
        self.assertGreater(max(abs(a-b) for a,b in zip(offset(.3,.7),offset(1.3,.7))), .001)


if __name__ == '__main__':
    unittest.main()
