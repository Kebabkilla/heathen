"""Separate opt-in UV-space anti-repetition for ordinary static world faces."""
from pathlib import Path
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function
from test_sky_clouds import shader_harness
import test_camera_aim

ROOT = Path(__file__).resolve().parents[1]


class SurfaceAntitileTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_production_gate_exact_names_orientations_and_exclusions(self):
        tess = (ROOT / 'src/refresh/tess.c').read_text()
        header = (ROOT / 'src/refresh/gl.h').read_text()
        defines = header[header.index('#define GLS_DEFAULT '):header.index('typedef enum {\n    VERT_ATTR_POS')]
        gate = extract_function(tess, 'static bool GL_HeathenSurfaceMaterial(') + '\n'
        gate += extract_function(tess, 'static bool GL_UseHeathenSurface(')
        source = '#define USE_NEW_GAME_API 1\n#include "shared/shared.h"\n#include <assert.h>\n' + defines + '''
struct image { unsigned texnum2; } image;
struct tex { const char *name; void *next; struct image *image; } tex;
typedef struct { int statebits; struct tex *texinfo; } mface_t;
static int backend_shader, legacy_backend, gl_world, other_entity;
static int *gl_backend = &backend_shader;
static struct { int *ent; } glr;
static cvar_t enabled, selected, lightmap;
static cvar_t *gl_heathen_surface=&enabled,*gl_heathen_surfacetexture=&selected,*gl_lightmap=&lightmap;
''' + gate + '''
int main(void) {
 mface_t s={.texinfo=&tex}; tex.name="imported/cobble1";tex.image=&image;
 glr.ent=&gl_world;enabled.integer=1;selected.string="imported/cobble1 imported/masonry_dark_v1";
 assert(GL_UseHeathenSurface(&s));
 tex.name="imported/masonry_dark_v1";assert(GL_UseHeathenSurface(&s));
 tex.name="imported/masonry_dark_v10";assert(!GL_UseHeathenSurface(&s));
 tex.name="imported/masonry_dark_v1.tga";assert(!GL_UseHeathenSurface(&s));
 tex.name="";assert(!GL_UseHeathenSurface(&s));
 tex.name="imported/cobble1";selected.string="imported/*";assert(!GL_UseHeathenSurface(&s));
 selected.string=" \\timported/cobble1 \\n";assert(GL_UseHeathenSurface(&s));
 enabled.integer=0;assert(!GL_UseHeathenSurface(&s));enabled.integer=1;
 gl_backend=&legacy_backend;assert(!GL_UseHeathenSurface(&s));gl_backend=&backend_shader;
 glr.ent=&other_entity;assert(!GL_UseHeathenSurface(&s));glr.ent=&gl_world;
 lightmap.integer=1;assert(!GL_UseHeathenSurface(&s));lightmap.integer=0;
 tex.next=&image;assert(!GL_UseHeathenSurface(&s));tex.next=NULL;
 image.texnum2=1;assert(!GL_UseHeathenSurface(&s));image.texnum2=0;
 int excluded[]={GLS_WARP_ENABLE,GLS_SCROLL_ENABLE,GLS_ALPHATEST_ENABLE,
                 GLS_BLEND_BLEND,GLS_BLEND_ADD,GLS_BLEND_MODULATE,GLS_CLASSIC_SKY,GLS_DEFAULT_SKY};
 for(int i=0;i<q_countof(excluded);i++) {s.statebits=excluded[i];assert(!GL_UseHeathenSurface(&s));}
 return 0;
}
'''
        self.compile_run(source)
        draw = extract_function(tess, 'static void GL_DrawFace(')
        self.assertIn('else if (GL_UseHeathenSurface(surf))', draw)
        self.assertLess(draw.index('GL_UseHeathenGround(surf)'), draw.index('GL_UseHeathenSurface(surf)'))
        self.assertLess(draw.index('state |= GLS_HEATHEN_SURFACE'), draw.index('tess.flags != state'))
        for mask in ('GLS_SHADER_MASK', 'GLS_UNIFORM_MASK'):
            start = header.index('#define ' + mask)
            self.assertIn('GLS_HEATHEN_SURFACE', header[start:header.index('\n#define', start + 1)])

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_shader_generation_across_profiles_and_optional_glsl_link(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = shader_harness(path)
            source = source.replace('GLS_MESH_MD5|GLS_MESH_SHADE};', '''GLS_MESH_MD5|GLS_MESH_SHADE,
 GLS_HEATHEN_SURFACE,
 GLS_HEATHEN_SURFACE|GLS_LIGHTMAP_ENABLE|GLS_TEXTURE_REPLACE,
 GLS_HEATHEN_SURFACE|GLS_LIGHTMAP_ENABLE|GLS_FOG_HEIGHT|GLS_FOG_GLOBAL|GLS_BLOOM_GENERATE};''')
            source = source.replace('k<7;', 'k<10;')
            source = source.replace('data[buf.cursize]=0;', '''data[buf.cursize]=0;
 if(k>=7 && stage) {
  assert(strstr((char *)data,"vec2 uv = v_tc"));
  assert(strstr((char *)data,"textureGrad(u_texture, uv + hs_hash(cell), dx, dy)"));
  assert(strstr((char *)data,"vec4 diffuse = hf_surface()"));
  if(k>=8)assert(strstr((char *)data,"diffuse.rgb *= (lightmap.rgb + u_add) * u_modulate"));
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
            self.assertEqual(len(list(path.glob('*.frag'))), 30)
            validator = os.environ.get('GLSLANG_VALIDATOR') or shutil.which('glslangValidator') or shutil.which('glslang')
            if validator:
                for vertex in path.glob('*.vert'):
                    if vertex.name.startswith('0-'):
                        continue
                    result = subprocess.run([validator, '-l', str(vertex), str(vertex.with_suffix('.frag'))],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, vertex.name + '\n' + result.stdout + result.stderr)

    def test_weighted_offset_samples_are_continuous_across_grid_cells(self):
        # CPU surrogate: same lattice, hash, weighting and periodic sampling as
        # the generated shader, including negative UVs and cell boundaries.
        def fract(x):
            return x - math.floor(x)

        def sample(uv, cell):
            h = [fract(math.sin(cell[0]*a + cell[1]*b)*43758.5453)
                 for a, b in ((127.1, 311.7), (269.5, 183.3))]
            return (math.sin(2*math.pi*(uv[0]+h[0])) +
                    math.cos(2*math.pi*(uv[1]+h[1]))) * .25 + .5

        def blended(uv):
            grid = [v*.5 for v in uv]
            cell = [math.floor(v) for v in grid]
            f = [fract(v) for v in grid]
            f = [v*v*(3-2*v) for v in f]
            weights = ((1-f[0])*(1-f[1]), f[0]*(1-f[1]),
                       (1-f[0])*f[1], f[0]*f[1])
            nodes = (cell, (cell[0]+1,cell[1]), (cell[0],cell[1]+1),
                     (cell[0]+1,cell[1]+1))
            return sum(w*sample(uv, n) for w, n in zip(weights, nodes))

        for axis in (0, 1):
            for boundary in (-8, -2, 0, 2, 8):
                for other in (-3.71, 0, 1.27):
                    low, high = [other, other], [other, other]
                    low[axis], high[axis] = boundary-1e-7, boundary+1e-7
                    self.assertAlmostEqual(blended(low), blended(high), places=5)
        self.assertGreater(max(abs(blended((x, .31))-blended((x+1, .31)))
                               for x in (.2, .4, .8, 1.2, 2.3)), .01)

    def test_defaults_keep_existing_dirt_and_orientation_unchanged(self):
        main = (ROOT / 'src/refresh/main.c').read_text()
        shader = (ROOT / 'src/refresh/shader.c').read_text()
        self.assertIn('Cvar_Get("gl_heathen_surface", "0", 0)', main)
        self.assertIn('Cvar_Get("gl_heathen_surfacetexture", "", 0)', main)
        self.assertIn('set gl_heathen_groundtexture "imported/earth_base_v1 imported/dirt_2"',
                      (ROOT / 'mygame/heathen-ground-preview.cfg').read_text())
        function = extract_function(shader, 'static void write_heathen_surface(')
        self.assertIn('vec2 uv = v_tc;', function)
        self.assertIn('textureGrad(u_texture, uv + hs_hash(cell), dx, dy)', function)
        self.assertNotIn('hg_turn', function)
        self.assertNotIn('u_heathen_ground', function)
        self.assertIn('mix(mix(a, b, f.x), mix(c, d, f.x), f.y)', function)


if __name__ == '__main__':
    unittest.main()
