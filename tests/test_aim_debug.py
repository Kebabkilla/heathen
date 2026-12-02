"""Non-firing eye-ray debug capture/projection regression checks."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class AimDebugTests(unittest.TestCase):
    def test_debug_is_opt_in_local_unsaved_and_does_not_enable_combat(self):
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertRegex(main, r'Cvar_Get\("cl_aimdebug", "0", 0\)')
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotRegex(path.read_text(), r'(?m)^(?:seta?\s+)?cl_aimdebug\s')
        config = (ROOT / 'mygame/heathen-client-test.cfg').read_text()
        self.assertIn('bind "MOUSE1" "+attack"', config)
        self.assertNotRegex(config, r'(?m)^bind .*aimdebug')

    def test_update_precedes_camera_and_overlay_is_independent_of_hidden_hud(self):
        entities = (ROOT / 'src/client/entities.c').read_text()
        flow = extract_function(entities, 'void CL_AddEntities(void)')
        calls = ['CL_CalcViewValues();', 'CL_UpdateAimDebug();',
                 'CL_FinishViewValues();', 'CL_CheckAimDebugVisibility();']
        self.assertEqual([flow.index(c) for c in calls], sorted(flow.index(c) for c in calls))
        screen = (ROOT / 'src/client/screen.c').read_text()
        active = extract_function(screen, 'static void SCR_DrawActive(void)')
        self.assertLess(active.index('V_RenderView();'), active.index('SCR_DrawAimDebug();'))
        self.assertGreater(active.index('SCR_DrawAimDebug();'), active.index('SCR_Draw2D();'))
        self.assertIn('WORLD ONLY / NO DAMAGE', screen)
        for signature in ('static void CL_UpdateAimDebug(void)',
                          'static void CL_CheckAimDebugVisibility(void)'):
            function = extract_function(entities, signature)
            self.assertNotIn('Cvar_Set', function)
            self.assertNotIn('cl_thirdperson', function)
            self.assertNotIn('MASK_SHOT', function)

    @unittest.skipUnless(shutil.which('cc'), 'Requires a GCC/Clang-compatible cc command')
    def test_actual_capture_visibility_and_projection(self):
        harness = (ROOT / 'tests/aim_debug_test.c').read_text()
        harness = harness.replace('../src/client/client.h',
                                  (ROOT / 'src/client/client.h').as_posix())
        entities = (ROOT / 'src/client/entities.c').read_text()
        screen = (ROOT / 'src/client/screen.c').read_text()
        shared = (ROOT / 'src/shared/shared.c').read_text()
        for marker, source, signature in (
                ('ANGLE_VECTORS_FUNCTION', shared, 'void AngleVectors('),
                ('AIM_UPDATE_FUNCTION', entities, 'static void CL_UpdateAimDebug(void)'),
                ('AIM_VISIBILITY_FUNCTION', entities, 'static void CL_CheckAimDebugVisibility(void)'),
                ('AIM_PROJECTION_FUNCTION', screen, 'static bool SCR_ProjectAimPoint(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function(source, signature))
        with tempfile.TemporaryDirectory(prefix='heathen aim debug ') as directory:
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


if __name__ == '__main__':
    unittest.main()
