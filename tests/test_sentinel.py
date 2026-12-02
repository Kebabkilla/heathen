"""Server-owned hostile encounter, using actual C AI and melee helpers."""
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import generate_runtime


def sentinel_harness():
    source = (ROOT / 'tests/sentinel_test.c').read_text().replace(
        '../src/game/g_local.h', str(ROOT / 'src/game/g_local.h'))
    source = source.replace('/* ANGLES */', extract_function(
        (ROOT / 'src/shared/shared.c').read_text(), 'void AngleVectors('))
    for marker, filename in (('MELEE', 'g_melee.c'), ('SENTINEL', 'g_sentinel.c'), ('GUARD', 'g_sword_guard.c')):
        source = source.replace('/* ' + marker + ' */',
                                (ROOT / 'src/game' / filename).read_text().replace('#include "g_local.h"', ''))
    return source.replace('/* COMMAND */', extract_function(
        (ROOT / 'src/game/g_cmds.c').read_text(), 'static void Cmd_Sentinel_f('))


class SentinelTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_chase_committed_windup_damage_dodges_allowlist_and_coop_cleanup(self):
        self.compile_run(sentinel_harness())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_game_damage_in_both_directions_and_free_only_enemy_death(self):
        source = sentinel_harness().split('int main(void)')[0]
        combat = (ROOT / 'src/game/g_combat.c').read_text()
        helpers = r"""
static cvar_t normal_skill={.value=1}, coop_gate={.value=1}, zero;
cvar_t *skill=&normal_skill, *coop=&coop_gate, *deathmatch=&zero, *dmflags=&zero;
int meansOfDeath;
static int effects, pains;
static int CheckPowerArmor(edict_t *e,const vec3_t p,const vec3_t n,int d,int f) { return 0; }
static int CheckArmor(edict_t *e,const vec3_t p,const vec3_t n,int d,int t,int f) { return 0; }
static bool CheckTeamDamage(edict_t *a,edict_t *b) { return false; }
bool OnSameTeam(edict_t *a,edict_t *b) { return a->client && b->client; }
static void M_ReactToDamage(edict_t *a,edict_t *b) { assert(false); }
void monster_death_use(edict_t *e) { assert(false); }
static void SpawnDamage(int type,const vec3_t p,const vec3_t n,int amount) { effects++; }
void player_pain(edict_t *e,edict_t *attacker,float kick,int damage) { assert(damage==10);pains++; }
"""
        for name in ('vec_t VectorNormalize(', 'vec_t VectorNormalize2('):
            helpers += extract_function((ROOT / 'src/shared/shared.c').read_text(), name)
        helpers += extract_function(combat, 'static void Killed(')
        helpers += extract_function(combat, 'void T_Damage(')
        source = source.replace(extract_function(source, 'void T_Damage('), helpers)
        source += r"""
int main(void) {
 reset();edicts[1].pain=edicts[2].pain=player_pain;
 edict_t *e=spawn();ticks(16);
 assert(edicts[1].health==90 && edicts[2].health==100 && pains==1);
 assert(clients[0].damage_blood==10 && !clients[0].damage_knockback);
 reset();e=spawn();ticks(15);clients[0].v_angle[YAW]=180;clients[0].buttons=BUTTON_USE;
 G_RecordSwordGuard(&edicts[1]);ticks(1);
 assert(edicts[1].health==100 && !clients[0].damage_blood && e->sentinel.phase==SENTINEL_STAGGER);
 reset();e=spawn();sword_contact=e;
 for(int i=0;i<6;i++) {
  swing(&edicts[1+i%2]);if(i<5)assert(e->health==125-25*i);
 }
 assert(!e->inuse && frees==1 && edicts[1].health==100 && edicts[2].health==100);
 reset();e=spawn();sword_contact=&edicts[2];swing(&edicts[1]);
 assert(edicts[2].health==100 && e->health==150);
 return 0;
}
"""
        self.compile_run(source)

    def test_runtime_art_contains_distinct_original_windup_and_strike(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            model = (Path(directory) / 'models/heathen_sentinel/tris.md2').read_bytes()
            h = struct.unpack_from('<17I', model)
            self.assertEqual(h[10], 198)
            self.assertEqual(model[h[11]:h[11] + 64].split(b'\0')[0], b'models/heathen_sentinel/skin.pcx')
            frames = [model[h[14] + i * h[4]:h[14] + (i + 1) * h[4]] for i in (0, 46, 47)]
            # Ignore the ASCII frame name; compare packed vertex positions.
            self.assertEqual(len({frame[40:] for frame in frames}), 3)
            self.assertTrue((Path(directory) / 'models/heathen_sentinel/skin.pcx').is_file())

    def test_usercmd_guard_is_transient_and_cannot_enable_combat_or_alter_prediction(self):
        client = (ROOT / 'src/game/p_client.c').read_text()
        think = extract_function(client, 'void ClientThink(')
        self.assertLess(think.index('client->buttons = ucmd->buttons;'), think.index('G_RecordSwordGuard(ent);'))
        self.assertLess(think.index('G_RecordSwordGuard(ent);'), think.index('client->latched_buttons |='))
        guard = (ROOT / 'src/game/g_sword_guard.c').read_text()
        guard = guard.replace(extract_function(guard, 'static void SwordGuard_Bash(edict_t *ent)\n{'), '')
        for forbidden in ('T_Damage(', 'gi.trace(', 'gi.cvar', 'PMF_NO_PREDICTION', 'ucmd->', 'gi.Write'):
            self.assertNotIn(forbidden, guard)
        save = (ROOT / 'src/game/g_save.c').read_text()
        fields = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('sword_guard', fields)
        self.assertIn('memset(&ent->client->sword_guard, 0,', save)
        for filename in ('g_spawn.c', 'g_save.c'):
            self.assertIn('memset(&game.clients[i].sword_guard, 0,', (ROOT / 'src/game' / filename).read_text())
        config = (ROOT / 'mygame/heathen-client-test.cfg').read_text()
        self.assertIn('bind "MOUSE1" "+attack"', config)
        self.assertIn('bind "MOUSE2" "+use"', config)
        equip = extract_function((ROOT / 'src/game/g_sword_equip.c').read_text(), 'void G_ClearSwordEquipment(')
        self.assertIn('G_ClearSwordGuard(ent);', equip)
        screen = (ROOT / 'src/client/screen.c').read_text()
        active = extract_function(screen, 'static void SCR_DrawActive(')
        self.assertLess(active.index('SCR_Draw2D();'), active.index('SCR_DrawSwordStatus();'))

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators(self):
        source = '#include "' + str(ROOT / 'src/client/client.h') + '"\n#include <assert.h>\n'
        source += r"""
client_state_t cl;
refcfg_t r_config;
static struct { qhandle_t font_pic; } scr;
static int strings;
static char drawn[3][128];
size_t Q_snprintf(char *b,size_t size,const char *fmt,...) {
 va_list ap;va_start(ap,fmt);int n=vsnprintf(b,size,fmt,ap);va_end(ap);return n;
}
void R_SetScale(float scale) { assert(scale==1); }
void R_ClearColor(void) {}
void R_DrawFill32(int x,int y,int w,int h,uint32_t color) { assert(w==376 && (h==28 || h==40)); }
int R_DrawString(int x,int y,int flags,size_t maxlen,const char *text,qhandle_t font) {
 assert(strings<3);snprintf(drawn[strings++],128,"%s",text);return 0;
}
"""
        source += extract_function((ROOT / 'src/client/screen.c').read_text(), 'static void SCR_DrawSwordStatus(')
        source += r"""
int main(void) {
 r_config.width=640;r_config.height=480;cl.frame.valid=true;
 static bsp_t bsp;cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;
 cl.frame.ps.stats[STAT_HEALTH]=90;SCR_DrawSwordStatus();
 assert(strings==2 && strstr(drawn[0],"HEALTH 90") && strstr(drawn[1],"PARRY"));
 strings=0;cl.frame.ps.stats[STAT_SPECTATOR]=1;SCR_DrawSwordStatus();assert(!strings);
 cl.frame.ps.stats[STAT_SPECTATOR]=0;cl.frame.ps.stats[STAT_HEALTH]=0;SCR_DrawSwordStatus();assert(!strings);
 cl.frame.ps.stats[STAT_HEALTH]=100;cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_UNARMED;
 SCR_DrawSwordStatus();assert(!strings);
 cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;
 cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+2;
 cl.frame.ps.stats[STAT_HEATHEN_LEVEL]=2;cl.frame.ps.stats[STAT_HEATHEN_XP]=100;
 cl.frame.ps.stats[STAT_HEATHEN_NEXT_XP]=300;cl.frame.ps.stats[STAT_HEATHEN_RESERVED]=1;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[2],"ROGUE LV 2") && strstr(drawn[2],"XP 100/300"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_NEXT_XP]=0;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[2],"/MAX"));
 return 0;
}
"""
        self.compile_run(source, client=True)

    def test_server_gate_load_reset_menu_editor_and_update_order(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_sentinels", "0", 0)', main)
        flow = extract_function(main, 'static void ClientEndServerFrames(')
        self.assertLess(flow.index('G_UpdateMeleeTest(ent);'), flow.index('G_UpdateSentinels();'))
        self.assertLess(flow.index('G_UpdateSwordPractice(ent);'), flow.index('G_UpdateSentinels();'))
        module = (ROOT / 'src/game/g_sentinel.c').read_text()
        for forbidden in ('gi.cvar_set', 'gi.cvar_forceset', '->think =', '->owner =', 'pmove =', 'SVF_MONSTER;'):
            self.assertNotIn(forbidden, module)
        save = extract_function((ROOT / 'src/game/g_save.c').read_text(), 'void ReadLevel(')
        self.assertIn('ent->style == SENTINEL_RUNTIME_STYLE', save)
        self.assertIn('G_ResetSentinel(ent)', save)
        disconnect = extract_function((ROOT / 'src/game/p_client.c').read_text(), 'void ClientDisconnect(')
        self.assertLess(disconnect.index('G_ClearSentinels(ent);'), disconnect.index('ent->inuse = false;'))
        menu = (ROOT / 'mygame/q2pro.menu').read_text()
        self.assertIn('cmd sentinel start', menu)
        self.assertIn('cmd sentinel stop', menu)
        self.assertNotIn('set g_sentinels', menu)
        self.assertIn('= monster_heathen_sentinel :', (ROOT / 'game.fgd').read_text())
        self.assertIn('{ "monster_heathen_sentinel", SP_monster_heathen_sentinel }',
                      (ROOT / 'src/game/g_spawn.c').read_text())
        self.assertIn("'src/game/g_sentinel.c'", (ROOT / 'meson.build').read_text())


if __name__ == '__main__':
    unittest.main()
