"""Test actual player pose stepping separately from network interpolation."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class PlayerFrameStyleTests(unittest.TestCase):
    def test_preference_is_local_archived_and_not_forced_by_launch(self):
        main = (ROOT / 'src/client/main.c').read_text()
        registration = re.search(
            r'Cvar_Get\("cl_player_stepframes", "([^"]+)", ([^)]+)\)', main)
        self.assertIsNotNone(registration)
        self.assertEqual(registration.groups(), ('1', 'CVAR_ARCHIVE'))
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotRegex(path.read_text(),
                                r'(?m)^(?:seta?\s+)?cl_player_stepframes\s')

    def test_hook_only_runs_in_player_model_render_branch_after_frame_setup(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        render = extract_function(source, 'static void CL_AddPacketEntities(void)')
        player = extract_function(render[render.index('// set skin'):],
                                  'if (s1->modelindex == MODELINDEX_PLAYER)')
        self.assertIn('CL_ApplyPlayerFrameStyle(&ent);', player)
        self.assertEqual(source.count('CL_ApplyPlayerFrameStyle(&ent);'), 1)
        self.assertGreater(render.index('CL_ApplyPlayerFrameStyle(&ent);'),
                           render.index('// run alias model animation'))
        self.assertIn('cl.lerpfrac, ent.origin);', render)
        self.assertIn('cl.lerpfrac, ent.angles);', render)
        helper = extract_function(source, 'static void CL_ApplyPlayerFrameStyle(entity_t *ent)')
        self.assertNotIn('Cvar_Set', helper)
        self.assertNotIn('cl_nolerp', helper)

    @unittest.skipUnless(shutil.which('cc'), 'Requires a GCC/Clang-compatible cc command')
    def test_actual_helper_only_changes_previous_mesh_frame(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        helper = extract_function(source, 'static void CL_ApplyPlayerFrameStyle(entity_t *ent)')
        harness = (ROOT / 'tests/player_frame_style_test.c').read_text()
        harness = harness.replace('../src/client/client.h',
                                  (ROOT / 'src/client/client.h').as_posix())
        harness = harness.replace('/* PLAYER_FRAME_STYLE_FUNCTION */', helper)
        with tempfile.TemporaryDirectory(prefix='heathen frame style ') as directory:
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
