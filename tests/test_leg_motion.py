"""Four-way prototype gait, frame bounds and actual planning/remap math."""
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function
from test_split_body_preview import frame_vertices

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import generate_runtime


class LegMotionTests(unittest.TestCase):
    def test_generated_banks_preserve_lifts_dimensions_and_valid_md2_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            root = Path(directory) / 'players/heathen_preview'
            data = (root / 'legs4.md2').read_bytes()
            lower = (root / 'lower.md2').read_bytes()
        h = struct.unpack_from('<17I', data)
        self.assertEqual((h[6], h[8], h[10], h[16]), (48, 24, 792, len(data)))
        maximum = re.search(r'#define MD2_MAX_FRAMES\s+(\d+)', (ROOT / 'inc/format/md2.h').read_text())
        self.assertLessEqual(h[10], int(maximum[1]))
        self.assertEqual(h[15], h[14] + h[4] * 792)
        self.assertEqual(h[16], h[15] + 4 * h[9])
        for bank in range(4):
            for frame in range(198):
                vs = frame_vertices(data, bank * 198 + frame)
                original = frame_vertices(lower, frame)
                neutral = frame_vertices(lower, 135 if 135 <= frame <= 177 else 0)
                gait = 40 <= frame <= 45 or 154 <= frame <= 159
                for v, old, base in zip(vs, original, neutral):
                    dx = old[0] - base[0] if gait else 0
                    expected = ((old[0], old[1]) if bank == 0 or not gait else
                                (base[0] - dx, old[1]) if bank == 1 else
                                (base[0], base[1] + max(-1, min(1, dx))) if bank == 2 else
                                (base[0], base[1] - max(-1, min(1, dx))))
                    self.assertEqual(v[:2], expected)
                    self.assertEqual(v[2:], old[2:])  # lift and hard normal unchanged
                if bank in (2, 3):
                    self.assertLessEqual(max(v[1] for v in vs[:24]), min(v[1] for v in vs[24:]))
        for offset in range(h[13], h[14], 12):
            tri = struct.unpack_from('<6H', data, offset)
            self.assertTrue(all(i < h[6] for i in tri[:3]))
            self.assertTrue(all(i < h[7] for i in tri[3:]))

    def test_opt_in_scope_and_hud(self):
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('Cvar_Get("cl_legmotionpreview", "0", 0)', main)
        screen = (ROOT / 'src/client/screen.c').read_text()
        self.assertIn('LEG PLAN: %s (SNAPSHOT / PREVIEW ONLY)', screen)
        for config in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set cl_legmotionpreview 1' in config.read_text(), config.name == 'heathen-client-test.cfg')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_target_hysteresis_and_frame_remap(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        functions = '\n'.join(extract_function(source, signature) for signature in
                              ('static float CL_LegMotionTarget(', 'static void CL_ApplyLegMotionFrames('))
        code = '#include "' + (ROOT / 'src/client/client.h').as_posix() + '"\n#include <assert.h>\n' + functions + '''
static void near(float a,float b) { assert(fabsf(a-b)<0.01f); }
static float plan(float degrees, int *bank) {
 return CL_LegMotionTarget(0,cosf(DEG2RAD(degrees))*100,sinf(DEG2RAD(degrees))*100,bank);
}
int main(void) {
 int b=0;
 near(CL_LegMotionTarget(0,100,0,&b),0); assert(b==0);
 near(CL_LegMotionTarget(0,-100,0,&b),0); assert(b==1);
 near(CL_LegMotionTarget(0,0,100,&b),0); assert(b==2);
 near(CL_LegMotionTarget(0,0,-100,&b),0); assert(b==3);
 b=0; near(plan(45,&b),45); assert(b==0);
 plan(54,&b); assert(b==0); plan(56,&b); assert(b==2);
 plan(40,&b); assert(b==2); plan(34,&b); assert(b==0);
 b=3; plan(-144,&b); assert(b==3); plan(-146,&b); assert(b==1);
 b=0; near(CL_LegMotionTarget(359,100,0,&b),360); assert(b==0);
 b=99; near(CL_LegMotionTarget(0,100,0,&b),0); assert(b==0);
 entity_t e={0};
 for(int bank=0;bank<4;bank++) {
  e.frame=42; e.oldframe=41; e.backlerp=0.5f;
  CL_ApplyLegMotionFrames(&e,bank,true);
  assert(e.frame==42+bank*198 && e.oldframe==41+bank*198 && e.backlerp==0.5f);
  e.frame=e.oldframe=159;
  CL_ApplyLegMotionFrames(&e,bank,true);
  assert(e.frame==159+bank*198 && e.oldframe==e.frame);
 }
 e.frame=154;e.oldframe=0;CL_ApplyLegMotionFrames(&e,2,true);
 assert(e.frame==550 && e.oldframe==550); // entering crouch gait resets interpolation
 e.frame=40;e.oldframe=41;CL_ApplyLegMotionFrames(&e,0,false);assert(e.frame==0 && e.oldframe==0);
 e.frame=155;e.oldframe=154;CL_ApplyLegMotionFrames(&e,3,false);assert(e.frame==135 && e.oldframe==135);
 e.frame=10;e.oldframe=9;CL_ApplyLegMotionFrames(&e,3,true);assert(e.frame==10 && e.oldframe==9);
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory); (path / 'test.c').write_text(code)
            result = subprocess.run([shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                                     '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                                     str(path / 'test.c'), '-lm', '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            run = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
