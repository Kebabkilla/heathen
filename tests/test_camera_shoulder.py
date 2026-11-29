"""Compile/run actual camera math with a mocked trace when a C compiler exists."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def extract_function(text, signature):
    start = text.index(signature)
    opening = text.index('{', start)
    depth = 1
    position = opening + 1
    while depth:
        depth += (text[position] == '{') - (text[position] == '}')
        position += 1
    return text[start:position]


class CameraShoulderTests(unittest.TestCase):
    def test_player_camera_defaults_are_archived_not_networked_or_cheat_protected(self):
        source = (ROOT / 'src/client/main.c').read_text()
        registrations = dict((name, (value, flags.strip())) for name, value, flags in re.findall(
            r'Cvar_Get\("(cl_thirdperson(?:_\w+)?)", "([^"]+)", ([^)]+)\)', source))
        self.assertEqual(registrations, {
            'cl_thirdperson': ('1', 'CVAR_ARCHIVE'),
            'cl_thirdperson_angle': ('0', 'CVAR_ARCHIVE'),
            'cl_thirdperson_range': ('80', 'CVAR_ARCHIVE'),
            'cl_thirdperson_side': ('20', 'CVAR_ARCHIVE'),
            'cl_thirdperson_height': ('16', 'CVAR_ARCHIVE'),
        })

    def test_launch_config_does_not_override_player_camera_preferences(self):
        for filename in ('heathen-test.cfg', 'heathen-client-test.cfg', 'heathen-join-test.cfg'):
            config = (ROOT / 'mygame' / filename).read_text()
            self.assertFalse(re.search(r'^(?:seta?\s+)?cl_thirdperson(?:_\w+)?(?:\s|$)',
                                       config, re.MULTILINE), filename)
        host = (ROOT / 'mygame/heathen-test.cfg').read_text()
        self.assertRegex(host, r'(?m)^set cheats 0$')

    @unittest.skipUnless(shutil.which('cc'), 'Requires a GCC/Clang-compatible cc command')
    def test_actual_camera_function(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        camera = extract_function(source, 'static void CL_SetupThirdPersionView(void)')
        shared = (ROOT / 'src/shared/shared.c').read_text()
        angles = extract_function(shared, 'void AngleVectors(')
        harness = (ROOT / 'tests/camera_shoulder_test.c').read_text()
        harness = harness.replace('/* ANGLE_VECTORS_FUNCTION */', angles)
        harness = harness.replace('/* CAMERA_FUNCTION */', camera)
        with tempfile.TemporaryDirectory(prefix='heathen camera test ') as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            compile_result = subprocess.run(
                [shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                 '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1',
                 '-I', str(ROOT / 'inc'), str(path / 'test.c'), '-lm',
                 '-o', str(path / 'camera-test')], capture_output=True, text=True)
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            run = subprocess.run([str(path / 'camera-test')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
