"""Actual server-side Rogue evade timing; no probabilistic or client hit claims."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
import test_sentinel
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class RogueEvadeTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    def run_guard(self, main):
        source = test_sentinel.sentinel_harness().split('int main(void)')[0]
        self.compile_run(source + main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_edges_window_cooldown_release_and_independent_players(self):
        self.run_guard(r'''
int main(void) {
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 edict_t *p=&edicts[1];vec3_t incoming={0,0,0};
 G_UpdateClassDefense(p);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_EVADE_READY);
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(p);
 assert(G_RogueEvading(p) && !G_RogueEvading(&edicts[2]));
 assert(!clients[0].sword_guard.held && G_CheckSwordGuard(p,incoming)==SWORD_DEFENSE_NONE);
 G_UpdateClassDefense(p);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_EVADE_ACTIVE);
 assert(clients[0].ps.stats[STAT_HEATHEN_EVADE_WAIT]==3);
 clients[0].oldbuttons=BUTTON_USE;clients[0].buttons=0;G_RecordSwordGuard(p);
 assert(G_RogueEvading(p)); // Releasing does not cancel; no held block required.
 level.framenum=102;assert(G_RogueEvading(p));
 level.framenum=103;assert(!G_RogueEvading(p));
 G_UpdateClassDefense(p);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_EVADE_RECOVER);
 assert(clients[0].ps.stats[STAT_HEATHEN_EVADE_WAIT]==9);
 clients[0].oldbuttons=0;clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(p);
 assert(!G_RogueEvading(p) && clients[0].sword_guard.evade_ready_frame==112);
 level.framenum=112;clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(p);
 assert(!G_RogueEvading(p)); // Holding beyond recovery never auto-repeats.
 G_UpdateClassDefense(p);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_EVADE_READY);
 clients[0].oldbuttons=0;G_RecordSwordGuard(p);assert(G_RogueEvading(p));
 level.framenum=111;assert(!G_RogueEvading(p)); // Not before its recorded start.
 level.framenum=112;G_ClearSwordGuard(p);
 assert(!G_RogueEvading(p) && clients[0].sword_guard.evade_ready_frame==124);
 G_RecordSwordGuard(p);assert(!G_RogueEvading(p)); // Equipment clear preserves cooldown.
 clients[1].pers.character.class_id=2;clients[1].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[2]);
 assert(G_RogueEvading(&edicts[2]) && !G_RogueEvading(p));
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_invalid_states_disable_window_and_no_guard_fallback_or_attack_cancel_exploit(self):
        self.run_guard(r'''
int main(void) {
 vec3_t dir={-1,0,0},incoming={120,0,0};
 for(int mode=0;mode<18;mode++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  edict_t *p=&edicts[1];clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(p);
  assert(G_RogueEvading(p));
  switch(mode) {
   case 0: progression.value=0;break;
   case 1: evade.value=0;break;
   case 2: equipment.value=0;break;
   case 3: melee.value=1;break;
   case 4: p->inuse=false;break;
   case 5: p->health=0;break;
   case 6: p->deadflag=DEAD_DEAD;break;
   case 7: clients[0].pers.connected=false;break;
   case 8: clients[0].resp.spectator=true;break;
   case 9: clients[0].ps.pmove.pm_type=PM_SPECTATOR;break;
   case 10: level.intermission_framenum=1;break;
   case 11: p->s.event=EV_PLAYER_TELEPORT;break;
   case 12: p->s.event=EV_OTHER_TELEPORT;break;
   case 13: clients[0].ps.pmove.pm_flags=PMF_TIME_TELEPORT;break;
   case 14: p->s.origin[1]=NAN;break;
   case 15: clients[0].v_angle[2]=INFINITY;break;
   case 16: clients[0].sword_selection=SWORD_EQUIP_UNARMED;break;
   case 17: clients[0].pers.character.class_id=1;break;
  }
  assert(!G_RogueEvading(p));G_UpdateClassDefense(p);
  assert(!clients[0].ps.stats[STAT_HEATHEN_EVADE] && !clients[0].sword_guard.evade_until);
 }
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 edict_t *p=&edicts[1];clients[0].melee_attack.active=true;
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(p);assert(!G_RogueEvading(p));
 clients[0].melee_attack.active=false;clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(p);
 assert(!G_RogueEvading(p)); // Failed activation during recovery is not buffered.
 clients[0].oldbuttons=0;G_RecordSwordGuard(p);assert(G_RogueEvading(p));
 assert(!G_StartMeleeTest(p,dir)); // Holding secondary still excludes attacking.
 clients[0].buttons=0;assert(!G_StartMeleeTest(p,dir)); // Can't attack during the physical roll.
 level.framenum+=6;G_UpdateClassDefense(p);
 assert(G_StartMeleeTest(p,dir));assert(!G_RogueEvading(p));
 G_CancelMeleeTest(p);clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(p);
 assert(!G_RogueEvading(p)); // Attack cancellation cannot refresh the cooldown.
 level.framenum=103;assert(G_CheckSwordGuard(p,incoming)==SWORD_DEFENSE_NONE);
 // Feature off retains the accepted prototype guard, including for Mage.
 evade.value=0;G_RecordSwordGuard(p);assert(G_CheckSwordGuard(p,incoming)==SWORD_DEFENSE_PARRY);
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=1;
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
 assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_PARRY);
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=3;
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
 assert(G_CheckSwordGuard(&edicts[1],incoming)==SWORD_DEFENSE_PARRY);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_sentinel_contacts_timing_rear_multitarget_and_no_stagger(self):
        self.run_guard(r'''
int main(void) {
 for(int age=0;age<=3;age++) {
  reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
  edict_t *a=spawn(),*b=spawn();ticks(15);
  // Impact is frame 116. Start at 116-age, then let both committed attacks land.
  level.framenum=116-age;clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
  level.framenum=116;G_UpdateSentinels();
  assert(player_damage==(age<3?0:2) && edicts[1].health==(age<3?100:80));
  assert(a->sentinel.phase==SENTINEL_RECOVER && b->sentinel.phase==SENTINEL_RECOVER);
  assert(!a->s.effects && !b->s.effects); // Evading never grants a Warrior parry stagger.
  assert(strstr(screen,age<3?"EVADE":"SENTINEL HIT"));
 }
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 edict_t *e=spawn();ticks(15);clients[0].v_angle[YAW]=0; // Sentinel behind the player.
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);ticks(1);
 assert(!player_damage && e->sentinel.phase==SENTINEL_RECOVER);
 // World occlusion is tested first; no fake evade success on a wall miss.
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 e=spawn();ticks(15);clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);hit_wall=true;
 ticks(1);assert(!player_damage && !strstr(screen,"EVADE"));
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_real_damage_is_avoided_only_at_sentinel_contact_not_global_invulnerability(self):
        def compile_evade(source, client=False):
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 reset();progression.value=evade.value=1;clients[0].pers.character.class_id=2;
 edicts[1].pain=player_pain;edict_t *e=spawn();ticks(15);
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);ticks(1);
 assert(edicts[1].health==100 && !clients[0].damage_blood && !pains);
 assert(e->sentinel.phase==SENTINEL_RECOVER && G_RogueEvading(&edicts[1]));
 // It is not a godmode flag: the ordinary damage pipeline still handles hazards.
 vec3_t dir={0,0,0};
 T_Damage(&edicts[1],edicts,edicts,dir,edicts[1].s.origin,dir,10,0,0,MOD_FALLING);
 assert(edicts[1].health==90 && clients[0].damage_blood==10 && pains==1);
 return 0;
}
'''
            self.compile_run(source)
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compile_evade
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    def test_lifecycle_save_compatibility_host_authority_and_no_prediction_changes(self):
        guard = (ROOT / 'src/game/g_sword_guard.c').read_text()
        guard = guard.replace(extract_function(guard, 'static void SwordGuard_Bash(edict_t *ent)\n{'), '')
        for forbidden in ('rand(', 'random(', 's.origin[0] =', 'PMF_NO_PREDICTION',
                          'gi.cvar_set', 'gi.trace(', 'T_Damage(', 'ucmd->', 'FL_GODMODE'):
            self.assertNotIn(forbidden, guard)
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_rogueevade", "0", 0)', main)
        flow = extract_function(main, 'static void ClientEndServerFrames(')
        self.assertLess(flow.index('G_UpdateSwordEquipment(ent);'), flow.index('G_UpdateClassDefense(ent);'))
        self.assertLess(flow.index('G_UpdateClassDefense(ent);'), flow.index('G_UpdateSentinels();'))
        save = (ROOT / 'src/game/g_save.c').read_text()
        fields = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('sword_guard', fields)
        self.assertIn('#define SAVE_CHARACTER  9', save)
        self.assertIn('#define SAVE_CHARACTER  0x101', save)
        for filename in ('g_spawn.c', 'g_save.c'):
            text = (ROOT / 'src/game' / filename).read_text()
            self.assertIn('memset(&game.clients[i].sword_guard, 0,', text)
            self.assertIn('ps.stats[STAT_HEATHEN_EVADE] = 0;', text)
        equip = (ROOT / 'src/game/g_sword_equip.c').read_text()
        self.assertIn('G_ClearSwordGuard(ent);', extract_function(equip, 'void G_ClearSwordEquipment('))
        client = (ROOT / 'src/game/p_client.c').read_text()
        self.assertIn('G_ClearSwordEquipment(ent);', extract_function(client, 'void ClientDisconnect('))
        self.assertIn('memset(client, 0, sizeof(*client));', extract_function(client, 'void PutClientInServer(edict_t *ent)\n'))
        self.assertIn('g_rogueevade', (ROOT / 'game.fgd').read_text())
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set g_rogueevade 1' in path.read_text(), path.name == 'heathen-test.cfg')
        self.assertNotIn('set g_rogueevade', (ROOT / 'mygame/q2pro.menu').read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_status_strip_uses_acknowledged_class_and_defense_only(self):
        def compile_hud(source, client=False):
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 r_config.width=640;r_config.height=480;cl.frame.valid=true;
 static bsp_t bsp;cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;
 cl.frame.ps.stats[STAT_HEALTH]=100;
 cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+2;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_EVADE_READY;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[0],"RMB ROLL") && strstr(drawn[1],"ROLL READY"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_EVADE_ACTIVE;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE_WAIT]=3;
 SCR_DrawSwordStatus();assert(strstr(drawn[1],"ACTIVE | 0.3s"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_EVADE_RECOVER;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE_WAIT]=11;
 SCR_DrawSwordStatus();assert(strstr(drawn[1],"RECOVERY | 1.1s"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_EVADE_WAIT]=32000;
 SCR_DrawSwordStatus();assert(strstr(drawn[1],"RECOVERY | 1.2s"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+1;
 SCR_DrawSwordStatus();assert(strstr(drawn[0],"RMB GUARD") && strstr(drawn[1],"PARRY"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+2;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE]=0;
 SCR_DrawSwordStatus();assert(strstr(drawn[0],"RMB GUARD") && strstr(drawn[1],"PARRY"));
 strings=0;cl.frame.ps.stats[STAT_SPECTATOR]=1;SCR_DrawSwordStatus();assert(!strings);
 return 0;
}
'''
            self.compile_run(source, client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compile_hud
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()


if __name__ == '__main__':
    unittest.main()
