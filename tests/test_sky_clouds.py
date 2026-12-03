"""Actual shader-source generation; optional external GLSL compiler, no GPU claim."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


def shader_harness(directory):
    shader = (ROOT / 'src/refresh/shader.c').read_text()
    header = (ROOT / 'src/refresh/gl.h').read_text()
    source = '#define USE_MD5 1\n#include "shared/shared.h"\n#include "common/sizebuf.h"\n#include "common/common.h"\n#include <assert.h>\n'
    source += header[header.index('#define GLS_DEFAULT '):header.index('typedef enum {\n    VERT_ATTR_POS')]
    source += r'''
typedef uint64_t glStateBits_t;
#define QGL_VER(major,minor) ((major)*100+(minor))
#define QGL_CAP_SHADER_STORAGE (1<<14)
static struct { int ver_es,ver_sl,caps; } gl_config;
static struct { float bloom_sigma; } gl_static;
void *SZ_GetSpace(sizebuf_t *buf,size_t size) {
 assert(buf->cursize+size<buf->maxsize);void *p=buf->data+buf->cursize;buf->cursize+=size;return p;
}
size_t Q_vsnprintf(char *dst,size_t size,const char *fmt,va_list args){return vsnprintf(dst,size,fmt,args);}
void q_noreturn Com_Error(error_type_t code,const char *fmt,...){abort();}
'''
    source += shader[shader.index('#define MAX_SHADER_CHARS'):shader.index('static GLuint create_shader(')]
    source += r'''
int main(void){
 static byte data[MAX_SHADER_CHARS];
 glStateBits_t kinds[]={GLS_DEFAULT_SKY,GLS_DEFAULT_SKY|GLS_FOG_SKY,
   GLS_DEFAULT_SKY|GLS_FOG_SKY|GLS_BLOOM_GENERATE,GLS_CLASSIC_SKY,0,
   GLS_MESH_MD2|GLS_MESH_SHADE,GLS_MESH_MD5|GLS_MESH_SHADE};
 for(int profile=0;profile<3;profile++)for(int k=0;k<7;k++)for(int stage=0;stage<2;stage++){
  gl_config.ver_es=profile==2?300:0;gl_config.ver_sl=profile==1?140:130;
  gl_config.caps=profile==2 && k==6?QGL_CAP_SHADER_STORAGE:0;
  sizebuf_t buf={.data=data,.maxsize=sizeof(data)};
  glStateBits_t bits=kinds[k]|(k<5?GLS_TEXTURE_REPLACE:0);
  if(stage)write_fragment_shader(&buf,bits);else write_vertex_shader(&buf,bits);
  data[buf.cursize]=0;
  if(k<3)assert(strstr((char *)data,stage?"hf_clouds":"v_sky_ray"));
  else assert(!strstr((char *)data,"hf_layer"));
  char path[1024];snprintf(path,sizeof(path),"DIRECTORY/%d-%d.%s",profile,k,stage?"frag":"vert");
  FILE *f=fopen(path,"wb");assert(f);fwrite(data,1,buf.cursize,f);fclose(f);
 }
 return 0;
}
'''.replace('DIRECTORY', str(directory).replace('\\', '/'))
    return source


class SkyCloudTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_desktop_es_sky_fog_mesh_shader_generation_and_optional_glsl_compile(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(shader_harness(path))
            command = ['cc', '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1', '-DUSE_PROTOCOL_EXTENSIONS=1',
                       '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                       str(path / 'test.c'), '-lm', '-o', str(path / 'test')]
            if os.environ.get('HEATHEN_SANITIZE'):
                command[1:1] = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(len(list(path.glob('*.frag'))), 21)
            validator = os.environ.get('GLSLANG_VALIDATOR') or shutil.which('glslangValidator') or shutil.which('glslang')
            if validator:
                # glslang does not parse the engine's GLSL 130 + ARB UBO syntax;
                # still generate/bound it, validate native GLSL 140 and ES 300.
                for vertex in path.glob('*.vert'):
                    if vertex.name.startswith('0-'):
                        continue
                    result = subprocess.run([validator, '-l', str(vertex), str(vertex.with_suffix('.frag'))], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, vertex.name + '\n' + result.stdout + result.stderr)

    def test_layer_compositing_is_distinct_opaque_at_full_mask_and_bounded(self):
        shader = (ROOT / 'src/refresh/shader.c').read_text()
        # Bind this numerical reference to the production GLSL compositing steps.
        for fragment in (
            'smoothstep(0.08, 0.3, ray.z) * u_heathen_sky.x',
            'color * 0.25 + vec3(0.38, 0.42, 0.48)',
            'color * 0.15 + vec3(0.72, 0.74, 0.76)',
            'mix(color, far_color, far_cloud * strength)',
            'mix(result, near_color, near_cloud * strength)',
        ):
            self.assertIn(fragment, shader)
        def blend(sky, far, near, strength):
            far_color = tuple(min(c * .25 + tint, 1) for c, tint in zip(sky, (.38, .42, .48)))
            near_color = tuple(min(c * .15 + tint, 1) for c, tint in zip(sky, (.72, .74, .76)))
            mix = lambda a, b, alpha: tuple(x*(1-alpha)+y*alpha for x,y in zip(a,b))
            return mix(mix(sky, far_color, far*strength), near_color, near*strength)
        for sky in ((.25,.42,.56), (.06,.09,.12), (.9,.9,.9), (0,0,0), (1,1,1)):
            self.assertEqual(blend(sky, 1, 1, 0), sky)
            self.assertEqual(blend(sky, 0, 0, 1), sky)
            far = blend(sky, 1, 0, 1)
            near = blend(sky, 0, 1, 1)
            self.assertEqual(blend(sky, 1, 1, 1), near)
            self.assertGreater(max(abs(a-b) for a,b in zip(far,near)), .2)
            for strength in (0,.4,1):
                for far_mask in (0,.2,1):
                    for near_mask in (0,.6,1):
                        self.assertTrue(all(0 <= c <= 1 for c in blend(sky,far_mask,near_mask,strength)))
        sky = (.25,.42,.56)
        old = tuple(c*.8+.18 for c in sky)
        new = blend(sky, 0, 1, 1)
        self.assertGreater(sum(abs(a-b) for a,b in zip(new,sky)),
                           3*sum(abs(a-b) for a,b in zip(old,sky)))

    def test_opt_in_only_world_coordinates_independent_layers_and_no_gameplay_changes(self):
        main = (ROOT / 'src/refresh/main.c').read_text()
        self.assertIn('Cvar_Get("gl_heathen_clouds", "0", 0)', main)
        shader = (ROOT / 'src/refresh/shader.c').read_text()
        self.assertIn('v_sky_ray = a_pos.xyz - u_vieworg.xyz', shader)
        self.assertIn('height - u_vieworg.z', shader)
        self.assertIn('u_vieworg.xy + ray.xy * distance_up', shader)
        self.assertIn('u_heathen_sky.z * 2.0', shader)
        self.assertIn('vec2(0.006, 0.002)', shader)
        self.assertIn('vec2(0.014, 0.004)', shader)
        self.assertIn('if (u_heathen_sky.x <= 0.0) return color;', shader)
        self.assertIn('precision highp float;', shader)
        uniforms = extract_function(shader, 'static void shader_setup_3d(')
        self.assertEqual(uniforms.count('isfinite(gl_heathen_'), 3)
        for filename in ('heathen-test.cfg', 'heathen-client-test.cfg'):
            self.assertNotIn('gl_heathen_clouds', (ROOT / 'mygame' / filename).read_text())
        # At the same look direction, moving translates finite-plane coordinates;
        # the infinite background direction itself stays unchanged. Height matters.
        ray = (.5, .25, .75)
        hit = lambda camera, height: tuple(camera[i] + ray[i]*(height-camera[2])/ray[2] for i in (0, 1))
        self.assertNotEqual(hit((0, 0, 24), 2048), hit((100, 0, 24), 2048))
        self.assertNotEqual(hit((0, 0, 24), 2048), hit((0, 0, 24), 4096))


if __name__ == '__main__':
    unittest.main()
