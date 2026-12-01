"""Actual renderer color setup/report logic with mocked sampling and console."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class PlayerLightTests(unittest.TestCase):
    def test_default_and_capture_placement(self):
        main = (ROOT / 'src/refresh/main.c').read_text()
        self.assertIn('Cvar_Get("gl_playerlightdebug", "0", 0)', main)
        source = (ROOT / 'src/refresh/mesh.c').read_text()
        draw = extract_function(source, 'void GL_DrawAliasModel(')
        self.assertLess(draw.index('setup_dotshading();'), draw.index('GL_ReportPlayerLight(model);'))
        self.assertLess(draw.index('GL_ReportPlayerLight(model);'), draw.index('setup_shadow();'))
        report = extract_function(source, 'static void GL_ReportPlayerLight(')
        self.assertNotIn('GL_LightPoint(', report)
        self.assertEqual(report.count('Cvar_Set('), 1)
        self.assertIn('Cvar_Set("gl_playerlightdebug", "0")', report)
        self.assertNotIn('gl_modulate =', report)
        for config in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('gl_playerlightdebug', config.read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_report_and_unchanged_color(self):
        source = (ROOT / 'src/refresh/mesh.c').read_text()
        functions = '\n'.join(extract_function(source, signature) for signature in
                              ('static void setup_color(void)', 'static void GL_ReportPlayerLight('))
        harness = '#include "' + (ROOT / 'src/client/client.h').as_posix() + '"\n' + '''
#include <assert.h>
#include <stdarg.h>
// Minimal renderer context: actual color/report functions, mocked GL state.
typedef struct { char name[MAX_QPATH]; unsigned width,height,upload_width,upload_height; } image_t;
typedef struct { image_t **skins; int numskins; } maliasmesh_t;
typedef struct { char name[MAX_QPATH]; int nummeshes; maliasmesh_t *meshes; } model_t;
static struct { entity_t *ent; int lightpoint; refdef_t fd; } glr;
static struct { bool use_shaders, use_gpu_lerp; } gl_static;
static cvar_t debug, fullbright, modulate, entities, doublelight;
cvar_t *gl_playerlightdebug=&debug, *gl_fullbright=&fullbright;
cvar_t *gl_modulate=&modulate, *gl_modulate_entities=&entities;
cvar_t *gl_doublelight_entities=&doublelight;
static vec3_t origin, playerlight_sample, sample;
static vec4_t color;
static bool playerlight_sample_valid, dotshading;
static int drawshadow;
#define SHADOW_ONLY 2
static image_t skin;
static int queries, writes;
static char output[8192];
void GL_LightPoint(const vec3_t point, vec3_t result) {
 queries++; VectorCopy(sample,result);
}
cvar_t *Cvar_Set(const char *name, const char *value) {
 assert(!strcmp(name,"gl_playerlightdebug") && !strcmp(value,"0"));
 writes++; debug.integer=0; return &debug;
}
const char *Cvar_VariableString(const char *name) { return "test"; }
void Com_LPrintf(print_type_t type, const char *format, ...) {
 va_list args; va_start(args,format);
 vsnprintf(output+strlen(output),sizeof(output)-strlen(output),format,args);
 va_end(args);
}
static const image_t *skin_for_mesh(image_t **skins, int count) { return &skin; }
''' + functions + '''
int main(void) {
 entity_t ent={0}; model_t model={0}; maliasmesh_t mesh={0};
 vec4_t expected;
 glr.ent=&ent; ent.alpha=0.5f;
 model.nummeshes=1; model.meshes=&mesh;
 strcpy(model.name,"players/male/tris.md2"); strcpy(skin.name,"players/male/grunt.pcx");
 VectorSet(sample,1.4f,0.5f,-0.2f);
 // With diagnostic off, exactly the old clamp and one light query.
 setup_color(); Vector4Copy(color,expected);
 assert(queries==1 && !playerlight_sample_valid);
 assert(color[0]==1 && color[1]==0.5f && color[2]==0 && color[3]==1);
 GL_ReportPlayerLight(&model); assert(writes==0 && !output[0]);
 debug.integer=1; setup_color();
 assert(queries==2 && playerlight_sample_valid);
 assert(!memcmp(color,expected,sizeof(color)));
 assert(playerlight_sample[0]==1.4f && playerlight_sample[2]==-0.2f);
 drawshadow=SHADOW_ONLY; GL_ReportPlayerLight(&model); assert(writes==0);
 drawshadow=0; ent.flags=RF_WEAPONMODEL;
 GL_ReportPlayerLight(&model); assert(writes==0);
 ent.flags=0; strcpy(model.name,"players/male/weapon.md2");
 GL_ReportPlayerLight(&model); assert(writes==0);
 strcpy(model.name,"players/male/tris.md2");
 GL_ReportPlayerLight(&model); assert(writes==1 && debug.integer==0 && queries==2);
 assert(strstr(output,"sample RGB 1.400 0.500 -0.200"));
 assert(strstr(output,"base RGB 1.000 0.500 0.000"));
 assert(strstr(output,"skin players/male/grunt.pcx"));
 assert(strstr(output,"Not final pixel RGB"));
 GL_ReportPlayerLight(&model); assert(writes==1); // no repeated reports
 // Special branches cannot reuse a stale sample from another model.
 debug.integer=1; ent.flags=RF_FULLBRIGHT; setup_color();
 assert(!playerlight_sample_valid && queries==2);
 assert(color[0]==1 && color[1]==1 && color[2]==1);
 output[0]=0; GL_ReportPlayerLight(&model);
 assert(strstr(output,"sample RGB unavailable"));
 // Minlight/glow behavior is unchanged when instrumentation is armed.
 ent.flags=RF_MINLIGHT|RF_GLOW|RF_TRANSLUCENT; VectorClear(sample);
 debug.integer=0; setup_color(); Vector4Copy(color,expected);
 debug.integer=1; setup_color();
 assert(!memcmp(color,expected,sizeof(color)) && color[3]==0.5f);
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            result = subprocess.run(
                [shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                 '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                 str(path / 'test.c'), '-lm', '-o', str(path / 'test')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            run = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
