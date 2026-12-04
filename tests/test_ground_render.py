"""Opt-in production ground gate, generated GLSL, and sampling continuity."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function
from test_sky_clouds import shader_harness

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))


def smooth(x):
    return x * x * (3 - 2 * x)


def hashed(cell):
    x, y = cell
    return tuple((math.sin(x * a + y * b) * 43758.5453) % 1
                 for a, b in ((127.1, 311.7), (269.5, 183.3), (419.2, 371.9)))


def turn(p, n):
    x, y = p
    return ((x, y), (-y, x), (-x, -y), (y, -x))[n]


def sample(uv, cell):
    # A continuous periodic surrogate, not a claim to evaluate GPU filtering.
    h = hashed(cell)
    x, y = turn(uv, int(h[2] * 4))
    return .5 + .25 * math.sin((x + h[0]) * math.tau) + .25 * math.cos((y + h[1]) * math.tau)


def blended(uv):
    grid = tuple(x * .5 for x in uv)
    cell = tuple(math.floor(x) for x in grid)
    f = tuple(smooth(x - c) for x, c in zip(grid, cell))
    weights = ((1-f[0])*(1-f[1]), f[0]*(1-f[1]), (1-f[0])*f[1], f[0]*f[1])
    nodes = ((cell[0], cell[1]), (cell[0]+1, cell[1]),
             (cell[0], cell[1]+1), (cell[0]+1, cell[1]+1))
    return sum(w * sample(uv, n) for w, n in zip(weights, nodes)), weights


class GroundRenderTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_production_selector_exact_material_world_upward_opaque_glsl_only(self):
        tess = (ROOT/'src/refresh/tess.c').read_text()
        header = (ROOT/'src/refresh/gl.h').read_text()
        defines = header[header.index('#define GLS_DEFAULT '):header.index('typedef enum {\n    VERT_ATTR_POS')]
        gate = extract_function(tess, 'static bool GL_HeathenGroundMaterial(') + '\n'
        gate += extract_function(tess, 'static bool GL_UseHeathenGround(')
        source = '#define USE_NEW_GAME_API 1\n#include "shared/shared.h"\n#include <assert.h>\n' + defines + '''
#define DSURF_PLANEBACK 1
struct image { unsigned texnum2; } image;
struct tex { const char *name; void *next; struct image *image; } tex;
struct plane { float normal[3]; } plane;
typedef struct { struct plane *plane; int drawflags,statebits; struct tex *texinfo; } mface_t;
static int backend_shader, legacy_backend, gl_world, other_entity;
static int *gl_backend = &backend_shader;
static struct { int *ent; } glr;
static cvar_t enabled, selected, lightmap;
static cvar_t *gl_heathen_ground=&enabled,*gl_heathen_groundtexture=&selected,*gl_lightmap=&lightmap;
''' + gate + '''
int main(void) {
 mface_t s={.plane=&plane,.texinfo=&tex};
 plane.normal[2]=1;tex.name="imported/earth_base_v1";tex.image=&image;
 glr.ent=&gl_world;enabled.integer=1;selected.string="imported/earth_base_v1";
 assert(GL_UseHeathenGround(&s));
 enabled.integer=0;assert(!GL_UseHeathenGround(&s));enabled.integer=1;
 selected.string="";assert(!GL_UseHeathenGround(&s));
 selected.string="imported/earth";assert(!GL_UseHeathenGround(&s));
 selected.string="imported/earth_base_v1.tga";assert(!GL_UseHeathenGround(&s));
 selected.string="  imported/earth_base_v1\\timported/dirt_2  ";
 assert(GL_UseHeathenGround(&s));
 tex.name="imported/dirt_2";assert(GL_UseHeathenGround(&s));
 tex.name="imported/dirt_20";assert(!GL_UseHeathenGround(&s));
 tex.name="imported/dirt_2.tga";assert(!GL_UseHeathenGround(&s));
 tex.name="";assert(!GL_UseHeathenGround(&s));
 tex.name="imported/earth_base_v1";
 selected.string="imported/*";assert(!GL_UseHeathenGround(&s));
 selected.string="  imported/earth_base_v1\\timported/dirt_2  ";
 assert(GL_UseHeathenGround(&s));
 tex.name="heathen/brick";assert(!GL_UseHeathenGround(&s));tex.name="imported/earth_base_v1";
 gl_backend=&legacy_backend;assert(!GL_UseHeathenGround(&s));gl_backend=&backend_shader;
 glr.ent=&other_entity;assert(!GL_UseHeathenGround(&s));glr.ent=&gl_world;
 plane.normal[2]=0;assert(!GL_UseHeathenGround(&s));
 plane.normal[2]=-1;assert(!GL_UseHeathenGround(&s));
 s.drawflags=DSURF_PLANEBACK;assert(GL_UseHeathenGround(&s));
 s.drawflags=0;plane.normal[2]=.69f;assert(!GL_UseHeathenGround(&s));
 plane.normal[2]=.71f;assert(GL_UseHeathenGround(&s));plane.normal[2]=1;
 lightmap.integer=1;assert(!GL_UseHeathenGround(&s));lightmap.integer=0;
 tex.next=&image;assert(!GL_UseHeathenGround(&s));tex.next=NULL;
 image.texnum2=1;assert(!GL_UseHeathenGround(&s));image.texnum2=0;
 int excluded[]={GLS_WARP_ENABLE,GLS_SCROLL_ENABLE,GLS_ALPHATEST_ENABLE,
                 GLS_BLEND_BLEND,GLS_BLEND_ADD,GLS_BLEND_MODULATE,GLS_CLASSIC_SKY,GLS_DEFAULT_SKY};
 for(int i=0;i<q_countof(excluded);i++) {s.statebits=excluded[i];assert(!GL_UseHeathenGround(&s));}
 return 0;
}
'''
        self.compile_run(source)
        draw = extract_function(tess, 'static void GL_DrawFace(')
        self.assertLess(draw.index('state |= GLS_HEATHEN_GROUND'), draw.index('tess.flags != state'))
        self.assertIn('glStateBits_t state = surf->statebits', draw)
        for mask in ('GLS_SHADER_MASK', 'GLS_UNIFORM_MASK'):
            start = header.index('#define ' + mask)
            self.assertIn('GLS_HEATHEN_GROUND', header[start:header.index('\n#define', start+1)])

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_ground_shader_profiles_lightmap_fog_bloom_link(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = shader_harness(path)
            source = source.replace('GLS_MESH_MD5|GLS_MESH_SHADE};', '''GLS_MESH_MD5|GLS_MESH_SHADE,
 GLS_HEATHEN_GROUND,
 GLS_HEATHEN_GROUND|GLS_LIGHTMAP_ENABLE|GLS_TEXTURE_REPLACE,
 GLS_HEATHEN_GROUND|GLS_LIGHTMAP_ENABLE|GLS_FOG_HEIGHT|GLS_FOG_GLOBAL|GLS_BLOOM_GENERATE};''')
            source = source.replace('k<7;', 'k<10;')
            source = source.replace('data[buf.cursize]=0;', '''data[buf.cursize]=0;
 if(k>=7) {
  assert(strstr((char *)data,"v_world_pos"));
  if(stage) {
   assert(strstr((char *)data,"textureGrad"));
   assert(strstr((char *)data,"vec4 diffuse = hf_ground()"));
   if(k>=8)assert(strstr((char *)data,"diffuse.rgb *= (lightmap.rgb + u_add) * u_modulate"));
  }
 } else assert(!strstr((char *)data,"hg_sample"));''')
            (path/'test.c').write_text(source)
            command = ['cc','-std=c11','-fms-extensions','-DUSE_CLIENT=1','-DUSE_PROTOCOL_EXTENSIONS=1',
                       '-DUSE_'+sys.byteorder.upper()+'_ENDIAN=1','-I',str(ROOT/'inc'),
                       str(path/'test.c'),'-lm','-o',str(path/'test')]
            if os.environ.get('HEATHEN_SANITIZE'):
                command[1:1] = ['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie']
            result = subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            result = subprocess.run([str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(len(list(path.glob('*.frag'))),30)
            validator = os.environ.get('GLSLANG_VALIDATOR') or shutil.which('glslangValidator') or shutil.which('glslang')
            if validator:
                for vertex in path.glob('*.vert'):
                    if vertex.name.startswith('0-'):
                        continue  # glslang does not implement desktop 130 + ARB UBO.
                    result = subprocess.run([validator,'-l',str(vertex),str(vertex.with_suffix('.frag'))],
                                            capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,vertex.name+'\n'+result.stdout+result.stderr)

    def test_shared_lattice_blends_continuous_at_positive_negative_cell_boundaries(self):
        shader = (ROOT/'src/refresh/shader.c').read_text()
        for text in ('vec2 grid = uv * 0.5;', 'f = f * f * (3.0 - 2.0 * f);',
                     'mix(mix(a, b, f.x), mix(c, d, f.x), f.y)',
                     'vec2(127.1, 311.7)', '43758.5453'):
            self.assertIn(text,shader)
        for axis in (0,1):
            for boundary in (-8,-4,-2,0,2,4,8):
                for other in (-3.71,-.35,0,.87,5.29):
                    point = [other,other]
                    point[axis] = boundary
                    low,high = point.copy(),point.copy()
                    low[axis] -= 1e-7
                    high[axis] += 1e-7
                    self.assertAlmostEqual(blended(low)[0],blended(high)[0],places=5)
        for x in (-12.3,-.001,0,.7,17.2):
            for y in (-8.9,-.001,0,.51,14.2):
                value,weights = blended((x,y))
                self.assertAlmostEqual(sum(weights),1)
                self.assertTrue(all(0 <= w <= 1 for w in weights))
                self.assertTrue(0 <= value <= 1)
        # Unlike the original periodic surrogate, a one-tile offset is not
        # identically the same image everywhere after lattice randomization.
        self.assertGreater(max(abs(blended((x,.31))[0]-blended((x+1,.31))[0])
                               for x in (.2,.4,.8,1.2,2.3)), .01)

    def test_quarter_turns_preserve_orientation_and_texture_gradient_lengths(self):
        shader = (ROOT/'src/refresh/shader.c').read_text()
        self.assertIn('hg_turn(dx, turn), hg_turn(dy, turn)',shader)
        self.assertIn('vec2 dx = dFdx(uv);',shader)
        self.assertIn('vec2 dy = dFdy(uv);',shader)
        for n in range(4):
            ex,ey = turn((1,0),n),turn((0,1),n)
            self.assertEqual(ex[0]*ey[1]-ex[1]*ey[0],1)  # no reflections
            for v in ((.2,.7),(-1.7,3.1),(0,0)):
                self.assertAlmostEqual(sum(x*x for x in v),sum(x*x for x in turn(v,n)))

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_uniform_upload_clamps_and_rejects_nonfinite_inputs(self):
        shader = (ROOT/'src/refresh/shader.c').read_text()
        start = shader.index('    gls.u_block.heathen_ground[0] =')
        end = shader.index('\n}', start)
        upload = shader[start:end]
        source = '#include "shared/shared.h"\n#include <assert.h>\n'
        source += """
static struct { struct { float heathen_ground[4]; } u_block; } gls;
static cvar_t scale,macro;
static cvar_t *gl_heathen_groundscale=&scale,*gl_heathen_groundmacro=&macro;
static void upload(void) {
""" + upload + """
}
int main(void) {
 float inputs[]={-INFINITY,-100,0,.12f,.5f,1,100,INFINITY,NAN};
 for(int i=0;i<q_countof(inputs);i++) {
  scale.value=inputs[i];macro.value=inputs[i];upload();
  float *out=gls.u_block.heathen_ground;
  assert(isfinite(out[0]) && out[0]>=.25f && out[0]<=4);
  assert(isfinite(out[1]) && out[1]>=0 && out[1]<=.25f);
  if(!isfinite(inputs[i])) { assert(out[0]==.75f);assert(out[1]==.12f); }
  assert(out[2]==0 && out[3]==0);
 }
 scale.value=.75f;macro.value=.08f;upload();
 assert(gls.u_block.heathen_ground[0]==.75f && gls.u_block.heathen_ground[1]==.08f);
 return 0;
}
"""
        self.compile_run(source)

    def test_defaults_finite_bounds_uniform_layout_and_explicit_config(self):
        main = (ROOT/'src/refresh/main.c').read_text()
        self.assertIn('Cvar_Get("gl_heathen_ground", "0", 0)',main)
        self.assertIn('Cvar_Get("gl_heathen_groundtexture", "", 0)',main)
        shader = (ROOT/'src/refresh/shader.c').read_text()
        header = (ROOT/'src/refresh/gl.h').read_text()
        self.assertIn('vec4 u_heathen_ground;',shader)
        self.assertIn('vec4_t      heathen_ground;',header)
        self.assertIn('isfinite(gl_heathen_groundscale->value) ? Q_clipf(gl_heathen_groundscale->value, 0.25f, 4) : 0.75f',shader)
        self.assertIn('isfinite(gl_heathen_groundmacro->value) ? Q_clipf(gl_heathen_groundmacro->value, 0, 0.25f) : 0.12f',shader)
        self.assertIn('soil.rgb *= 1.0 + (broad * 2.0 - 1.0) * u_heathen_ground.y',shader)
        for strength in (0,.12,.25):
            for broad in (0,.5,1):
                self.assertTrue(.75 <= 1+(broad*2-1)*strength <= 1.25)
        config = (ROOT/'mygame/heathen-ground-preview.cfg').read_text()
        self.assertIn('set gl_heathen_groundtexture "imported/earth_base_v1 imported/dirt_2"',config)
        self.assertIn('set gl_heathen_groundscale 0.75',config)
        client=(ROOT/'mygame/heathen-client-test.cfg').read_text()
        self.assertIn('exec heathen-ground-preview.cfg',client)
        for name in ('heathen-test.cfg', 'heathen-join-test.cfg'):
            self.assertIn('exec heathen-client-test.cfg',(ROOT/'mygame'/name).read_text())
        self.assertIn('set gl_heathen_ground 1',config)
        import stage_runtime
        self.assertIn('heathen-ground-preview.cfg',stage_runtime.RUNTIME_CONFIGS)


if __name__ == '__main__':
    unittest.main()
