"""Repeatable practice uses actual game helpers with mocked engine imports."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


def practice_harness():
    source = (ROOT / 'tests/sword_practice_test.c').read_text().replace(
        '../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
    source = source.replace('/* ANGLES */', extract_function(
        (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
    for marker, filename in (('MELEE', 'g_melee.c'), ('PRACTICE', 'g_sword_practice.c')):
        source = source.replace('/* ' + marker + ' */',
                                (ROOT / 'src/game' / filename).read_text().replace('#include "g_local.h"', ''))
    return source.replace('/* COMMAND */', extract_function(
        (ROOT / 'src/game/g_cmds.c').read_text(), 'static void Cmd_SwordPractice_f('))


class SwordPracticeTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_menu_command_practice_hits_respawn_guards_and_cleanup(self):
        self.compile_run(practice_harness())

    def test_transient_cleanup_tick_order_menu_and_server_authority(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        flow = extract_function(main, 'static void ClientEndServerFrames(')
        self.assertLess(flow.index('G_UpdateMeleeTest(ent);'), flow.index('G_UpdateSwordPractice(ent);'))
        self.assertLess(flow.index('G_UpdateSwordPractice(ent);'), flow.index('G_UpdateMeleeDummies();'))
        # Distinct loop: do not recreate targets during another player's sweep.
        self.assertEqual(flow[:flow.index('G_UpdateSwordPractice(ent);')].count('for (i = 0;'), 2)
        menu = (ROOT / 'mygame/q2pro.menu').read_text()
        self.assertIn('cmd swordpractice start', menu)
        self.assertIn('cmd swordpractice stop', menu)
        self.assertNotIn('set g_meleetest', menu)
        self.assertNotIn('set g_swordequip', menu)
        command = extract_function((ROOT / 'src/game/g_cmds.c').read_text(), 'void ClientCommand(')
        self.assertLess(command.index('if (level.intermission_framenum)'), command.index('Cmd_SwordPractice_f(ent);'))
        for filename in ('g_spawn.c', 'g_save.c'):
            self.assertIn('memset(&game.clients[i].sword_practice, 0,', (ROOT / 'src/game' / filename).read_text())
        save = (ROOT / 'src/game/g_save.c').read_text()
        fields = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('sword_practice', fields)
        load = extract_function(save, 'void ReadLevel(')
        self.assertIn('G_StopSwordPractice(ent);', load)
        self.assertIn('ent->style == SWORD_PRACTICE_STYLE', load)
        self.assertIn('"misc_heathen_dummy"', load)
        disconnect = extract_function((ROOT / 'src/game/p_client.c').read_text(), 'void ClientDisconnect(')
        self.assertLess(disconnect.index('G_StopSwordPractice(ent);'), disconnect.index('ent->inuse = false;'))
        selection = extract_function((ROOT / 'src/game/g_sword_equip.c').read_text(), 'void G_SelectSword(')
        self.assertIn('G_StopSwordPractice(ent);', selection)
        module = (ROOT / 'src/game/g_sword_practice.c').read_text()
        for forbidden in ('T_Damage(', 'gi.cvar_set', 'gi.cvar_forceset', '->think =', '->owner ='):
            self.assertNotIn(forbidden, module)
        self.assertIn('swordpractice start|reset|stop', (ROOT / 'game.fgd').read_text())
        self.assertIn("'src/game/g_sword_practice.c'", (ROOT / 'meson.build').read_text())


if __name__ == '__main__':
    unittest.main()
