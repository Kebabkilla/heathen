"""Dummy-only character-origin fan hits, bounded reach, deduplication and host gates."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class MeleeTests(unittest.TestCase):
    # Reuse compilation utility without inheriting/discovering the camera test cases again.
    compile_run = test_camera_aim.CameraAimTests.compile_run

    def test_default_off_dummy_only_scope_and_lifecycle(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_meleetest", "0", 0)', main)
        commands = (ROOT / 'src/game/g_cmds.c').read_text()
        dispatch = extract_function(commands, 'void ClientCommand(')
        for signature in ('Cmd_MeleeTest_f', 'Cmd_MeleeTarget_f'):
            self.assertLess(dispatch.index('if (level.intermission_framenum)'), dispatch.index(signature + '(ent);'))
            helper = extract_function(commands, 'static void ' + signature + '(')
            self.assertIn('g_meleetest->value', helper)
            self.assertIn('melee_swung', helper)
            self.assertIn('BASE_FRAMERATE * 3 / 5', helper)
            self.assertNotIn('T_Damage(', helper)
        for filename, prefix in (('g_save.c', 'game.clients[i].'), ('g_spawn.c', 'game.clients[i].')):
            self.assertIn(prefix + 'melee_swung = false;', (ROOT / 'src/game' / filename).read_text())
        module = (ROOT / 'src/game/g_melee.c').read_text()
        self.assertIn('!ent->client', extract_function(module, 'static bool MeleeTest_IsDummy('))
        self.assertIn('"misc_heathen_dummy"', module)
        self.assertIn('dummy->activator = ent;', module)
        self.assertNotIn('dummy->owner = ent;', module)  # Owned entities can be skipped by engine traces.
        self.assertIn('{ "misc_heathen_dummy", SP_misc_heathen_dummy }', (ROOT / 'src/game/g_spawn.c').read_text())
        self.assertIn('= misc_heathen_dummy :', (ROOT / 'game.fgd').read_text())
        self.assertIn('{ P_die, debris_die }', (ROOT / 'src/game/g_ptrs.c').read_text())
        callback = extract_function((ROOT / 'src/game/g_misc.c').read_text(), 'void debris_die(')
        self.assertIn('G_FreeEdict(self)', callback)
        self.assertNotIn('Throw', callback)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set g_meleetest 2' in path.read_text(), path.name == 'heathen-test.cfg')
            self.assertNotIn('cmd meleetest', path.read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_fan_collection_dummy_damage_and_bounded_placement(self):
        harness = (ROOT / 'tests/melee_test.c').read_text().replace(
            '../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        harness = harness.replace('/* ANGLES */', extract_function(
            (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
        harness = harness.replace('/* FREE_DIE */', extract_function(
            (ROOT / 'src/game/g_misc.c').read_text(), 'void debris_die('))
        harness = harness.replace('/* FREE_EDICT */', extract_function(
            (ROOT / 'src/game/g_utils.c').read_text(), 'void G_FreeEdict('))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_commands_camera_convergence_cooldown_and_no_target_claims(self):
        harness = (ROOT / 'tests/camera_aim_server_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_command_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('CLIENT_CAMERA', 'src/client/entities.c', 'static void CL_SetupThirdPersionView('),
                ('TRACE_KIND', 'src/game/g_cmds.c', 'static const char *AimCheck_TraceKind('),
                ('READ_SETTING', 'src/game/g_cmds.c', 'static bool CameraAim_ReadSetting('),
                ('CAMERA_QUERY', 'src/game/g_cmds.c', 'static bool CameraAim_Query('),
                ('CAMERA_COMMAND', 'src/game/g_cmds.c', 'static void Cmd_CameraAimCheck_f('),
                ('MELEE_COMMAND', 'src/game/g_cmds.c', 'static void Cmd_MeleeTest_f('),
                ('TARGET_COMMAND', 'src/game/g_cmds.c', 'static void Cmd_MeleeTarget_f(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_damage_and_free_only_death_on_training_dummy(self):
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        mock = extract_function(harness, 'void T_Damage(')
        combat = (ROOT / 'src/game/g_combat.c').read_text()
        dependencies = r"""
static cvar_t skill_value = { .value = 1 }, coop_value = { .value = 1 }, zero;
cvar_t *skill=&skill_value, *coop=&coop_value, *deathmatch=&zero, *dmflags=&zero;
int meansOfDeath;
static int effects;
static int CheckPowerArmor(edict_t *e,const vec3_t p,const vec3_t n,int d,int f) { assert(!e->client && !(e->svflags&SVF_MONSTER)); return 0; }
static int CheckArmor(edict_t *e,const vec3_t p,const vec3_t n,int d,int t,int f) { assert(!e->client);return 0; }
static bool CheckTeamDamage(edict_t *a,edict_t *b) { return false; }
bool OnSameTeam(edict_t *a,edict_t *b) { assert(false);return false; }
static void M_ReactToDamage(edict_t *a,edict_t *b) { assert(false); }
void monster_death_use(edict_t *e) { assert(false); }
static void SpawnDamage(int type,const vec3_t p,const vec3_t n,int amount) { assert(queries==9 && type==TE_SPARKS);effects++; }
"""
        dependencies += extract_function((ROOT / 'src/shared/shared.c').read_text(), 'vec_t VectorNormalize(')
        dependencies += extract_function((ROOT / 'src/shared/shared.c').read_text(), 'vec_t VectorNormalize2(')
        dependencies += extract_function(combat, 'static void Killed(')
        harness = harness.replace(mock, dependencies + extract_function(combat, 'void T_Damage('))
        harness += r"""
int main(void) {
 reset();
 for(int i=0;i<4;i++) {
   queries=0;assert(swing()==1);
   assert(edicts[1].health==100 && edicts[2].health==100);
   if(i<3)assert(edicts[11].health==100-25*(i+1));
 }
 assert(!edicts[11].inuse && frees==1 && effects==4 && meansOfDeath==MOD_HIT);
 reset();edicts[11].flags|=FL_GODMODE;assert(swing()==1 && edicts[11].health==100 && !frees);
 reset();guard_gate.value=1;edicts[11].s.origin[0]=30;edicts[11].s.angles[YAW]=180;
 int before_effects=effects;
 assert(swing()==0 && edicts[11].health==100 && effects==before_effects && !frees);
 guard_gate.value=0;queries=0;assert(swing()==1 && edicts[11].health==75 && effects==before_effects+1);
 reset();push_gate.value=1;edicts[11].s.origin[0]=30;edicts[11].flags|=FL_GODMODE;
 assert(swing()==1 && edicts[11].health==100 && !VectorLengthSquared(edicts[11].velocity));
 reset();push_gate.value=1;edicts[11].s.origin[0]=30;
 assert(swing()==1 && edicts[11].health==75 && edicts[11].velocity[0]==120);
 assert(edicts[11].flags & FL_NO_KNOCKBACK); // Stock knockback remains disabled.
 return 0;
}
"""
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        harness = harness.replace('/* ANGLES */', extract_function(
            (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
        harness = harness.replace('/* FREE_DIE */', extract_function(
            (ROOT / 'src/game/g_misc.c').read_text(), 'void debris_die('))
        harness = harness.replace('/* FREE_EDICT */', extract_function(
            (ROOT / 'src/game/g_utils.c').read_text(), 'void G_FreeEdict('))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    def test_timed_lifecycle_and_game_tick_hook(self):
        flow = extract_function((ROOT / 'src/game/g_main.c').read_text(),
                                'static void ClientEndServerFrames(')
        self.assertLess(flow.index('ClientEndServerFrame(ent);'), flow.index('G_UpdateMeleeTest(ent);'))
        self.assertLess(flow.index('G_UpdateMeleeTest(ent);'), flow.index('G_SendPlayerPoses();'))
        for filename, prefix in (('g_save.c', 'game.clients[i]'),
                                 ('g_save.c', 'ent->client'), ('g_spawn.c', 'game.clients[i]')):
            source = (ROOT / 'src/game' / filename).read_text()
            accessor = '->' if prefix.endswith('client') else '.'
            field = prefix + accessor + 'melee_attack'
            self.assertIn('memset(&' + field + ', 0, sizeof(' + field + '));', source)
        client = (ROOT / 'src/game/p_client.c').read_text()
        disconnect = extract_function(client, 'void ClientDisconnect(')
        self.assertIn('G_CancelMeleeTest(ent);', disconnect)
        self.assertIn('G_ClearMeleeTestTargets(ent);', disconnect)
        self.assertLess(disconnect.index('G_ClearMeleeTestTargets(ent);'), disconnect.index('ent->inuse = false;'))
        spawn = extract_function(client, 'static void PutClientInServer(edict_t *ent)\n{')
        self.assertIn('memset(client, 0, sizeof(*client));', spawn)
        saved = (ROOT / 'src/game/g_save.c').read_text().split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('melee_attack', saved)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_timed_windows_dedup_cancel_movement_and_player_isolation(self):
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/timed_melee_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        harness = harness.replace('/* ANGLES */', extract_function(
            (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
        harness = harness.replace('/* FREE_DIE */', extract_function(
            (ROOT / 'src/game/g_misc.c').read_text(), 'void debris_die('))
        harness = harness.replace('/* FREE_EDICT */', extract_function(
            (ROOT / 'src/game/g_utils.c').read_text(), 'void G_FreeEdict('))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_optional_arc_wire_geometry_no_extra_damage_or_out_of_window_effects(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_meleearcdebug", "0", 0)', main)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('g_meleearcdebug', path.read_text())
        tents = (ROOT / 'src/client/tent.c').read_text()
        laser = extract_function(tents, 'static void CL_ParseLaser(')
        self.assertIn('l->lifetime = 100;', laser)
        self.assertNotIn('R_Register', laser)
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_arc_debug_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        harness = harness.replace('/* ANGLES */', extract_function(
            (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
        harness = harness.replace('/* FREE_DIE */', extract_function(
            (ROOT / 'src/game/g_misc.c').read_text(), 'void debris_die('))
        harness = harness.replace('/* FREE_EDICT */', extract_function(
            (ROOT / 'src/game/g_utils.c').read_text(), 'void G_FreeEdict('))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_disconnect_removes_only_departing_players_fixture_with_gate_off(self):
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_disconnect_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('FREE_DIE', 'src/game/g_misc.c', 'void debris_die('),
                ('FREE_EDICT', 'src/game/g_utils.c', 'void G_FreeEdict('),
                ('DISCONNECT', 'src/game/p_client.c', 'void ClientDisconnect(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_guard_front_side_rear_and_whole_swing_block_dedup(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_meleetestguard", "0", 0)', main)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('g_meleetestguard', path.read_text())
        module = (ROOT / 'src/game/g_melee.c').read_text()
        guard = extract_function(module, 'static bool MeleeTest_Guarded(')
        for forbidden in ('gi.argv', 'gi.trace', 'camera', 'client->', 'pose.'):
            self.assertNotIn(forbidden, guard)
        self.assertIn('g_meleetestguard', (ROOT / 'game.fgd').read_text())
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_guard_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('FREE_DIE', 'src/game/g_misc.c', 'void debris_die('),
                ('FREE_EDICT', 'src/game/g_utils.c', 'void G_FreeEdict(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        harness = harness.replace('/* MELEE_MODULE */', module.replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_optional_dummy_ground_shove_collision_support_and_damping(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_meleetestpush", "0", 0)', main)
        flow = extract_function(main, 'static void ClientEndServerFrames(')
        self.assertLess(flow.index('G_UpdateMeleeTest(ent);'), flow.index('G_UpdateMeleeDummies();'))
        self.assertLess(flow.index('G_UpdateMeleeDummies();'), flow.index('G_SendPlayerPoses();'))
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('g_meleetestpush', path.read_text())
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_push_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('FREE_DIE', 'src/game/g_misc.c', 'void debris_die('),
                ('FREE_EDICT', 'src/game/g_utils.c', 'void G_FreeEdict(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_optional_alternating_timed_order_commitment_resets_and_player_isolation(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_meleetestalternate", "0", 0)', main)
        for filename, prefix in (('g_save.c', 'game.clients[i].'),
                                 ('g_save.c', 'ent->client->'), ('g_spawn.c', 'game.clients[i].')):
            self.assertIn(prefix + 'melee_next_reverse = false;', (ROOT / 'src/game' / filename).read_text())
        saved = (ROOT / 'src/game/g_save.c').read_text().split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('melee_next_reverse', saved)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set g_meleetestalternate 1' in path.read_text(), path.name == 'heathen-test.cfg')
        harness = (ROOT / 'tests/melee_test.c').read_text().split('int main(void)')[0]
        harness += (ROOT / 'tests/melee_alternate_test.c').read_text()
        harness = harness.replace('../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
        for marker, filename, signature in (
                ('ANGLES', 'src/shared/shared.c', 'void AngleVectors('),
                ('FREE_DIE', 'src/game/g_misc.c', 'void debris_die('),
                ('FREE_EDICT', 'src/game/g_utils.c', 'void G_FreeEdict(')):
            harness = harness.replace('/* ' + marker + ' */', extract_function((ROOT / filename).read_text(), signature))
        harness = harness.replace('/* MELEE_MODULE */',
                                  (ROOT / 'src/game/g_melee.c').read_text().replace('#include "g_local.h"', ''))
        self.compile_run(harness)
