"""Run actual opt-in body-turn code without a renderer/server."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class BodyTurnTests(unittest.TestCase):
    def test_scope_and_order(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        flow = extract_function(source, 'void CL_AddEntities(void)')
        calls = ['CL_CalcViewValues();', 'CL_UpdateAimDebug();', 'CL_FinishViewValues();',
                 'CL_UpdateBodyTurnPreview();', 'CL_AddPacketEntities();']
        self.assertEqual([flow.index(c) for c in calls], sorted(flow.index(c) for c in calls))
        packet = extract_function(source, 'static void CL_AddPacketEntities(void)')
        index = packet.index('ent.angles[YAW] = cl.bodyTurnYaw;')
        self.assertIn('s1->number == cl.frame.clientNum + 1', packet[index - 180:index])
        self.assertIn('s1->modelindex == MODELINDEX_PLAYER', packet[index - 180:index])
        self.assertLess(index, packet.index('cl.orientBodyYaw = ent.angles[YAW];'))
        update = extract_function(source, 'static void CL_UpdateBodyTurnPreview(void)')
        for forbidden in ('Cvar_Set', 'CL_Trace', 'CL_LerpedTrace', 'gi.', 'MSG_',
                          'cl.playerEntityAngles[YAW] =', 'cl.refdef.viewangles'):
            self.assertNotIn(forbidden, update)
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('Cvar_Get("cl_bodyturnpreview", "0", 0)', main)
        for config in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set cl_bodyturnpreview 1' in config.read_text(), config.name == 'heathen-client-test.cfg')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_math_and_state_lifecycle(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        functions = '\n'.join(extract_function(source, signature) for signature in
                              ('static float CL_BodyTurnStep(', 'static float CL_LegMotionTarget(', 'static void CL_UpdateBodyTurnPreview('))
        header = (ROOT / 'src/client/client.h').as_posix()
        harness = '#include "' + header + '"\n#include <assert.h>\n' + '''
client_state_t cl;
client_static_t cls;
static cvar_t enabled;
cvar_t *cl_bodyturnpreview = &enabled;
static cvar_t split, legmotion;
cvar_t *cl_splitbodypreview = &split, *cl_legmotionpreview = &legmotion;
static bsp_t bsp;
''' + functions + '''
static void near(float a, float b) { assert(fabsf(a-b) < 0.01f); }
static void reset(void) {
 memset(&cl,0,sizeof(cl)); memset(&cls,0,sizeof(cls));
 enabled.integer=1; cl.frame.valid=cl.oldframe.valid=true;
 cl.thirdPersonView=true; cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEALTH]=100;
 cl.frame.ps.pmove.pm_type=PM_NORMAL;
 cl.playerEntityAngles[YAW]=10;
 CL_UpdateBodyTurnPreview(); assert(cl.bodyTurnValid); near(cl.bodyTurnYaw,10);
}
int main(void) {
 // Idle dead zone, catchup limit, moving rate and wrap-shortest path.
 near(CL_BodyTurnStep(0,30,false,0.1f),0);
 near(CL_BodyTurnStep(0,45,false,0.1f),0);
 near(CL_BodyTurnStep(0,90,false,0.1f),18);
 near(CL_BodyTurnStep(0,-90,false,0.1f),342);
 near(CL_BodyTurnStep(0,90,true,0.1f),36);
 near(CL_BodyTurnStep(359,1,true,0.1f),1);
 near(CL_BodyTurnStep(1,359,true,0.1f),359);
 near(CL_BodyTurnStep(0,120,true,0),0);
 // Equivalent elapsed time split across different render frame rates.
 float a=0,b=0;
 for(int i=0;i<10;i++) a=CL_BodyTurnStep(a,160,true,0.01f);
 for(int i=0;i<5;i++) b=CL_BodyTurnStep(b,160,true,0.02f);
 near(a,b);
 reset();
 cl.playerEntityAngles[YAW]=100; cl.time=100;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,28);
 near(cl.playerEntityAngles[YAW],100); // aim is never written
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,28); // repeated view
 cl.frame.ps.pmove.velocity[1]=800; cl.time+=100;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,64);
 cl.playerEntityAngles[YAW]=200; cl.time+=251;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,200); // large gap
 cl.playerEntityAngles[YAW]=50; cl.time--;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,50); // rewind
 cl.playerEntityAngles[YAW]=80; cl.playerEntityOrigin[0]=129;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,80); // large displacement
 cl.playerEntityAngles[YAW]=120; cl.frame.clientNum++;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,120); // POV change
 cl.playerEntityAngles[YAW]=150; cl.frame.ps.pmove.pm_flags=PMF_TELEPORT_BIT;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,150);
 reset(); cl.playerEntityAngles[YAW]=70; cl.frame.ps.rdflags=RDF_TELEPORT_BIT;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,70);
 reset(); enabled.integer=0; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 enabled.integer=1; cl.playerEntityAngles[YAW]=80;
 CL_UpdateBodyTurnPreview(); near(cl.bodyTurnYaw,80);
 cl.thirdPersonView=false; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cl.frame.ps.stats[STAT_HEALTH]=0; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cl.frame.ps.pmove.pm_type=PM_SPECTATOR; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cls.demo.playback=true; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cl.frame.valid=false; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cl.bsp=NULL; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 reset(); cl.playerEntityAngles[YAW]=NAN; CL_UpdateBodyTurnPreview(); assert(!cl.bodyTurnValid);
 // New leg plan is gated by all preview flags, ground contact and speed.
 reset(); cl.playerEntityAngles[YAW]=0; cl.bodyTurnYaw=0;
 split.integer=legmotion.integer=1;
 cl.frame.ps.pmove.pm_flags=PMF_ON_GROUND;
 cl.frame.ps.pmove.velocity[0]=800; cl.frame.ps.pmove.velocity[1]=800;
 cl.time=100; CL_UpdateBodyTurnPreview();
 assert(cl.legMotionActive && cl.legMotionBank==0); near(cl.bodyTurnYaw,36);
 near(cl.playerEntityAngles[YAW],0);
 cl.frame.ps.pmove.velocity[0]=0; cl.time+=100;
 CL_UpdateBodyTurnPreview(); assert(cl.legMotionBank==2); near(cl.bodyTurnYaw,0);
 cl.frame.ps.pmove.pm_flags=0; cl.time+=100;
 CL_UpdateBodyTurnPreview(); assert(!cl.legMotionActive && cl.legMotionBank==0);
 cl.frame.ps.pmove.pm_flags=PMF_ON_GROUND; cl.frame.ps.pmove.velocity[1]=0;
 cl.time+=100; CL_UpdateBodyTurnPreview(); assert(!cl.legMotionActive);
 cl.frame.ps.pmove.velocity[1]=800; legmotion.integer=0;
 cl.time+=100; CL_UpdateBodyTurnPreview(); assert(!cl.legMotionActive);
 legmotion.integer=1; split.integer=0;
 cl.time+=100; CL_UpdateBodyTurnPreview(); assert(!cl.legMotionActive);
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
