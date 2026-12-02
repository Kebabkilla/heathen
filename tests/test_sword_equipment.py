"""Actual opt-in selection/attachment/input/render helpers with mocked imports."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT=Path(__file__).resolve().parents[1]


class SwordEquipmentTests(unittest.TestCase):
    compile_run=test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_selection_attachment_motion_restore_and_lifecycle(self):
        source=(ROOT/'tests/sword_preview_test.c').read_text().split('int main(void)')[0]
        source=source.replace(extract_function(source,'void G_ClearSwordEquipment('),'')
        source+=(ROOT/'tests/sword_equipment_test.c').read_text()
        source=source.replace('../src/game/g_local.h',str(ROOT/'src/game/g_local.h'))
        for marker,filename,signature in (
                ('ANGLES','src/shared/shared.c','void AngleVectors('),
                ('COMMAND','src/game/g_cmds.c','static void Cmd_SwordSelect_f('),
                ('DISCONNECT','src/game/p_client.c','void ClientDisconnect('),
                ('THINK_WEAPON','src/game/p_weapon.c','void Think_Weapon(')):
            source=source.replace('/* '+marker+' */',extract_function((ROOT/filename).read_text(),signature))
        module='\n'.join((ROOT/'src/game'/filename).read_text().replace('#include "g_local.h"','')
                         for filename in ('g_sword.c','g_sword_equip.c'))
        self.compile_run(source.replace('/* SWORD_MODULE */',module))

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_equipped_attack_uses_existing_camera_validation_and_timed_path(self):
        source=(ROOT/'tests/camera_aim_server_test.c').read_text().split('int main(void)')[0]
        source+=(ROOT/'tests/melee_command_test.c').read_text().split('int main(void)')[0]
        source=source.replace('../src/game/g_local.h',str(ROOT/'src/game/g_local.h'))
        for marker,filename,signature in (
                ('ANGLES','src/shared/shared.c','void AngleVectors('),
                ('CLIENT_CAMERA','src/client/entities.c','static void CL_SetupThirdPersionView('),
                ('TRACE_KIND','src/game/g_cmds.c','static const char *AimCheck_TraceKind('),
                ('READ_SETTING','src/game/g_cmds.c','static bool CameraAim_ReadSetting('),
                ('CAMERA_QUERY','src/game/g_cmds.c','static bool CameraAim_Query('),
                ('CAMERA_COMMAND','src/game/g_cmds.c','static void Cmd_CameraAimCheck_f('),
                ('MELEE_COMMAND','src/game/g_cmds.c','static void Cmd_MeleeTest_f('),
                ('TARGET_COMMAND','src/game/g_cmds.c','static void Cmd_MeleeTarget_f(')):
            source=source.replace('/* '+marker+' */',extract_function((ROOT/filename).read_text(),signature))
        source+='\nstatic cvar_t equipment_gate={.value=1};\ncvar_t *g_swordequip=&equipment_gate;\n'
        source+=extract_function((ROOT/'src/game/g_cmds.c').read_text(),'static void Cmd_SwordAttack_f(')
        source+=r'''
int main(void) {
 reset();enabled.value=2;Cmd_SwordAttack_f(&edicts[1]);assert(!queries && !timed_starts);
 client.sword_selection=2;Cmd_SwordAttack_f(&edicts[1]);assert(!queries);
 client.sword_selection=1;equipment_gate.value=0;Cmd_SwordAttack_f(&edicts[1]);assert(!queries);
 equipment_gate.value=1;enabled.value=1;Cmd_SwordAttack_f(&edicts[1]);assert(!queries);
 reset();enabled.value=2;client.sword_selection=1;arguments=7;Cmd_SwordAttack_f(&edicts[1]);assert(!queries);
 arguments=6;args[2]="nan";Cmd_SwordAttack_f(&edicts[1]);assert(!queries);
 reset();enabled.value=2;client.sword_selection=1;camera_embedded=true;
 Cmd_SwordAttack_f(&edicts[1]);assert(queries==1 && !timed_starts);
 reset();enabled.value=2;client.sword_selection=1;
 Cmd_SwordAttack_f(&edicts[1]);assert(queries==3 && timed_starts==1 && !strikes);
 Cmd_SwordAttack_f(&edicts[1]);assert(queries==3 && timed_starts==1);
 assert(edicts[1].health==100 && client.v_angle[YAW]==0);
 return 0;
}
'''
        self.compile_run(source)

    def test_opt_in_menu_explicit_lifecycle_and_no_inventory_or_save_additions(self):
        self.assertIn('gi.cvar("g_swordequip", "0", 0)',(ROOT/'src/game/g_main.c').read_text())
        menu=(ROOT/'mygame/q2pro.menu').read_text()
        for name in ('sword','unarmed','stock'):
            self.assertIn('cmd swordselect '+name,menu)
        self.assertIn('pushmenu equipment',menu)
        for filename in ('g_spawn.c','g_save.c'):
            self.assertIn('sword_selection = 0;',(ROOT/'src/game'/filename).read_text())
        save=(ROOT/'src/game/g_save.c').read_text()
        fields=save.split('static const save_field_t clientfields[] = {')[1].split('};',1)[0]
        self.assertNotIn('sword_selection',fields)
        self.assertIn('G_ClearSwordEquipment(ent);',extract_function(save,'void ReadLevel('))
        module=(ROOT/'src/game/g_sword_equip.c').read_text()
        for forbidden in ('inventory[','T_Damage(','gi.trace(','pmove.origin','pmove.velocity'):
            self.assertNotIn(forbidden,module)
        self.assertIn('swordselect',(ROOT/'game.fgd').read_text())
        self.assertIn('G_SwordWeaponOverride(ent)',extract_function((ROOT/'src/game/p_weapon.c').read_text(),'void Think_Weapon('))

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_primary_input_edges_and_cosmetic_prediction_attachment(self):
        source=(ROOT/'tests/sword_equipment_client_test.c').read_text().replace(
            '../src/client/client.h',str(ROOT/'src/client/client.h'))
        for marker,filename,signature in (
                ('ANGLES','src/shared/shared.c','void AngleVectors('),
                ('OWNER_CACHE','src/client/entities.c','static void CL_CacheSwordOwner('),
                ('HAND_X','src/client/entities.c','static float CL_SwordHandX('),
                ('ATTACK_DOWN','src/client/input.c','static void IN_AttackDown('),
                ('HELD_SETUP','src/client/entities.c','static int CL_SetupHeldSword(')):
            source=source.replace('/* '+marker+' */',extract_function((ROOT/filename).read_text(),signature))
        self.compile_run(source,client=True)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_sword_request_snapshots_applied_camera_preferences(self):
        source=(ROOT/'tests/camera_aim_client_test.c').read_text().split('int main(void)')[0]
        source=source.replace('../src/client/client.h',str(ROOT/'src/client/client.h'))
        for marker,signature in (
                ('SEND_SETTINGS','static void CL_SendCameraSettings('),
                ('COMMAND','static void CL_CameraAimCheck_f('),
                ('MELEE_COMMAND','static void CL_MeleeTest_f(')):
            source=source.replace('/* '+marker+' */',extract_function((ROOT/'src/client/main.c').read_text(),signature))
        source+=extract_function((ROOT/'src/client/main.c').read_text(),'static void CL_SwordAttack_f(')
        source+=r'''
int main(void) {
 mode.value=1;range.value=80;height.value=16;side.value=20;angle.value=0;
 cls.state=ca_active;CL_SwordAttack_f();assert(sends==1);
 assert(!strcmp(command,"swordattack 1 80.0000 16.0000 20.0000 0.0000"));
 arguments=2;CL_SwordAttack_f();assert(sends==1);
 arguments=1;side.value=NAN;CL_SwordAttack_f();assert(sends==1);
 side.value=20;cls.demo.playback=true;CL_SwordAttack_f();assert(sends==1);
 return 0;
}
'''
        self.compile_run(source,client=True)
