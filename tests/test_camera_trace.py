"""Exercise actual camera sweep aggregation with controlled BSP trace results."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class CameraTraceTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'Requires a GCC/Clang-compatible cc command')
    def test_world_and_interpolated_brush_sweep(self):
        entities = (ROOT / 'src/client/entities.c').read_text()
        collision = (ROOT / 'src/common/cmodel.c').read_text()
        source = (ROOT / 'tests/camera_trace_test.c').read_text()
        source = source.replace('../src/client/client.h',
                                (ROOT / 'src/client/client.h').as_posix())
        source = source.replace('/* LERPED_TRACE_FUNCTION */', extract_function(
            entities, 'static void CL_LerpedTrace(trace_t *tr, const vec3_t start, const vec3_t end,'))
        source = source.replace('/* CLIP_ENTITY_FUNCTION */', extract_function(
            collision, 'void CM_ClipEntity(trace_t *dst, const trace_t *src, struct edict_s *ent)'))
        with tempfile.TemporaryDirectory(prefix='heathen trace test ') as directory:
            path = Path(directory)
            (path / 'test.c').write_text(source)
            compiled = subprocess.run(
                [shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                 '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                 str(path / 'test.c'), '-lm', '-o', str(path / 'test')],
                capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
