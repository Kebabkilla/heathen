"""Predicted sword commitment, post-contact defense cancel and launcher defaults."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
import test_sentinel
import test_sword_equipment
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class AttackCommitmentTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_defense_cancel_phase_boundaries_and_no_early_walk_or_attack(self):
        source = test_sentinel.sentinel_harness().split('int main(void)')[0]
        source += r'''
int main(void) {
 vec3_t direction={-1,0,0},incoming={0,0,0};
 for(int rogue=0;rogue<2;rogue++)for(int age=0;age<8;age++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=rogue?2:1;
  clients[0].v_angle[YAW]=180;
  assert(G_StartMeleeTest(&edicts[1],direction));
  assert(clients[0].ps.pmove.pm_type==PM_HEATHEN_ATTACK);
  assert(clients[0].ps.pmove.velocity[0]==-480 && edicts[1].velocity[0]==-60);
  for(int i=0;i<age;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  assert(clients[0].melee_attack.defense_cancelled==(age>=5));
  assert(clients[0].melee_attack.active && clients[0].ps.pmove.pm_type==(rogue && age>=5?PM_HEATHEN_ROLL:PM_HEATHEN_ATTACK));
  assert(!G_StartMeleeTest(&edicts[1],direction));
  if(rogue)assert(G_RogueEvading(&edicts[1])==(age>=5));
  else assert((G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_PARRY)==(age>=5));
  while(level.framenum<108){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
  assert(!clients[0].melee_attack.active);
  if(rogue && age>=5) {
   assert(clients[0].ps.pmove.pm_type==PM_HEATHEN_ROLL);
   level.framenum=100+age+6;G_UpdateClassDefense(&edicts[1]);
  }
  assert(clients[0].ps.pmove.pm_type==PM_NORMAL && !clients[0].ps.pmove.pm_time);
 }
 // Native teleport/waterjump/landing timers must never become a frozen flag
 // with a zero timer when combat is canceled or starting is rejected.
 for(int flag=PMF_TIME_WATERJUMP;flag<=PMF_TIME_TELEPORT;flag<<=1) {
  reset();assert(G_StartMeleeTest(&edicts[1],direction));
  clients[0].ps.pmove.pm_flags=flag;clients[0].ps.pmove.pm_time=14;
  G_CancelMeleeTest(&edicts[1]);
  assert(clients[0].ps.pmove.pm_type==PM_NORMAL && clients[0].ps.pmove.pm_time==14);
  assert(!G_StartMeleeTest(&edicts[1],direction));
 }
 // A press during contact does not queue a later cancel; require another edge.
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 assert(G_StartMeleeTest(&edicts[1],direction));
 for(int i=0;i<4;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
 level.framenum++;G_UpdateMeleeTest(&edicts[1]);clients[0].oldbuttons=BUTTON_USE;
 G_RecordSwordGuard(&edicts[1]);assert(!clients[0].melee_attack.defense_cancelled);
 clients[0].oldbuttons=0;clients[0].sword_guard.dodge_charges=0;clients[0].sword_guard.dodge_recharge_frame=1000;
 G_RecordSwordGuard(&edicts[1]);assert(!clients[0].melee_attack.defense_cancelled);
 clients[0].sword_guard.dodge_recharge_frame=0;clients[0].sword_guard.dodge_initialized=false;G_RecordSwordGuard(&edicts[1]);
 assert(clients[0].melee_attack.defense_cancelled && G_RogueEvading(&edicts[1]));
 return 0;
}
'''
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_cancel_defends_sentinel_and_keeps_contact_deduplication(self):
        source = test_sentinel.sentinel_harness().split('int main(void)')[0]
        source += r'''
int main(void) {
 for(int rogue=0;rogue<2;rogue++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=rogue?2:1;
  clients[0].v_angle[YAW]=180;edict_t *enemy=spawn();ticks(10);
  sword_contact=enemy;assert(G_StartMeleeTest(&edicts[1],(vec3_t){-1,0,0}));
  for(int i=0;i<5;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);G_UpdateSentinels();}
  assert(enemy_damage==1 && enemy->health==125);
  clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  assert(clients[0].melee_attack.defense_cancelled);
  level.framenum++;G_UpdateMeleeTest(&edicts[1]);G_UpdateSentinels();
  assert(!player_damage && edicts[1].health==100 && enemy_damage==1);
  assert(enemy->sentinel.phase==(rogue?SENTINEL_RECOVER:SENTINEL_STAGGER));
  assert(clients[0].melee_attack.active && clients[0].ps.pmove.pm_type==(rogue?PM_HEATHEN_ROLL:PM_HEATHEN_ATTACK));
 }
 return 0;
}
'''
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_shared_pmove_collision_root_gravity_and_snapshot_replay_both_abis(self):
        for variant in ('old', 'new', 'extended'):
            new = variant != 'old'
            source = '#include "' + str(ROOT / 'inc/shared/shared.h') + '"\n#include <assert.h>\n'
            source += '#include "' + str(ROOT / 'src/shared/shared.c') + '"\n'
            source += '#include "' + str(ROOT / 'src/common/pmove/common.c') + '"\n'
            source += '#include "' + str(ROOT / ('src/common/pmove/new.c' if new else 'src/common/pmove/old.c')) + '"\n'
            source += r'''
void Com_Error(error_type_t code,const char *fmt,...) { abort(); }
void Com_LPrintf(print_type_t type,const char *fmt,...) {}
static bool wall,air;
static csurface_t floor_surface;
static trace_t collide(const vec3_t start,const vec3_t mins,const vec3_t maxs,const vec3_t end) {
 trace_t t={0};t.fraction=1;t.surface=&floor_surface;VectorCopy(end,t.endpos);
 if(!air && end[2]<24 && start[2]>=24) {
  t.fraction=(start[2]-24)/(start[2]-end[2]);t.plane.normal[2]=1;t.ent=(void *)1;
 }
 if(wall && end[0]>6 && end[0]>start[0]) {
  float f=(6-start[0])/(end[0]-start[0]);
  if(f>=0 && f<t.fraction){t.fraction=f;VectorSet(t.plane.normal,-1,0,0);t.ent=(void *)1;}
 }
 if(t.fraction<1)for(int i=0;i<3;i++)t.endpos[i]=start[i]+t.fraction*(end[i]-start[i]);
 return t;
}
static trace_t trace_old(const vec3_t s,const vec3_t mi,const vec3_t ma,const vec3_t e){return collide(s,mi,ma,e);}
static trace_t trace_new(const vec3_t s,const vec3_t mi,const vec3_t ma,const vec3_t e,int mask){return collide(s,mi,ma,e);}
static int contents(const vec3_t p){return 0;}
int main(void) {
 _Static_assert(PM_NORMAL==0 && PM_SPECTATOR==1 && PM_DEAD==2 && PM_GIB==3 && PM_FREEZE==4,"Existing protocol values must not change");
 pmoveParams_t params;PmoveInit(&params);
 PM_T server={0},predicted={0},replayed={0};
 SET_EXT
 server.trace=TRACE;server.pointcontents=contents;
 server.s.pm_type=PM_HEATHEN_ATTACK;server.s.pm_time=800 >> SHIFT;
 server.s.origin[2]=24*8;server.s.velocity[0]=60*8;server.s.pm_flags=PMF_ON_GROUND;server.s.gravity=800;
 predicted=server;
 for(int i=0;i<100;i++) {
  server.cmd=(usercmd_t){.msec=8,.forwardmove=-300,.sidemove=300,.upmove=300};
  predicted.cmd=server.cmd;predicted.cmd.angles[YAW]=ANGLE2SHORT(180); // Looking away cannot reverse the step.
  CALL(&server,&params);CALL(&predicted,&params);
  assert(VectorCompare(server.s.origin,predicted.s.origin));
  assert(server.s.origin[0]>=0 && server.s.origin[0]<=12*8 && server.s.origin[1]==0 && server.s.origin[2]==24*8);
  if(i==49)replayed=server; // Authoritative snapshot + command replay.
  if(i>=50){replayed.cmd=server.cmd;CALL(&replayed,&params);assert(!memcmp(&replayed.s,&server.s,sizeof(server.s)));}
 }
 assert(server.s.pm_type==PM_NORMAL && !server.s.pm_time && server.s.origin[0]>0);
 server.cmd=(usercmd_t){.msec=16,.forwardmove=-300};CALL(&server,&params);
 assert(server.s.velocity[0]<0); // Normal walking returns only when commitment ends.
 wall=true;server=(PM_T){0};server.trace=TRACE;server.pointcontents=contents;
 server.s.pm_type=PM_HEATHEN_ATTACK;server.s.pm_time=800 >> SHIFT;
 server.s.origin[2]=24*8;server.s.velocity[0]=60*8;server.s.pm_flags=PMF_ON_GROUND;server.s.gravity=800;
 for(int i=0;i<30;i++){server.cmd=(usercmd_t){.msec=8};CALL(&server,&params);}
 assert(server.s.origin[0]<=6*8); // Swept hull, not direct teleport.
 wall=false;server.s.pm_type=PM_HEATHEN_ATTACK;server.s.pm_time=400 >> SHIFT;
 server.s.pm_flags=PMF_ON_GROUND|PMF_DUCKED;server.s.origin[2]=24*8;
 server.cmd=(usercmd_t){.msec=16};CALL(&server,&params);
 assert((server.s.pm_flags & PMF_DUCKED) && server.maxs[2]==4);
 assert(server.s.pm_time==(384 >> SHIFT));
 server.s.pm_type=PM_HEATHEN_ATTACK;server.s.pm_time=400 >> SHIFT;
 server.s.pm_flags=0;server.s.velocity[2]=-400*8;
 CALL(&server,&params);assert(server.s.pm_time==(384 >> SHIFT) && !(server.s.pm_flags & PMF_TIME_LAND));
 air=true;server.s.pm_type=PM_HEATHEN_ATTACK;server.s.pm_time=400 >> SHIFT;
 server.s.origin[2]=200*8;server.s.velocity[0]=60*8;server.s.velocity[2]=0;
 server.cmd=(usercmd_t){.msec=16,.upmove=300};CALL(&server,&params);
 assert(server.s.velocity[0]==0 && server.s.velocity[2]<0 && server.s.origin[2]<200*8);
 return 0;
}
'''
            source = source.replace('PM_T', 'pmove_new_t' if new else 'pmove_old_t')
            source = source.replace('TRACE', 'trace_new' if new else 'trace_old')
            source = source.replace('CALL', 'PmoveNew' if new else 'PmoveOld')
            source = source.replace('SET_EXT', 'PmoveEnableExt(&params);' if variant == 'extended' else '')
            source = source.replace('SHIFT', '0' if variant == 'extended' else '3')
            self.compile_run(source, client=True)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_auto_equipment_honors_explicit_choice_and_cancel_pose(self):
        def compile_defaults(source, client=False):
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 prepare();defaults_gate.value=1;G_UpdateSwordEquipment(&edicts[1]);
 assert(clients[0].sword_selection==SWORD_EQUIP_SWORD && spawns==1);
 G_UpdateSwordEquipment(&edicts[1]);assert(spawns==1);
 choose("stock");G_UpdateSwordEquipment(&edicts[1]);assert(clients[0].sword_selection==SWORD_EQUIP_STOCK);
 choose("sword");clients[0].melee_attack.active=true;clients[0].melee_attack.defense_cancelled=true;
 clients[0].sword_guard.held=true;G_UpdateSwordEquipment(&edicts[1]);
 for(int i=11;i<24;i++)if(edicts[i].inuse)assert(edicts[i].s.frame==2);
 prepare();defaults_gate.value=1;clients[0].resp.spectator=true;G_UpdateSwordEquipment(&edicts[1]);assert(!spawns);
 return 0;
}
'''
            self.compile_run(source)
        test = test_sword_equipment.SwordEquipmentTests('test_actual_selection_attachment_motion_restore_and_lifecycle')
        test.compile_run = compile_defaults
        test.test_actual_selection_attachment_motion_restore_and_lifecycle()

    def test_defaults_lifecycle_and_no_global_mod_or_protocol_layout_change(self):
        host = (ROOT / 'mygame/heathen-test.cfg').read_text()
        for setting in ('g_swordequip 1', 'g_meleetest 2', 'g_sentinels 1', 'g_progression 1',
                        'g_rogueevade 1', 'g_combatdefaults 1', 'g_posebroadcast 1', 'g_meleetestalternate 1'):
            self.assertIn('set ' + setting, host)
        client = (ROOT / 'mygame/heathen-client-test.cfg').read_text()
        for setting in ('cl_predict 1', 'cl_bodyturnpreview 1', 'cl_splitbodypreview 1', 'cl_legmotionpreview 1'):
            self.assertIn('set ' + setting, client)
        self.assertNotIn('sentinel start', host)
        active = extract_function((ROOT / 'src/client/entities.c').read_text(), 'static void set_active_state(')
        for guard in ('!cls.demo.playback', 'cl.gamedir, "mygame"', 'cl_heathen_defaults', 'HEATHEN_CLASS_BASE'):
            self.assertIn(guard, active)
        self.assertIn('CL_ClientCommand("posecap 1")', active)
        server = (ROOT / 'src/server/entities.c').read_text()
        self.assertEqual(server.count('PM_LiveMovement(frame->ps.pmove.pm_type)'), 2)
        optimized = extract_function((ROOT / 'src/client/entities.c').read_text(), 'static inline bool entity_is_optimized(')
        self.assertIn('PM_LiveMovement(cl.frame.ps.pmove.pm_type)', optimized)
        save = (ROOT / 'src/game/g_save.c').read_text()
        fields = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('defense_cancelled', fields)
        self.assertNotIn('sword_initialized', fields)
        self.assertIn('#define SAVE_CHARACTER  9', save)
        self.assertIn('#define SAVE_CHARACTER  0x101', save)
        self.assertIn('pm_type == PM_HEATHEN_ATTACK', extract_function(save, 'void ReadLevel('))
        movement = (ROOT / 'src/common/pmove/template.c').read_text()
        self.assertIn('PM_StepSlideMove();', movement.split('if (pm->s.pm_type == PM_HEATHEN_ATTACK) {')[-1])


if __name__ == '__main__':
    unittest.main()
