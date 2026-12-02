"""Compile the actual art-preview placement/command/disconnect code."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class SwordPreviewTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_server_preview_gates_placement_throttle_clear_disconnect_and_isolation(self):
        harness=(ROOT/'tests/sword_preview_test.c').read_text().replace(
            '../src/game/g_local.h',str(ROOT/'src/game/g_local.h'))
        for marker,filename,signature in (
                ('ANGLES','src/shared/shared.c','void AngleVectors('),
                ('COMMAND','src/game/g_cmds.c','static void Cmd_SwordPreview_f('),
                ('DISCONNECT','src/game/p_client.c','void ClientDisconnect(')):
            harness=harness.replace('/* '+marker+' */',extract_function((ROOT/filename).read_text(),signature))
        module=(ROOT/'src/game/g_sword.c').read_text()
        harness=harness.replace('/* SWORD_MODULE */',module.replace('#include "g_local.h"',''))
        self.compile_run(harness)

    def test_default_off_no_map_spawn_or_damage_path(self):
        self.assertIn('gi.cvar("g_swordpreview", "0", 0)',(ROOT/'src/game/g_main.c').read_text())
        module=(ROOT/'src/game/g_sword.c').read_text()
        self.assertNotIn('T_Damage(',module)
        self.assertNotIn('SP_heathen_sword_preview',(ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn('g_swordpreview',(ROOT/'game.fgd').read_text())
        for path in (ROOT/'mygame').glob('*.cfg'):
            self.assertNotIn('g_swordpreview',path.read_text())
        dispatch=extract_function((ROOT/'src/game/g_cmds.c').read_text(),'void ClientCommand(')
        self.assertLess(dispatch.index('if (level.intermission_framenum)'),dispatch.index('Cmd_SwordPreview_f(ent);'))
