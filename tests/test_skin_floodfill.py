"""Run the real renderer skin cleanup on decoded generated PCX pixels."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_camera_shoulder import extract_function
from test_runtime_tools import decode_pcx
import generate_runtime

ROOT = Path(__file__).resolve().parents[1]


class SkinFloodFillTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'Requires GCC/Clang-compatible cc')
    def test_old_uniform_skin_blackens_but_guarded_skin_survives(self):
        source = (ROOT / 'src/refresh/images.c').read_text()
        start = source.index('typedef struct {\n    uint16_t    x, y;\n} floodfill_t;')
        end = source.index('static void IMG_FloodFill(')
        cleanup = source[start:end] + extract_function(source, 'static void IMG_FloodFill(')
        with tempfile.TemporaryDirectory(prefix='heathen skin floodfill ') as directory:
            root = Path(directory)
            generate_runtime.generate_runtime_assets(root)
            width, height, pixels = decode_pcx((root / 'players/male/grunt.pcx').read_bytes())
            self.assertEqual((width, height), (64, 64))
            harness = '''#include <stdint.h>
#include <string.h>
#include <assert.h>
typedef unsigned char byte;
''' + cleanup + '''
int main(void) {
    byte old_skin[4096], actual[4096], before[4096];
    memset(old_skin, 144, sizeof(old_skin));
    IMG_FloodFill(old_skin, 64, 64);
    for (int i = 0; i < 4096; i++) assert(old_skin[i] == 0);
    const byte generated[] = {''' + ','.join(str(value) for value in pixels) + '''};
    memcpy(actual, generated, sizeof(actual));
    memcpy(before, actual, sizeof(actual));
    IMG_FloodFill(actual, 64, 64);
    assert(!memcmp(actual, before, sizeof(actual)));
    assert(actual[0] == 0);
    for (int i = 1; i < 4096; i++) assert(actual[i] == 144);
    return 0;
}
'''
            (root / 'test.c').write_text(harness)
            compile_result = subprocess.run([shutil.which('cc'), '-std=c11', str(root / 'test.c'),
                                             '-o', str(root / 'test')], capture_output=True, text=True)
            self.assertEqual(compile_result.returncode, 0, compile_result.stderr)
            result = subprocess.run([str(root / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cleanup_is_on_actual_paletted_skin_load_path(self):
        source = (ROOT / 'src/refresh/images.c').read_text()
        self.assertIn('if (image->type == IT_SKIN)\n                IMG_FloodFill(pixels, w, h);', source)
        cleanup = extract_function(source, 'static void IMG_FloodFill(')
        self.assertIn('fillcolor == filledcolor || fillcolor == 255', cleanup)
        self.assertIn('int                 filledcolor = 0;', cleanup)


if __name__ == '__main__':
    unittest.main()
