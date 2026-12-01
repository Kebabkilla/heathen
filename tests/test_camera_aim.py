"""Camera-first intent is not a client-supplied hit or an attack permission."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class CameraAimTests(unittest.TestCase):
    def compile_run(self, source, client=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(source)
            result = subprocess.run([
                shutil.which('cc'), '-std=c11', '-fms-extensions',
                '-DUSE_CLIENT=' + str(int(client)), '-DUSE_PROTOCOL_EXTENSIONS=1',
                '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                str(path / 'test.c'), '-lm', '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_manual_host_gate_authority_and_lifecycle(self):
        game = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_cameraaimcheck", "0", 0)', game)
        commands = (ROOT / 'src/game/g_cmds.c').read_text()
        command = extract_function(commands, 'static void Cmd_CameraAimCheck_f(')
        query = extract_function(commands, 'static bool CameraAim_Query(')
        self.assertIn('ent->s.origin', query)
        self.assertIn('ent->viewheight', query)
        self.assertIn('client->v_angle', command)
        self.assertEqual(query.count('gi.trace('), 3)
        self.assertIn('ent, CONTENTS_SOLID)', query)
        self.assertEqual(query.count('ent, MASK_SHOT)'), 2)
        self.assertIn('BASE_FRAMERATE', command)
        self.assertIn('gi.argc() != 6', command)
        for forbidden in ('T_Damage(', 'fire_', 'Weapon_', 'G_Spawn(', 'Cvar_Set',
                          'gi.Write', 'gi.multicast', 'gi.unicast', 's.angles', 'pose.'):
            self.assertNotIn(forbidden, command)
        dispatch = extract_function(commands, 'void ClientCommand(')
        self.assertLess(dispatch.index('if (level.intermission_framenum)'),
                        dispatch.index('Cmd_CameraAimCheck_f(ent);'))
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('{ "cameraaimcheck", CL_CameraAimCheck_f }', main)
        helper = extract_function(main, 'static void CL_SendCameraSettings(')
        self.assertIn('cls.state != ca_active || cls.demo.playback', helper)
        for forbidden in ('UI_CameraValue', 'cl.refdef', 'cl.aimDebugPoint', 'Cvar_Set', 'Cbuf_'):
            self.assertNotIn(forbidden, helper)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('cameraaimcheck', path.read_text())
        save = (ROOT / 'src/game/g_save.c').read_text()
        for prefix in ('game.clients[i]', 'ent->client'):
            accessor = '->' if prefix.endswith('client') else '.'
            self.assertIn(prefix + accessor + 'cameraaim_reported = false;', save)
        spawn = (ROOT / 'src/game/g_spawn.c').read_text()
        self.assertIn('game.clients[i].cameraaim_reported = false;', spawn)
        self.assertIn('g_cameraaimcheck / cameraaimcheck', (ROOT / 'game.fgd').read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_client_request_snapshot(self):
        source = (ROOT / 'tests/camera_aim_client_test.c').read_text().replace(
            '../src/client/client.h', str(ROOT / 'src/client/client.h'))
        helper = extract_function((ROOT / 'src/client/main.c').read_text(),
                                  'static void CL_CameraAimCheck_f(')
        source = source.replace('/* SEND_SETTINGS */', extract_function(
            (ROOT / 'src/client/main.c').read_text(), 'static void CL_SendCameraSettings('))
        source = source.replace('/* MELEE_COMMAND */', extract_function(
            (ROOT / 'src/client/main.c').read_text(), 'static void CL_MeleeTest_f('))
        self.compile_run(source.replace('/* COMMAND */', helper), client=True)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_server_guards_paths_and_client_camera_parity(self):
        source = (ROOT / 'tests/camera_aim_server_test.c').read_text().replace(
            '../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('CLIENT_CAMERA', 'src/client/entities.c', 'static void CL_SetupThirdPersionView('),
                ('TRACE_KIND', 'src/game/g_cmds.c', 'static const char *AimCheck_TraceKind('),
                ('READ_SETTING', 'src/game/g_cmds.c', 'static bool CameraAim_ReadSetting('),
                ('CAMERA_QUERY', 'src/game/g_cmds.c', 'static bool CameraAim_Query('),
                ('CAMERA_COMMAND', 'src/game/g_cmds.c', 'static void Cmd_CameraAimCheck_f(')):
            source = source.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_center_marker_and_hud_independence(self):
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('Cvar_Get("cl_cameraaimdebug", "0", 0)', main)
        screen = (ROOT / 'src/client/screen.c').read_text()
        active = extract_function(screen, 'static void SCR_DrawActive(')
        self.assertGreater(active.index('SCR_DrawCameraAimDebug();'), active.index('SCR_Draw2D();'))
        marker = extract_function(screen, 'static void SCR_DrawCameraAimDebug(')
        for forbidden in ('CL_ClientCommand', 'Cvar_Set', 'trace(', 'scr_draw2d', 'scr_crosshair'):
            self.assertNotIn(forbidden, marker)
        source = (ROOT / 'tests/camera_aim_marker_test.c').read_text().replace(
            '../src/client/client.h', str(ROOT / 'src/client/client.h'))
        self.compile_run(source.replace('/* MARKER */', marker), client=True)
