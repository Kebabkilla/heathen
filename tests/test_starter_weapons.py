"""Distinct neutral starter axe: definition, authoritative attack, draw, staging."""
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

import test_attack_commitment
import test_camera_aim
import test_sentinel
import test_sword_equipment
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import static_model


def axe_combat_prefix():
    source = test_sentinel.sentinel_harness().split('int main(void)')[0]
    source = source.replace('Distance(start, end) - 60',
                            'Distance(start, end) - G_MeleeWeapon(ignore->client->melee_attack.weapon_selection)->reach')
    source = source.replace('attacker->client && damage == 25',
                            'attacker->client && damage == G_MeleeWeapon(attacker->client->melee_attack.weapon_selection)->damage')
    source = source.replace('!strcmp(path, "models/heathen_sentinel/tris.md2")',
                            '(!strcmp(path, "models/heathen_sentinel/tris.md2") || !strcmp(path, "players/male/tris.md2"))')
    return source


class StarterWeaponTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_definition_tradeoffs_phase_boundaries_and_no_initial_axe_step(self):
        self.compile_run(axe_combat_prefix() + r'''
int main(void) {
 const melee_weapon_t *s=G_MeleeWeapon(SWORD_EQUIP_SWORD),*a=G_MeleeWeapon(SWORD_EQUIP_AXE);
 assert(s->damage==25 && s->reach==60 && s->arc==90 && s->windup==2 && s->contact_end==5 && s->complete==8 && s->step_speed==60);
 assert(a->damage==32 && a->reach==52 && a->arc==110 && a->windup==3 && a->contact_end==6 && a->complete==10 && !a->step_speed);
 assert(!G_MeleeEquipped(SWORD_EQUIP_UNARMED) && !G_MeleeEquipped(-1) && G_MeleeEquipped(SWORD_EQUIP_AXE));
 reset();clients[0].sword_selection=SWORD_EQUIP_AXE;edict_t *e=spawn();sword_contact=e;
 edicts[1].velocity[0]=200;clients[0].ps.pmove.velocity[0]=1600;
 assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 assert(clients[0].ps.pmove.pm_time==(1000 >> PM_TIME_SHIFT) && !edicts[1].velocity[0] && !clients[0].ps.pmove.velocity[0]);
 for(int age=1;age<=10;age++) {
  int before=queries;level.framenum++;G_UpdateMeleeTest(&edicts[1]);
  assert(queries-before==((age>=3 && age<6)?3:0));
  assert(e->health==(age>=3?118:150));
  assert(clients[0].melee_attack.active==(age<10));
  before=queries;G_UpdateMeleeTest(&edicts[1]);assert(queries==before);
 }
 assert(enemy_damage==1 && !player_damage && clients[0].ps.pmove.pm_type==PM_NORMAL);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_immutable_axe_snapshot_and_independent_coop_sword_contact_sets(self):
        self.compile_run(axe_combat_prefix() + r'''
int main(void) {
 reset();clients[0].sword_selection=SWORD_EQUIP_AXE;edict_t *e=spawn();sword_contact=e;
 assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 assert(G_StartMeleeTest(&edicts[2],(vec3_t){1,0,0}));
 // Even internal selection mutation cannot change the accepted damage/cadence.
 // Public equipment commands reject a selection change while attacking.
 clients[0].sword_selection=SWORD_EQUIP_SWORD;
 for(int age=1;age<=10;age++) {
  level.framenum++;G_UpdateMeleeTest(&edicts[1]);G_UpdateMeleeTest(&edicts[2]);
  assert(clients[0].melee_attack.active==(age<10));
  assert(clients[1].melee_attack.active==(age<8));
 }
 assert(enemy_damage==2 && e->health==93 && !player_damage);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_defense_cancel_begins_only_after_contact_for_all_classes(self):
        self.compile_run(axe_combat_prefix() + r'''
int main(void) {
 for(int id=1;id<=3;id++)for(int age=0;age<10;age++) {
  reset();progression.value=evade.value=repulse.value=1;
  clients[0].sword_selection=SWORD_EQUIP_AXE;clients[0].pers.character.class_id=id;
  assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
  for(int i=0;i<age;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  assert(clients[0].melee_attack.defense_cancelled==(age>=6));
  assert(clients[0].ps.pmove.pm_type==((id==2 && age>=6)?PM_HEATHEN_ROLL:PM_HEATHEN_ATTACK));
  assert(!G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
  while(level.framenum<110){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  assert(!clients[0].melee_attack.active);
  if(id==2 && age>=6)assert(G_RogueRolling(&edicts[1]));
  else assert(clients[0].ps.pmove.pm_type==PM_NORMAL);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_damage_uses_real_damage_path_and_never_friendly_fire(self):
        def compile_real(source, client=False):
            source = source[:source.index('int main(void)')]
            source = source.replace('Distance(start, end) - 60', 'Distance(start, end) - 52')
            source += r'''
int main(void) {
 reset();clients[0].sword_selection=SWORD_EQUIP_AXE;edict_t *e=spawn();sword_contact=e;
 assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 for(int age=1;age<=10;age++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
 assert(e->health==118 && edicts[1].health==100 && edicts[2].health==100);
 sword_contact=&edicts[2];assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 for(int age=1;age<=10;age++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
 assert(edicts[2].health==100 && !clients[1].damage_blood);
 return 0;
}
'''
            self.compile_run(source)
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compile_real
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_equipment_axe_model_replacement_stock_suppression_and_cancel_lock(self):
        def compile_equipment(source, client=False):
            source = source[:source.index('int main(void)')]
            source = source.replace('if(!strcmp(name,"models/heathen_sword/model.md2"))return 77;',
                                    'if(!strcmp(name,"models/heathen_axe/model.md2"))return 78;\n'
                                    'if(!strcmp(name,"models/heathen_sword/model.md2"))return 77;')
            source += r'''
int main(void) {
 prepare();choose("axe");
 assert(clients[0].sword_selection==SWORD_EQUIP_AXE && clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]==HEATHEN_EQUIP_AXE);
 edict_t *held=&edicts[11];assert(held->s.modelindex==78 && held->activator==&edicts[1] && !held->takedamage);
 assert(spawns==1 && !traces && clients[0].ps.gunindex==0);
 clients[0].latched_buttons=BUTTON_ATTACK;Think_Weapon(&edicts[1]);assert(!stock_thinks);
 clients[0].melee_attack.active=true;clients[0].melee_attack.weapon_selection=SWORD_EQUIP_AXE;
 clients[0].melee_attack.start_frame=100;VectorSet(clients[0].melee_attack.direction,1,0,0);
 level.framenum=102;G_UpdateSwordEquipment(&edicts[1]);assert(held->s.angles[PITCH]==55); // Longer windup.
 level.framenum=103;G_UpdateSwordEquipment(&edicts[1]);assert(held->s.angles[PITCH]==80 && held->s.angles[YAW]==-41.25f);
 choose("sword");assert(clients[0].sword_selection==SWORD_EQUIP_AXE && !frees);
 clients[0].melee_attack.active=false;clients[0].ps.pmove.pm_type=PM_HEATHEN_ROLL;
 choose("sword");assert(clients[0].sword_selection==SWORD_EQUIP_AXE);
 clients[0].ps.pmove.pm_type=PM_NORMAL;choose("sword");assert(frees==1 && held->s.modelindex==77 && spawns==2);
 choose("axe");assert(frees==2 && held->s.modelindex==78 && spawns==3);
 choose("stock");assert(frees==3 && clients[0].ps.gunindex==88 && !G_SwordWeaponOverride(&edicts[1]));
 return 0;
}
'''
            self.compile_run(source)
        test = test_sword_equipment.SwordEquipmentTests('test_actual_selection_attachment_motion_restore_and_lifecycle')
        test.compile_run = compile_equipment
        test.test_actual_selection_attachment_motion_restore_and_lifecycle()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_client_axe_primary_edge_and_owner_attachment_use_same_safe_path(self):
        def compile_axe(source, client=False):
            # Repeat the accepted draw/input matrix against the axe slot/ack.
            self.compile_run(source.replace('models/heathen_sword/model.md2', 'models/heathen_axe/model.md2')
                            .replace('HEATHEN_EQUIP_SWORD', 'HEATHEN_EQUIP_AXE'), client=True)
        test = test_sword_equipment.SwordEquipmentTests('test_actual_primary_input_edges_and_cosmetic_prediction_attachment')
        test.compile_run = compile_axe
        test.test_actual_primary_input_edges_and_cosmetic_prediction_attachment()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_longer_commitment_prediction_snapshot_replay_all_abis(self):
        def compile_axe(source, client=False):
            # Same shared type; zero accepted step velocity, longer time budget.
            source = source.replace('800 >>', '1000 >>')
            source = source.replace('velocity[0]=60*8', 'velocity[0]=0')
            source = source.replace('i<100;', 'i<125;')
            source = source.replace('server.s.origin[0]>0', 'server.s.origin[0]==0')
            self.compile_run(source, client=True)
        test = test_attack_commitment.AttackCommitmentTests('test_actual_shared_pmove_collision_root_gravity_and_snapshot_replay_both_abis')
        test.compile_run = compile_axe
        test.test_actual_shared_pmove_collision_root_gravity_and_snapshot_replay_both_abis()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_keeps_dummy_guard_and_wall_occlusion_rules(self):
        self.compile_run(axe_combat_prefix() + r'''
int main(void) {
 for(int guarded=0;guarded<2;guarded++) {
  reset();clients[0].sword_selection=SWORD_EQUIP_AXE;guard.value=guarded;
  edict_t *e=G_Spawn();SP_misc_heathen_dummy(e);VectorSet(e->s.origin,100,0,0);e->s.angles[YAW]=180;sword_contact=e;
  assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
  for(int age=1;age<=10;age++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  assert(e->health==(guarded?100:68) && enemy_damage==!guarded);
 }
 reset();clients[0].sword_selection=SWORD_EQUIP_AXE;edict_t *e=spawn();
 sword_contact=edicts; // First trace hits world, never the enemy behind it.
 assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 for(int age=1;age<=10;age++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
 assert(e->health==150 && !enemy_damage);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_attack_request_still_uses_server_camera_validation(self):
        def compile_axe(source, client=False):
            self.compile_run(source.replace('client.sword_selection=1', 'client.sword_selection=SWORD_EQUIP_AXE'))
        test = test_sword_equipment.SwordEquipmentTests('test_actual_equipped_attack_uses_existing_camera_validation_and_timed_path')
        test.compile_run = compile_axe
        test.test_actual_equipped_attack_uses_existing_camera_validation_and_timed_path()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_axe_hud_ack_does_not_hide_class_defense(self):
        def compile_axe(source, client=False):
            source = source.replace('HEATHEN_EQUIP_SWORD', 'HEATHEN_EQUIP_AXE')
            source = source.replace('strstr(drawn[0],"HEALTH 90")', 'strstr(drawn[0],"HEALTH 90") && strstr(drawn[0],"LMB AXE")')
            self.compile_run(source, client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compile_axe
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()

    def test_generated_axe_is_distinct_reproducible_valid_and_preserves_sword(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory)
            static_model.generate_fallback(game)
            sword = (game / static_model.SLOT / 'model.md2').read_bytes()
            static_model.generate_starter_axe(game)
            data = (game / 'models/heathen_axe/model.md2').read_bytes()
            texture = (game / 'models/heathen_axe/skin.tga').read_bytes()
            static_model.generate_starter_axe(game)
            self.assertEqual(data, (game / 'models/heathen_axe/model.md2').read_bytes())
            self.assertEqual(texture, (game / 'models/heathen_axe/skin.tga').read_bytes())
            self.assertEqual(sword, (game / static_model.SLOT / 'model.md2').read_bytes())
            self.assertNotEqual(sword, data)
            header = struct.unpack_from('<17I', data)
            self.assertEqual(header[-1], len(data))
            self.assertEqual(header[8], 48)
            self.assertEqual(header[10], 1)
            self.assertEqual(data[68:132].rstrip(b'\0'), b'models/heathen_axe/skin.tga')
            self.assertEqual(struct.unpack_from('<2H', texture, 12), (128, 128))
            transform = struct.unpack_from('<6f', data, header[14])
            vertices = [struct.unpack_from('<4B', data, header[14] + 40 + i * 4)
                        for i in range(header[6])]
            bounds = [max(v[i] * transform[i] + transform[i + 3] for v in vertices)
                      - min(v[i] * transform[i] + transform[i + 3] for v in vertices) for i in range(3)]
            self.assertAlmostEqual(bounds[0], 13, places=3)
            self.assertAlmostEqual(bounds[2], 35, places=3)
            self.assertTrue(all(v[3] < 162 for v in vertices))
            stage = (ROOT / 'tools/stage_runtime.py').read_text()
            self.assertIn('generate_starter_axe(game)', stage)
            self.assertLess(stage.index('generate_starter_axe(game)'), stage.index('if sword:'))

    def test_menu_authority_transient_save_policy_and_neutral_starter_scope(self):
        self.assertIn('cmd swordselect axe', (ROOT / 'mygame/q2pro.menu').read_text())
        command = extract_function((ROOT / 'src/game/g_cmds.c').read_text(), 'static void Cmd_SwordSelect_f(')
        self.assertIn('SWORD_EQUIP_AXE', command)
        self.assertNotIn('atoi', command)
        fields = (ROOT / 'src/game/g_save.c').read_text().split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        for transient in ('melee_attack', 'weapon_selection', 'sword_selection'):
            self.assertNotIn(transient, fields)
        equip = (ROOT / 'src/game/g_sword_equip.c').read_text()
        self.assertNotIn('class_id', extract_function(equip, 'void G_SelectSword('))  # Starters remain neutral; shield cosmetic is Warrior-only.
        self.assertIn('G_MeleeWeapon(ent->client->melee_attack.weapon_selection)', (ROOT / 'src/game/g_sword_guard.c').read_text())


if __name__ == '__main__':
    unittest.main()
