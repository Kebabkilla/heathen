"""Local convenience command must not implicitly request a private network service."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class BodyPreviewCommandTests(unittest.TestCase):
    def test_registration_and_local_only_scope(self):
        source = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('{ "bodypreview", CL_BodyPreview_f }', source)
        command = extract_function(source, 'static void CL_BodyPreview_f(')
        for forbidden in ('CL_ClientCommand', 'CL_PoseFollow_f', 'Cbuf_', 'cl.poseFollow',
                          'g_posebroadcast', 'CVAR_ARCHIVE'):
            self.assertNotIn(forbidden, command)
        for name in ('cl_bodyturnpreview', 'cl_splitbodypreview', 'cl_legmotionpreview'):
            self.assertIn('Cvar_Get("' + name + '", "0", 0)', source)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('\nbodypreview ', path.read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_command_status_strict_arguments_and_all_three_switches(self):
        helper = extract_function((ROOT / 'src/client/main.c').read_text(),
                                  'static void CL_BodyPreview_f(')
        harness = r'''
#include "client/client.h"
#include <assert.h>
#include <stdarg.h>
static cvar_t turn, split, gait;
cvar_t *cl_bodyturnpreview = &turn, *cl_splitbodypreview = &split, *cl_legmotionpreview = &gait;
static int argc_value = 1, writes;
static char argument[16] = "1", output[2048];
int Cmd_Argc(void) { return argc_value; }
char *Cmd_Argv(int arg) { assert(arg == 1); return argument; }
void Com_LPrintf(print_type_t type, const char *format, ...) {
    va_list args; va_start(args, format);
    vsnprintf(output + strlen(output), sizeof(output) - strlen(output), format, args);
    va_end(args);
}
cvar_t *Cvar_Set(const char *name, const char *value) {
    cvar_t *var;
    assert(!strcmp(value,"0") || !strcmp(value,"1"));
    if (!strcmp(name,"cl_bodyturnpreview")) var = &turn;
    else if (!strcmp(name,"cl_splitbodypreview")) var = &split;
    else { assert(!strcmp(name,"cl_legmotionpreview")); var = &gait; }
    var->integer = atoi(value); writes++; return var;
}
/* COMMAND */
int main(void) {
    // Status reports mixed diagnostics without normalizing or enabling anything.
    turn.integer = 1; split.integer = 0; gait.integer = 1;
    CL_BodyPreview_f();
    assert(!writes && strstr(output,"turn=1 split=0 gait=1"));
    assert(strstr(output,"posefollow separately"));
    argc_value = 2; output[0] = 0;
    CL_BodyPreview_f();
    assert(writes == 3 && turn.integer == 1 && split.integer == 1 && gait.integer == 1);
    assert(strstr(output,"subscription unchanged"));
    strcpy(argument,"0"); CL_BodyPreview_f();
    assert(writes == 6 && !turn.integer && !split.integer && !gait.integer);
    const char *bad[] = {"2", "-1", "on", "01", "1.0", "", "1;posecap 1"};
    for (unsigned i = 0; i < sizeof(bad)/sizeof(bad[0]); i++) {
        strcpy(argument,bad[i]); output[0] = 0; CL_BodyPreview_f();
        assert(writes == 6 && strstr(output,"Usage:"));
    }
    argc_value = 3; strcpy(argument,"1"); CL_BodyPreview_f(); assert(writes == 6);
    argc_value = 2; CL_BodyPreview_f(); assert(writes == 9);
    assert(turn.integer == 1 && split.integer == 1 && gait.integer == 1);
    return 0;
}
'''.replace('/* COMMAND */', helper).replace('client/client.h',
                                                  (ROOT / 'src/client/client.h').as_posix())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            result = subprocess.run([
                shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1',
                '-I', str(ROOT / 'inc'), '-I', str(ROOT / 'src'),
                str(path / 'test.c'), '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
