"""Run actual menu lifecycle/input code with engine mocks; no GUI is launched."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class CameraMenuTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'Requires a GCC/Clang-compatible cc command')
    def test_actual_menu_lifecycle_and_slider_input(self):
        harness = (ROOT / 'tests/camera_menu_test.c').read_text()
        harness = harness.replace('../src/client/ui/camera.c',
                                  (ROOT / 'src/client/ui/camera.c').as_posix())
        sliders = (ROOT / 'src/client/ui/menu.c').read_text()
        ui = (ROOT / 'src/client/ui/ui.c').read_text()
        exits = [extract_function(ui, 'void UI_ForceMenuOff(void)'),
                 extract_function(ui, 'void UI_PopMenu(void)')]
        harness = harness.replace('/* MENU_EXIT_FUNCTIONS */', '\n'.join(exits))
        functions = ['static menuSound_t Slider_DoSlide(menuSlider_t *s, int dir);',
                     extract_function(ui, 'bool UI_CursorInRect(const vrect_t *rect)')]
        for signature in ('static menuSound_t Slider_Click(menuSlider_t *s)',
                          'static menuSound_t Slider_MouseMove(menuSlider_t *s)',
                          'static menuSound_t Slider_Key(menuSlider_t *s, int key)',
                          'static menuSound_t Slider_DoSlide(menuSlider_t *s, int dir)\n{'):
            functions.append(extract_function(sliders, signature))
        harness = harness.replace('/* SLIDER_INPUT_FUNCTIONS */', '\n'.join(functions))
        with tempfile.TemporaryDirectory(prefix='heathen menu test ') as directory:
            source = Path(directory) / 'test.c'
            executable = Path(directory) / 'test'
            source.write_text(harness)
            result = subprocess.run(
                [shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_CLIENT=1',
                 '-DUSE_UI=1', '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1',
                 '-I', str(ROOT / 'inc'), str(source), '-lm', '-o', str(executable)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            run = subprocess.run([str(executable)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_menu_navigation_and_client_only_hook(self):
        script = (ROOT / 'mygame/q2pro.menu').read_text()
        self.assertRegex(script, r'background #000000[0-9a-f]{2}')
        self.assertIn('action "Options" pushmenu options', script)
        self.assertIn('action "Camera" pushmenu camera', script)
        self.assertNotRegex(script, r'(?m)^\s*(?:banner|plaque|weapon)\s')
        self.assertIn('bind "F6" "pushmenu camera"',
                      (ROOT / 'mygame/heathen-client-test.cfg').read_text())
        camera = (ROOT / 'src/client/ui/camera.c').read_text()
        self.assertNotIn('CVAR_ARCHIVE', camera)
        pop = extract_function(camera, 'static void Camera_Pop(menuFrameWork_t *menu)')
        self.assertNotRegex(pop, r'(?m)^\s*Menu_Pop\(')
        self.assertNotIn('Cvar_Set', pop)
        self.assertIn('camera.preview = false;', pop)
        self.assertIn('camera.menu.keydown = Camera_Keydown;', camera)
        keydown = extract_function(camera, 'static menuSound_t Camera_Keydown(menuFrameWork_t *menu, int key)')
        self.assertIn('key == K_ESCAPE', keydown)
        self.assertIn('UI_ForceMenuOff();', keydown)
        self.assertNotIn('Cvar_Set', keydown)
        dispatch = extract_function((ROOT / 'src/client/ui/menu.c').read_text(),
                                    'menuSound_t Menu_Keydown(menuFrameWork_t *menu, int key)')
        self.assertLess(dispatch.index('menu->keydown(menu, key)'), dispatch.index('Menu_DefaultKey'))
        keys = (ROOT / 'src/client/keys.c').read_text()
        self.assertRegex(keys, r'else if \(cls.key_dest & KEY_MENU\) \{\s*UI_KeyEvent\(key, down\);')
        self.assertIn('M_Menu_Camera();', (ROOT / 'src/client/ui/ui.c').read_text())
        public = (ROOT / 'inc/client/ui.h').read_text()
        self.assertIn('#define     UI_CameraValue(v, lo, hi) Cvar_ClampValue(v, lo, hi)', public)
        self.assertIn("'src/client/ui/camera.c'", (ROOT / 'meson.build').read_text())


if __name__ == '__main__':
    unittest.main()
