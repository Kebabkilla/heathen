"""Actual diagnostic math plus capture/draw lifecycle checks; no renderer."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class OrientationTests(unittest.TestCase):
    def test_opt_in_capture_and_draw_scope(self):
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('Cvar_Get("cl_orientdebug", "0", 0)', main)
        source = (ROOT / 'src/client/entities.c').read_text()
        flow = extract_function(source, 'void CL_AddEntities(void)')
        self.assertLess(flow.index('cl.orientBodyValid = false;'), flow.index('CL_AddPacketEntities();'))
        capture = source[source.index('if (cl_orientdebug->integer &&'):]
        capture = capture[:capture.index('if (s1->morefx & EFX_FLASHLIGHT)')]
        self.assertIn('s1->number == cl.frame.clientNum + 1', capture)
        self.assertIn('s1->modelindex == MODELINDEX_PLAYER', capture)
        self.assertIn('cl.orientBodyYaw = ent.angles[YAW];', capture)
        self.assertGreater(source.index('cl.orientBodyYaw ='), source.index('// calculate angles'))
        screen = (ROOT / 'src/client/screen.c').read_text()
        draw = extract_function(screen, 'static void SCR_DrawOrientationDebug(void)')
        self.assertIn('cl.playerEntityAngles[YAW]', draw)
        self.assertIn('cl.frame.ps.pmove.velocity, 0.125f', draw)
        self.assertNotIn('cl.refdef.viewangles', draw)
        self.assertNotIn('Cvar_Set', draw)
        self.assertIn('PM_PlayerMovement', draw)
        self.assertIn('SNAP MOVE', draw)
        active = extract_function(screen, 'static void SCR_DrawActive(void)')
        self.assertGreater(active.index('SCR_DrawOrientationDebug();'), active.index('SCR_Draw2D();'))
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('cl_orientdebug', path.read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_planar_math(self):
        source = (ROOT / 'src/client/screen.c').read_text()
        functions = '\n'.join(extract_function(source, signature) for signature in
                              ('static float SCR_OrientationYaw(', 'static bool SCR_OrientationMotion('))
        harness = '''#include <math.h>
#include <stdbool.h>
#include <assert.h>
typedef float vec3_t[3];
#define RAD2DEG(x) ((x)*57.29577951308232f)
''' + functions + '''
int main(void) {
 float speed,yaw,delta;
 vec3_t v={100,0,999};
 assert(SCR_OrientationYaw(-1)==359 && SCR_OrientationYaw(721)==1);
 assert(SCR_OrientationMotion(v,0,&speed,&yaw,&delta));
 assert(speed==100 && yaw==0 && delta==0);
 v[0]=0;v[1]=100;
 assert(SCR_OrientationMotion(v,0,&speed,&yaw,&delta));
 assert(fabsf(yaw-90)<0.01 && fabsf(delta-90)<0.01);
 v[0]=0;v[1]=-100;
 assert(SCR_OrientationMotion(v,0,&speed,&yaw,&delta));
 assert(fabsf(yaw-270)<0.01 && fabsf(delta+90)<0.01);
 v[0]=-100;v[1]=0;
 assert(SCR_OrientationMotion(v,0,&speed,&yaw,&delta) && delta==-180);
 v[0]=100;
 assert(SCR_OrientationMotion(v,359,&speed,&yaw,&delta) && delta==1);
 v[0]=4;v[1]=0;
 assert(!SCR_OrientationMotion(v,0,&speed,&yaw,&delta) && yaw==0 && delta==0);
 v[0]=5;
 assert(SCR_OrientationMotion(v,0,&speed,&yaw,&delta));
 v[0]=NAN;
 assert(!SCR_OrientationMotion(v,0,&speed,&yaw,&delta));
 v[0]=100;
 assert(!SCR_OrientationMotion(v,NAN,&speed,&yaw,&delta));
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            result = subprocess.run([shutil.which('cc'), '-std=c11', str(path / 'test.c'),
                                     '-lm', '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
