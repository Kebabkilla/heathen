"""Non-firing server aim command: real game types/functions, mocked imports."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class ServerAimCheckTests(unittest.TestCase):
    def test_server_opt_in_and_dispatch_without_diagnostic_binding(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        registration = re.search(r'gi\.cvar\("g_aimcheck", "([^"]+)", ([^)]+)\)', main)
        self.assertIsNotNone(registration)
        self.assertEqual(registration.groups(), ('0', '0'))
        source = (ROOT / 'src/game/g_cmds.c').read_text()
        dispatch = extract_function(source, 'void ClientCommand(edict_t *ent)')
        self.assertRegex(dispatch, r'Q_stricmp\(cmd, "aimcheck"\) == 0\)\s*Cmd_AimCheck_f\(ent\)')
        self.assertLess(dispatch.index('if (level.intermission_framenum)'),
                        dispatch.index('Cmd_AimCheck_f(ent);'))
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotRegex(path.read_text(), r'(?m)^\s*(?:seta?\s+)?g_aimcheck\s')
            self.assertNotRegex(path.read_text(), r'(?m)^\s*bind\s+\S+\s+"?aimcheck')

    def test_authority_boundary_and_diagnostic_only_scope(self):
        source = (ROOT / 'src/game/g_cmds.c').read_text()
        helper = extract_function(source, 'static void Cmd_AimCheck_f(edict_t *ent)')
        self.assertIn('ent->s.origin', helper)
        self.assertIn('ent->viewheight', helper)
        self.assertIn('ent->client->v_angle', helper)
        self.assertEqual(helper.count('gi.trace('), 3)
        self.assertEqual(helper.count('ent, MASK_SHOT)'), 3)
        self.assertNotRegex(helper, r'gi\.(?:argv|args|Write\w*|multicast|unicast|sound)\(')
        self.assertNotRegex(helper, r'\b(?:T_Damage|T_RadiusDamage|fire_\w+|Weapon_\w+|G_Spawn)\(')
        self.assertNotIn('cl_thirdperson', helper)
        self.assertNotIn('aimfix->', helper)
        self.assertNotIn('Cvar_Set', helper)
        self.assertIn('if (gi.argc() != 1)', helper)
        # Responses are unicast text to the requester through the game import.
        self.assertEqual(helper.count('gi.cprintf('), helper.count('gi.cprintf(ent, PRINT_HIGH,'))

    @unittest.skipUnless(shutil.which('cc'), 'Requires GCC/Clang-compatible cc')
    def test_actual_command_with_mocked_server_traces(self):
        commands = (ROOT / 'src/game/g_cmds.c').read_text()
        shared = (ROOT / 'src/shared/shared.c').read_text()
        utils = (ROOT / 'src/game/g_utils.c').read_text()
        harness = (ROOT / 'tests/server_aim_check_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', (ROOT / 'src/game/g_local.h').as_posix())
        for placeholder, text, signature in (
                ('ANGLE_VECTORS_FUNCTION', shared, 'void AngleVectors('),
                ('PROJECT_SOURCE_FUNCTION', utils, 'void G_ProjectSource('),
                ('TRACE_KIND_FUNCTION', commands, 'static const char *AimCheck_TraceKind('),
                ('AIM_CHECK_FUNCTION', commands, 'static void Cmd_AimCheck_f(')):
            harness = harness.replace('/* ' + placeholder + ' */', extract_function(text, signature))
        with tempfile.TemporaryDirectory(prefix='heathen server aim check ') as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            result = subprocess.run(
                [shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_PROTOCOL_EXTENSIONS=1',
                 '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                 str(path / 'test.c'), '-lm', '-o', str(path / 'test')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
