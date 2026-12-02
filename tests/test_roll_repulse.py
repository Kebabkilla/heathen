"""Directional predicted Rogue roll and bounded single-target Mage repulsion."""
from pathlib import Path
import shutil
import unittest

import test_attack_commitment
import test_camera_aim
import test_sentinel
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


def combat_prefix():
    return test_sentinel.sentinel_harness().split('int main(void)')[0]


def spell_prefix():
    source = combat_prefix()
    trace = extract_function(source, 'static trace_t q_gameabi trace_mock(')
    return source.replace(trace, r'''
static bool spell_occluded,spell_no_floor,spell_steep,spell_player_floor,spell_solid;
static float spell_path_fraction=1;
static trace_t q_gameabi trace_mock(const vec3_t start,const vec3_t mins,const vec3_t maxs,
                                   const vec3_t end,edict_t *ignore,int mask) {
 trace_t t={0};t.fraction=1;VectorCopy(end,t.endpos);queries++;
 if(mins && mins[0]==-2 && ignore->client){assert(mask==MASK_SHOT);return t;}
 if(!mins) {
  assert(ignore->client && mask==MASK_SHOT);
  for(int i=11;i<32;i++)if(edicts[i].inuse && fabsf(edicts[i].s.origin[0]-end[0])<.01f &&
       fabsf(edicts[i].s.origin[1]-end[1])<.01f){t.ent=spell_occluded?edicts:&edicts[i];t.fraction=.8f;break;}
 } else {
  assert(ignore>=edicts+11 && mask==MASK_PLAYERSOLID);
  if(end[2]<start[2]) {
   t.fraction=spell_no_floor?1:.5f;t.ent=spell_player_floor?&edicts[2]:edicts;
   t.plane.normal[2]=spell_steep?.3f:1;VectorCopy(start,t.endpos);
  } else {
   t.startsolid=spell_solid;t.fraction=spell_path_fraction;
   for(int i=0;i<3;i++)t.endpos[i]=start[i]+t.fraction*(end[i]-start[i]);
  }
 }
 return t;
}
''')


class RollRepulseTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_all_roll_directions_default_diagonal_speed_and_ground_rules(self):
        self.compile_run(combat_prefix() + r'''
int main(void) {
 for(int yaw=0;yaw<=90;yaw+=90)for(int f=-1;f<=1;f++)for(int s=-1;s<=1;s++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  sword_guard_t *g=&clients[0].sword_guard;g->input_forward=f*300;g->input_side=s*300;
  clients[0].v_angle[YAW]=yaw;clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  assert(G_RogueRolling(&edicts[1]) && G_RogueEvading(&edicts[1]));
  assert(clients[0].ps.pmove.pm_type==PM_HEATHEN_ROLL && clients[0].ps.pmove.pm_time==75);
  assert(fabsf(hypotf(edicts[1].velocity[0],edicts[1].velocity[1])-240)<.01f);
  float forward=f?f:(!s?-1:0),side=s;
  float a=DEG2RAD(yaw),x=cosf(a)*forward+sinf(a)*side,y=sinf(a)*forward-cosf(a)*side;
  float length=hypotf(x,y);
  assert(fabsf(edicts[1].velocity[0]-240*x/length)<.01f && fabsf(edicts[1].velocity[1]-240*y/length)<.01f);
  clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(g->roll_until==106);
  level.framenum=103;assert(!G_RogueEvading(&edicts[1]) && G_RogueRolling(&edicts[1]));
  assert(!G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
  level.framenum=106;G_UpdateClassDefense(&edicts[1]);
  assert(!G_RogueRolling(&edicts[1]) && clients[0].ps.pmove.pm_type==PM_NORMAL && edicts[1].velocity[0]==0);
  assert(g->evade_ready_frame==112);
 }
 for(int flag=PMF_TIME_WATERJUMP;flag<=PMF_TIME_TELEPORT;flag<<=1) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  clients[0].ps.pmove.pm_flags=flag;clients[0].ps.pmove.pm_time=14;
  G_UpdateClassDefense(&edicts[1]);
  assert(!G_RogueRolling(&edicts[1]) && !G_RogueEvading(&edicts[1]));
  assert(clients[0].ps.pmove.pm_type==PM_NORMAL && clients[0].ps.pmove.pm_time==14);
  assert(clients[0].sword_guard.evade_ready_frame==112);
 }
 for(int reason=0;reason<5;reason++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  if(reason==0)edicts[1].groundentity=NULL;
  if(reason==1)edicts[1].waterlevel=2;
  if(reason>=2)clients[0].ps.pmove.pm_flags=PMF_TIME_WATERJUMP << (reason-2);
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(!G_RogueRolling(&edicts[1]) && !G_RogueEvading(&edicts[1]));
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_roll_pmove_snapshot_replay_wall_stop_and_no_air_lunge_all_abis(self):
        def compile_roll(source, client=False):
            new = '/pmove/new.c' in source
            extended = 'PmoveEnableExt(&params);' in source
            prefix = source[:source.index('int main(void)')]
            main = r'''
int main(void) {
 pmoveParams_t params;PmoveInit(&params);SET_EXT
 PM_T p={0},predicted={0},replay={0};p.trace=TRACE;p.pointcontents=contents;
 p.s.pm_type=PM_HEATHEN_ROLL;p.s.pm_time=600 >> SHIFT;p.s.origin[2]=24*8;
 p.s.velocity[0]=-240*8;p.s.pm_flags=PMF_ON_GROUND;p.s.gravity=800;predicted=p;
 for(int i=0;i<75;i++) {
  p.cmd=(usercmd_t){.msec=8,.forwardmove=300,.sidemove=300,.upmove=300};
  predicted.cmd=p.cmd;predicted.cmd.angles[YAW]=ANGLE2SHORT(90);
  CALL(&p,&params);CALL(&predicted,&params);
  assert(VectorCompare(p.s.origin,predicted.s.origin) && p.s.origin[0]<=0 && p.s.origin[1]==0 && p.s.origin[2]==24*8);
  if(i==24)replay=p;
  if(i>=25){replay.cmd=p.cmd;CALL(&replay,&params);assert(!memcmp(&p.s,&replay.s,sizeof(p.s)));}
 }
 assert(p.s.pm_type==PM_NORMAL && !p.s.pm_time && p.s.velocity[0]==0);
 assert(p.s.origin[0]<-100*8 && p.s.origin[0]>=-145*8);
 wall=true;p.s.pm_type=PM_HEATHEN_ROLL;p.s.pm_time=600 >> SHIFT;p.s.origin[0]=0;p.s.velocity[0]=240*8;
 for(int i=0;i<75;i++){p.cmd=(usercmd_t){.msec=8};CALL(&p,&params);assert(p.s.origin[0]<=6*8);}
 assert(p.s.pm_type==PM_NORMAL && p.s.velocity[0]==0);
 wall=false;air=true;p.s.pm_type=PM_HEATHEN_ROLL;p.s.pm_time=600 >> SHIFT;
 p.s.origin[2]=200*8;p.s.velocity[0]=240*8;p.s.velocity[2]=0;
 p.cmd=(usercmd_t){.msec=16};CALL(&p,&params);assert(!p.s.velocity[0] && p.s.velocity[2]<0);
 return 0;
}
'''
            main = main.replace('PM_T', 'pmove_new_t' if new else 'pmove_old_t')
            main = main.replace('TRACE', 'trace_new' if new else 'trace_old')
            main = main.replace('CALL', 'PmoveNew' if new else 'PmoveOld')
            main = main.replace('SET_EXT', 'PmoveEnableExt(&params);' if extended else '')
            main = main.replace('SHIFT', '0' if extended else '3')
            self.compile_run(prefix + main, client=True)
        test = test_attack_commitment.AttackCommitmentTests('test_actual_shared_pmove_collision_root_gravity_and_snapshot_replay_both_abis')
        test.compile_run = compile_roll
        test.test_actual_shared_pmove_collision_root_gravity_and_snapshot_replay_both_abis()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_tumble_pose_and_render_remap_leave_camera_and_collision_unchanged(self):
        source = '#include "' + str(ROOT / 'src/client/client.h') + '"\n#include <assert.h>\nclient_state_t cl;\n'
        source += extract_function((ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors(')
        source += extract_function((ROOT / 'src/client/entities.c').read_text(), 'static bool CL_ApplyRogueRoll(')
        source += r'''
int main(void) {
 strcpy(cl.gamedir,"mygame");cl.frame.ps.pmove.origin[0]=123;
 for(int aim=0;aim<360;aim+=45)for(int travel=0;travel<360;travel+=45)for(int phase=0;phase<6;phase++) {
  entity_t e={0};centity_state_t state={0};state.modelindex=MODELINDEX_PLAYER;state.frame=HEATHEN_ROLL_FRAME+phase;
  state.angles[YAW]=aim;state.angles[ROLL]=travel;e.origin[2]=e.oldorigin[2]=24;
  assert(CL_ApplyRogueRoll(&e,&state) && e.frame==135 && e.oldframe==135);
  assert(cl.frame.ps.pmove.origin[0]==123);
  for(int j=0;j<3;j++)assert(isfinite(e.angles[j]) && fabsf(e.origin[j]-e.oldorigin[j])<.01f);
  vec3_t forward,right,up;AngleVectors(e.angles,forward,right,up);
  // Pivot is the crouched center at local z=-10, fixed in world space.
  assert(fabsf(e.origin[0]-10*up[0])<.01f && fabsf(e.origin[1]-10*up[1])<.01f);
  assert(fabsf(e.origin[2]-10*up[2]-14)<.01f);
 }
 entity_t e={0};centity_state_t state={0};state.modelindex=MODELINDEX_PLAYER;state.frame=0;
 assert(!CL_ApplyRogueRoll(&e,&state));state.frame=HEATHEN_ROLL_FRAME;
 strcpy(cl.gamedir,"othermod");assert(!CL_ApplyRogueRoll(&e,&state));
 return 0;
}
'''
        self.compile_run(source, client=True)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_mage_target_cone_range_visibility_and_no_friendly_or_damage(self):
        self.compile_run(spell_prefix() + r'''
int main(void) {
 for(int reason=0;reason<7;reason++) {
  reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
  edict_t *e=spawn();VectorSet(e->s.origin,100,0,0);VectorCopy(e->s.origin,e->sentinel.home);
  e->sentinel.phase=SENTINEL_WINDUP;e->enemy=&edicts[1];
  spell_occluded=reason==1;spell_no_floor=spell_steep=spell_player_floor=spell_solid=false;spell_path_fraction=1;
  if(reason==2)e->s.origin[0]=10; // Behind the Mage at x=60.
  if(reason==3)e->s.origin[0]=200; // Beyond 112 units.
  if(reason==4)e->s.origin[2]=60;
  if(reason==5)e->classname="misc_heathen_dummy";
  if(reason==6)clients[0].pers.character.class_id=1;
  float before=e->s.origin[0];bool result=G_RepelSentinel(&edicts[1]);
  assert(result==(reason==0) && !player_damage && !enemy_damage && e->health==150 && edicts[2].s.origin[0]==200);
  if(result)assert(e->s.origin[0]==164 && e->sentinel.phase==SENTINEL_RECOVER && !e->enemy && !e->s.effects);
  else assert(e->s.origin[0]==before);
 }
 // Nearest visible sentinel only; not the closer player/dummy.
 reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
 spell_occluded=false;edict_t *a=spawn(),*b=spawn();VectorSet(a->s.origin,100,0,0);VectorSet(b->s.origin,130,0,0);
 VectorCopy(a->s.origin,a->sentinel.home);VectorCopy(b->s.origin,b->sentinel.home);
 assert(G_RepelSentinel(&edicts[1]) && a->s.origin[0]==164 && b->s.origin[0]==130);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_mage_push_collision_safe_floor_leash_and_cooldown(self):
        self.compile_run(spell_prefix() + r'''
int main(void) {
 for(int reason=0;reason<7;reason++) {
  reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
  edict_t *e=spawn();VectorSet(e->s.origin,100,0,0);VectorCopy(e->s.origin,e->sentinel.home);
  e->sentinel.phase=SENTINEL_WINDUP;
  spell_occluded=false;spell_no_floor=reason==0;spell_steep=reason==1;spell_player_floor=reason==2;
  spell_solid=reason==3;spell_path_fraction=reason==4?0:reason==6?.5f:1;
  if(reason==5)e->sentinel.home[0]=-700;
  bool result=G_RepelSentinel(&edicts[1]);assert(result==(reason==6));
  assert(e->s.origin[0]==(reason==6?132:100) && !enemy_damage && e->health==150);
 }
 reset();spell_occluded=spell_no_floor=spell_steep=spell_player_floor=spell_solid=false;spell_path_fraction=1;
 progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
 edict_t *e=spawn();VectorSet(e->s.origin,100,0,0);VectorCopy(e->s.origin,e->sentinel.home);
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(e->s.origin[0]==164 && clients[0].sword_guard.repulse_ready_frame==120);
 assert(G_CheckSwordGuard(&edicts[1],(vec3_t){120,0,0})==SWORD_DEFENSE_NONE);
 G_UpdateClassDefense(&edicts[1]);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_REPULSE_WAIT);
 clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(e->s.origin[0]==164);
 G_ClearSwordGuard(&edicts[1]);clients[0].oldbuttons=0;G_RecordSwordGuard(&edicts[1]);assert(e->s.origin[0]==164);
 level.framenum=120;clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(e->s.origin[0]==164);
 G_UpdateClassDefense(&edicts[1]);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_REPULSE_READY);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_warrior_hud_update_does_not_clear_parry_and_mage_recovery_cancel(self):
        self.compile_run(spell_prefix() + r'''
int main(void) {
 reset();clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);G_UpdateClassDefense(&edicts[1]);
 assert(G_CheckSwordGuard(&edicts[1],(vec3_t){120,0,0})==SWORD_DEFENSE_PARRY);
 for(int age=0;age<8;age++) {
  reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
  spell_occluded=spell_no_floor=spell_steep=spell_player_floor=spell_solid=false;spell_path_fraction=1;
  edict_t *e=spawn();VectorSet(e->s.origin,100,0,0);VectorCopy(e->s.origin,e->sentinel.home);
  assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
  for(int i=0;i<age;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  assert(clients[0].melee_attack.defense_cancelled==(age>=5));
  assert(e->s.origin[0]==(age>=5?164:100));
  assert(clients[0].ps.pmove.pm_type==PM_HEATHEN_ATTACK); // No Mage movement escape.
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_mage_hud_and_failed_cast_do_not_grant_global_defense(self):
        def compile_hud(source, client=False):
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 r_config.width=640;r_config.height=480;cl.frame.valid=true;static bsp_t bsp;cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;cl.frame.ps.stats[STAT_HEALTH]=100;
 cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+3;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_REPULSE_READY;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[0],"RMB REPULSE") && strstr(drawn[1],"REPULSE READY"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_REPULSE_WAIT;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE_WAIT]=20;SCR_DrawSwordStatus();assert(strstr(drawn[1],"2.0s"));
 return 0;
}
'''
            self.compile_run(source, client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compile_hud
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()

        def compile_damage(source, client=False):
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
 clients[0].sword_guard.repulse_ready_frame=1000;edicts[1].pain=player_pain;
 edict_t *e=spawn();ticks(15);clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);ticks(1);
 assert(edicts[1].health==90 && clients[0].damage_blood==10 && pains==1 && e->sentinel.phase==SENTINEL_RECOVER);
 return 0;
}
'''
            self.compile_run(source)
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compile_damage
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    def test_lifecycle_defaults_and_roll_render_routing(self):
        host = (ROOT / 'mygame/heathen-test.cfg').read_text()
        self.assertIn('set g_magerepulse 1', host)
        fields = (ROOT / 'src/game/g_save.c').read_text().split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        for name in ('roll_until', 'repulse_ready_frame', 'sword_guard'):
            self.assertNotIn(name, fields)
        for filename in ('g_save.c', 'g_spawn.c'):
            text = (ROOT / 'src/game' / filename).read_text()
            self.assertIn('pm_type == PM_HEATHEN_ROLL', text)
            self.assertIn('sword_guard, 0,', text)
        client = (ROOT / 'src/game/p_client.c').read_text()
        self.assertIn('input_forward = ucmd->forwardmove', client)
        self.assertIn('input_side = ucmd->sidemove', client)
        render = (ROOT / 'src/client/entities.c').read_text()
        self.assertIn('rolling_body || (!CL_AddSplitBodyPreview', render)
        sword = extract_function(render, 'static int CL_SetupHeldSword(')
        self.assertIn('PlayerRollFrame(owner->current.frame)', sword)
        self.assertIn('G_RogueRolling(ent)', (ROOT / 'src/game/p_view.c').read_text())


if __name__ == '__main__':
    unittest.main()
