"""Free skill gameplay trials, not permanent purchases or a finalized tree."""
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

import test_camera_aim
import test_character
import test_sentinel
import test_sword_equipment
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import static_model


def combat():
    return test_sentinel.sentinel_harness().split('int main(void)')[0]


def bash_source(source):
    source = source.split('int main(void)')[0]
    trace = extract_function(source, 'static trace_t q_gameabi trace_mock(')
    addition = '''
    if (ignore->client && !mins && mask==MASK_SHOT) {
        t.ent=hit_wall?edicts:sword_contact;t.fraction=t.ent?.5f:1;
        return t;
    }
'''
    source = source.replace(trace, trace.replace('queries++;', addition + 'queries++;', 1))
    source = source.replace('attacker->client && damage == 25', 'attacker->client && (damage == 25 || damage == 10)')
    return source + r'''
static edict_t *prepare_bash(void) {
 reset();progression.value=1;clients[0].pers.character.class_id=1;clients[0].skill_trial.defender=2;
 clients[0].v_angle[YAW]=180;clients[0].buttons=BUTTON_USE;
 edict_t *e=spawn();sword_contact=e;e->enemy=&edicts[1];e->sentinel.direction[0]=1;
 G_RecordSwordGuard(&edicts[1]);Sentinel_Strike(e);
 assert(e->sentinel.phase==SENTINEL_STAGGER && clients[0].sword_guard.bash_window_until==106);
 assert(edicts[1].health==100);
 return e;
}
static void bash_ticks(int n) {
 while(n--){level.framenum++;G_UpdateClassDefense(&edicts[1]);}
}
'''


class SkillTrialTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_charge_tiers_iframe_boundaries_locked_and_independent_players(self):
        self.compile_run(combat() + r'''
int main(void) {
 for(int tier=0;tier<=3;tier++)for(int age=0;age<=6;age++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  clients[0].skill_trial.acrobatics=tier;clients[0].buttons=BUTTON_USE;
  G_RecordSwordGuard(&edicts[1]);
  assert(G_RogueRolling(&edicts[1])==(tier>0));
  assert(clients[0].sword_guard.dodge_charges==(tier?tier-1:0));
  assert(!clients[1].sword_guard.dodge_initialized);
  level.framenum=100+age;G_UpdateClassDefense(&edicts[1]);
  assert(G_RogueEvading(&edicts[1])==(tier>0 && age<tier+2));
  edict_t *e=spawn();e->enemy=&edicts[1];e->sentinel.direction[0]=1;
  Sentinel_Strike(e);assert(edicts[1].health==(tier>0 && age<tier+2?100:90));
  if(!tier)assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_EVADE_LOCKED);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_sequential_charge_refill_no_overlap_no_equipment_reset(self):
        self.compile_run(combat() + r'''
int main(void) {
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 clients[0].skill_trial.acrobatics=3;clients[0].buttons=BUTTON_USE;
 G_RecordSwordGuard(&edicts[1]);sword_guard_t *g=&clients[0].sword_guard;
 assert(g->dodge_charges==2 && g->dodge_recharge_frame==112 && g->evade_ready_frame==112);
 level.framenum=105;clients[0].oldbuttons=0;G_RecordSwordGuard(&edicts[1]);
 assert(g->dodge_charges==2 && g->roll_until==106); // No overlapping roll.
 level.framenum=106;G_UpdateClassDefense(&edicts[1]);
 G_RecordSwordGuard(&edicts[1]);assert(g->dodge_charges==1 && g->dodge_recharge_frame==112 && g->evade_ready_frame==124);
 G_ClearSwordGuard(&edicts[1]);assert(g->dodge_charges==1 && g->dodge_recharge_frame==112);
 level.framenum=112;G_UpdateClassDefense(&edicts[1]);
 assert(g->dodge_charges==2 && g->dodge_recharge_frame==124);
 G_RecordSwordGuard(&edicts[1]);assert(g->dodge_charges==1 && g->dodge_recharge_frame==124 && g->evade_ready_frame==136);
 level.framenum=123;G_UpdateClassDefense(&edicts[1]);assert(g->dodge_charges==1);
 level.framenum=124;G_UpdateClassDefense(&edicts[1]);assert(g->dodge_charges==2 && g->dodge_recharge_frame==136);
 level.framenum=136;G_UpdateClassDefense(&edicts[1]);assert(g->dodge_charges==3 && !g->dodge_recharge_frame && !g->evade_ready_frame);
 G_UpdateClassDefense(&edicts[1]);assert(g->dodge_charges==3);
 assert(clients[0].ps.stats[STAT_HEATHEN_SKILL_TRIAL]==HEATHEN_SKILL_TRIAL_BASE+31);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_block_only_and_parry_unlock_gate(self):
        self.compile_run(combat() + r'''
int main(void) {
 for(int tier=0;tier<3;tier++) {
  reset();progression.value=1;clients[0].pers.character.class_id=1;clients[0].skill_trial.defender=tier;
  clients[0].buttons=BUTTON_USE;clients[0].v_angle[YAW]=180;
  edict_t *e=spawn();e->enemy=&edicts[1];e->sentinel.direction[0]=1;
  G_RecordSwordGuard(&edicts[1]);Sentinel_Strike(e);
  assert(edicts[1].health==100 && e->health==150 && !enemy_damage);
  assert((e->sentinel.phase==SENTINEL_STAGGER)==(tier>0));
  assert((clients[0].sword_guard.bash_window_until>0)==(tier==2));
  G_UpdateClassDefense(&edicts[1]);
  assert(clients[0].ps.stats[STAT_HEATHEN_SKILL_TRIAL]==HEATHEN_SKILL_TRIAL_BASE+tier);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_parry_bash_hold_damage_stun_single_opportunity_and_recovery(self):
        self.compile_run(bash_source(combat()) + r'''
int main(void) {
 edict_t *e=prepare_bash();clients[0].buttons|=BUTTON_ATTACK;
 bash_ticks(2);assert(!enemy_damage);bash_ticks(1);
 assert(enemy_damage==1 && e->health==140 && edicts[1].health==100);
 assert(e->s.event==EV_HEATHEN_MELEE_HIT);
 assert(e->sentinel.phase==SENTINEL_STAGGER && e->sentinel.phase_frame==113);
 assert(!clients[0].sword_guard.bash_window_until && clients[0].sword_guard.bash_until==107);
 clients[0].buttons=0;G_RecordSwordGuard(&edicts[1]);
 assert(!clients[0].sword_guard.held);
 assert(!G_StartMeleeTest(&edicts[1],(vec3_t){-1,0,0}));
 bash_ticks(4);assert(G_StartMeleeTest(&edicts[1],(vec3_t){-1,0,0}));
 G_CancelMeleeTest(&edicts[1]);clients[0].buttons=BUTTON_ATTACK|BUTTON_USE;
 bash_ticks(15);assert(enemy_damage==1);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_bash_rejects_walls_friends_gates_invalid_state_and_expired_parry(self):
        self.compile_run(bash_source(combat()) + r'''
int main(void) {
 for(int reason=0;reason<13;reason++) {
  edict_t *e=prepare_bash();clients[0].buttons|=BUTTON_ATTACK;
  if(reason==0)hit_wall=true;
  if(reason==1)sword_contact=&edicts[2];
  if(reason==2)sword_contact=NULL;
  if(reason==3)e->classname="misc_heathen_dummy";
  if(reason==4)gate.value=0;
  if(reason==5)edicts[1].health=0;
  if(reason==6)clients[0].resp.spectator=true;
  if(reason==7)clients[0].melee_attack.active=true;
  if(reason==8)clients[0].buttons=BUTTON_ATTACK;
  if(reason==9)clients[0].skill_trial.defender=1;
  if(reason==10)level.framenum=106;
  if(reason==11)clients[0].ps.pmove.pm_flags=PMF_TIME_TELEPORT;
  if(reason==12)clients[0].pers.character.class_id=2;
  bash_ticks(3);assert(!enemy_damage && e->health==150 && edicts[2].health==100);
  assert(e->s.event!=EV_HEATHEN_MELEE_HIT);
 }
 prepare_bash();clients[0].sword_guard.bash_attack_released=false;clients[0].buttons|=BUTTON_ATTACK;
 bash_ticks(3);assert(!enemy_damage); // Pre-held attack cannot bank a bash.
 clients[0].buttons=BUTTON_USE;bash_ticks(1);
 clients[0].buttons|=BUTTON_ATTACK;bash_ticks(3);assert(!enemy_damage); // Window expired.
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_real_damage_bash_kill_uses_existing_death_path(self):
        def compiled(source, client=False):
            self.compile_run(bash_source(source) + r'''
int main(void) {
 edict_t *e=prepare_bash();e->health=10;clients[0].buttons|=BUTTON_ATTACK;
 bash_ticks(3);assert(!e->inuse && frees==1 && edicts[1].health==100);
 bash_ticks(10);assert(frees==1);
 return 0;
}
''')
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compiled
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_trial_commands_class_validation_cooldown_lock_and_no_xp_cost(self):
        self.compile_run(test_character.character_harness().split('int main(void)')[0] + r'''
int main(void) {
 reset();command("trial","bash");assert(clients[0].skill_trial.defender==2 && !clients[0].pers.character.xp);
 command("trial","parry");assert(clients[0].skill_trial.defender==1);
 command("trial","block");assert(!clients[0].skill_trial.defender);
 command("trial","dodge3");assert(!clients[0].skill_trial.acrobatics);
 command("class","rogue");command("trial","dodge3");assert(clients[0].skill_trial.acrobatics==3);
 assert(!clients[1].skill_trial.acrobatics && !clients[0].pers.character.xp);
 clients[0].sword_guard.evade_ready_frame=10;command("trial","locked");assert(clients[0].skill_trial.acrobatics==3);
 level.framenum=10;command("trial","locked");assert(!clients[0].skill_trial.acrobatics);
 clients[0].pers.character.xp=100;command("trial","dodge2");assert(clients[0].skill_trial.acrobatics==2 && clients[0].pers.character.xp==100);
 command("trial","bash");assert(!clients[0].skill_trial.defender);
 command("class","warrior");assert(clients[0].pers.character.class_id==2); // No respec bypass.
 clients[0].resp.spectator=true;command("trial","locked");assert(clients[0].skill_trial.acrobatics==2);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_shield_attachment_owner_pose_cleanup_and_exhaustion(self):
        def compiled(source, client=False):
            source = source.split('int main(void)')[0]
            source = source.replace('if(!strcmp(name,"models/heathen_sword/model.md2"))return 77;',
                                    'if(!strcmp(name,"models/heathen_shield/model.md2"))return 99;\n    if(!strcmp(name,"models/heathen_sword/model.md2"))return 77;')
            self.compile_run(source + r'''
int main(void) {
 prepare();game.maxentities=24;clients[0].pers.character.class_id=1;choose("sword");
 edict_t *shield=NULL;for(int i=11;i<24;i++)if(edicts[i].inuse && edicts[i].s.modelindex==99)shield=&edicts[i];
 assert(shield && spawns==2 && shield->activator==&edicts[1] && shield->solid==SOLID_NOT && !shield->takedamage);
 assert(shield->s.skinnum==1 && shield->s.origin[0]==3 && shield->s.origin[1]==15);
 clients[0].sword_guard.held=true;G_UpdateSwordEquipment(&edicts[1]);assert(shield->s.frame==2 && shield->s.origin[0]==15);
 clients[0].sword_guard.bash_until=level.framenum+4;G_UpdateSwordEquipment(&edicts[1]);assert(shield->s.frame==3 && shield->s.origin[0]==23);
 choose("unarmed");assert(clients[0].sword_selection==SWORD_EQUIP_SWORD); // No cancel via equipment.
 level.framenum+=4;choose("unarmed");assert(!shield->inuse && frees==2);
 prepare();game.maxentities=24;clients[0].pers.character.class_id=2;choose("sword");assert(spawns==1);
 // Keep the existing sword, exhaust every other edict: optional shield skips allocation.
 for(int i=3;i<24;i++)edicts[i].inuse=true;
 clients[0].pers.character.class_id=1;G_UpdateSwordEquipment(&edicts[1]);assert(spawns==1);
 return 0;
}
''')
        test = test_sword_equipment.SwordEquipmentTests('test_actual_selection_attachment_motion_restore_and_lifecycle')
        test.compile_run = compiled
        test.test_actual_selection_attachment_motion_restore_and_lifecycle()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_shield_client_attachment_uses_owner_upper_pose_not_child_origin(self):
        def compiled(source, client=False):
            self.compile_run(source.split('int main(void)')[0] + r'''
int main(void) {
 cl.csr.models=32;cl.csr.max_models=256;cl.frame.number=20;cl.frame.clientNum=0;cl.thirdPersonView=true;
 strcpy(cl.configstrings[42],"models/heathen_shield/model.md2");
 centity_state_t state={0};state.modelindex=10;state.number=11;state.skinnum=1;
 entity_t draw={0},pose={0};VectorSet(pose.origin,100,20,30);
 cl_entities[1].serverframe=20;cl_entities[1].current.modelindex=MODELINDEX_PLAYER;
 CL_CacheSwordOwner(&pose,1);assert(CL_SetupHeldSword(&draw,&state)==1);
 assert(draw.origin[0]==103 && draw.origin[1]==35 && draw.origin[2]==30);
 state.frame=3;VectorSet(draw.origin,9999,9999,9999);CL_SetupHeldSword(&draw,&state);
 assert(draw.origin[0]==123 && draw.origin[1]==27 && draw.oldorigin[0]==123 && !draw.frame && !draw.skinnum);
 pose.frame=135;pose.oldframe=0;pose.backlerp=.5f;CL_CacheSwordOwner(&pose,1);
 CL_SetupHeldSword(&draw,&state);assert(draw.origin[2]==25);
 cl.thirdPersonView=false;assert(CL_SetupHeldSword(&draw,&state)==-1);
 assert(cl_entities[1].current.origin[0]==0);return 0;
}
''', client=True)
        test = test_sword_equipment.SwordEquipmentTests('test_actual_primary_input_edges_and_cosmetic_prediction_attachment')
        test.compile_run = compiled
        test.test_actual_primary_input_edges_and_cosmetic_prediction_attachment()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_hud_locked_dodge_charges_and_defender_unlocks(self):
        def compiled(source, client=False):
            self.compile_run(source.split('int main(void)')[0] + r'''
int main(void) {
 r_config.width=640;r_config.height=480;cl.frame.valid=true;static bsp_t bsp;cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;cl.frame.ps.stats[STAT_HEALTH]=100;
 cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+2;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_EVADE_LOCKED;SCR_DrawSwordStatus();
 assert(strings==3 && strstr(drawn[0],"DODGE LOCKED") && strstr(drawn[1],"DODGE LOCKED"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_EVADE_READY;
 cl.frame.ps.stats[STAT_HEATHEN_SKILL_TRIAL]=HEATHEN_SKILL_TRIAL_BASE+29;SCR_DrawSwordStatus();
 assert(strstr(drawn[1],"DODGE 1/3") && strstr(drawn[1],"[TEST]"));
 for(int tier=0;tier<=2;tier++) {
  strings=0;cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+1;
  cl.frame.ps.stats[STAT_HEATHEN_SKILL_TRIAL]=HEATHEN_SKILL_TRIAL_BASE+tier;SCR_DrawSwordStatus();
  assert(strstr(drawn[1],tier==0?"BLOCK ONLY":tier==1?"PARRY UNLOCKED":"SHIELD BASH"));
 }
 return 0;
}
''', client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compiled
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_shield_passes_renderer_md2_validation(self):
        source = '#include "shared/shared.h"\n#include "format/md2.h"\n#include <assert.h>\n'
        for filename, names in (('src/refresh/gl.h', ('TESS_MAX_VERTICES', 'TESS_MAX_INDICES')),
                                ('src/refresh/images.h', ('MAX_TEXTURE_SIZE',))):
            for line in (ROOT / filename).read_text().splitlines():
                if any(line.startswith('#define ' + name + ' ') for name in names):
                    source += line + '\n'
        source += '#define ENSURE(x, e) if (!(x)) return e\n'
        source += extract_function((ROOT / 'src/refresh/models.c').read_text(), 'static const char *MOD_ValidateMD2(')
        with tempfile.TemporaryDirectory() as directory:
            static_model.generate_starter_shield(directory)
            data = (Path(directory) / 'models/heathen_shield/model.md2').read_bytes()
        source += '\nstatic const unsigned char data[]={%s};\n' % ','.join(map(str, data))
        source += 'int main(void){dmd2header_t h;memcpy(&h,data,sizeof(h));assert(!MOD_ValidateMD2(&h,sizeof(data)));return 0;}'
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_respawn_resets_free_selections_but_keeps_character(self):
        def compiled(source, client=False):
            source = source.replace('PutClientInServer(&edicts[1]);',
                                    'clients[0].skill_trial.defender=2;clients[0].skill_trial.acrobatics=3;\n'
                                    'PutClientInServer(&edicts[1]);\n'
                                    'assert(!clients[0].skill_trial.defender && !clients[0].skill_trial.acrobatics);')
            self.compile_run(source)
        test = test_character.CharacterTests('test_actual_coop_respawn_and_client_wipe_preserve_latest_progress')
        test.compile_run = compiled
        test.test_actual_coop_respawn_and_client_wipe_preserve_latest_progress()

    def test_original_shield_art_is_deterministic_and_trials_are_not_saved_purchases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('a', 'b'):
                static_model.generate_starter_shield(root / name)
            a = root / 'a/models/heathen_shield'
            b = root / 'b/models/heathen_shield'
            self.assertEqual((a / 'model.md2').read_bytes(), (b / 'model.md2').read_bytes())
            self.assertEqual((a / 'skin.tga').read_bytes(), (b / 'skin.tga').read_bytes())
            header = struct.unpack('<17I', (a / 'model.md2').read_bytes()[:68])
            self.assertEqual(header[2:4], (128, 128))
            self.assertIn(b'models/heathen_shield/skin.tga', (a / 'model.md2').read_bytes())
        save = (ROOT / 'src/game/g_save.c').read_text()
        fields = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('skill_trial', fields)
        self.assertIn('memset(&ent->client->skill_trial, 0,', save)
        self.assertIn('Skill Gameplay Test (FREE)', (ROOT / 'mygame/q2pro.menu').read_text())
        self.assertIn('generate_starter_shield(game)', (ROOT / 'tools/stage_runtime.py').read_text())


if __name__ == '__main__':
    unittest.main()
