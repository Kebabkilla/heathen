"""Approved Mage pool policy: authority, floor recovery, costs and save migration."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import test_camera_aim
import test_character
import test_roll_repulse
import test_sentinel
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class MageResourceTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_both_pools_restore_only_to_floor_no_catchup_or_cross_player_refill(self):
        source = test_character.character_harness().split('int main(void)')[0]
        self.compile_run(source + r'''
int main(void) {
 reset();clients[0].pers.character.class_id=3;clients[1].pers.character.class_id=3;
 G_UpdateMageResources(&edicts[1]);assert(clients[0].pers.mage_resources.concentration==100);
 clients[0].pers.mage_resources.mana=0;clients[0].pers.mage_resources.concentration=0;
 G_UpdateMageResources(&edicts[2]);clients[1].pers.mage_resources.mana=83;
 for(int frame=1;frame<=100;frame++) {
  level.framenum=frame;G_UpdateMageResources(&edicts[1]);G_UpdateMageResources(&edicts[1]);
  assert(clients[0].pers.mage_resources.mana==frame/10 && clients[0].pers.mage_resources.concentration==frame/10);
 }
 level.framenum=1000;G_UpdateMageResources(&edicts[1]);assert(clients[0].pers.mage_resources.mana==10);
 clients[0].pers.mage_resources.mana=75;G_UpdateMageResources(&edicts[1]);assert(clients[0].pers.mage_resources.mana==75);
 clients[0].pers.mage_resources.concentration=0;level.framenum=2000;G_UpdateMageResources(&edicts[1]);
 assert(clients[0].pers.mage_resources.concentration==1); // No skipped-frame/offline windfall.
 assert(clients[1].pers.mage_resources.mana==83);
 clients[0].pers.mage_resources=(mage_resources_t){1,-999,999};G_ValidateMageResources(&clients[0].pers.mage_resources);
 assert(clients[0].pers.mage_resources.mana==0 && clients[0].pers.mage_resources.concentration==100);
 clients[0].pers.mage_resources.concentration=3;
 command("class","warrior");command("class","mage");assert(clients[0].pers.mage_resources.concentration==3);
 for(int reason=0;reason<5;reason++) {
  reset();clients[0].pers.character.class_id=3;G_UpdateMageResources(&edicts[1]);
  clients[0].pers.mage_resources.mana=0;clients[0].pers.mage_resources.concentration=0;
  if(reason==0)enabled.value=0;
  if(reason==1)clients[0].resp.spectator=true;
  if(reason==2)edicts[1].health=0;
  if(reason==3)clients[0].pers.connected=false;
  if(reason==4)clients[0].pers.character.class_id=1;
  level.framenum=100;G_UpdateMageResources(&edicts[1]);
  assert(!clients[0].ps.stats[STAT_HEATHEN_RESOURCES] && !clients[0].pers.mage_resources.concentration);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_repulsion_spends_concentration_only_on_success_and_rejects_empty_cancel(self):
        self.compile_run(test_roll_repulse.spell_prefix() + r'''
int main(void) {
 reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
 edict_t *e=spawn();VectorSet(e->s.origin,100,0,0);VectorCopy(e->s.origin,e->sentinel.home);
 G_ValidateMageResources(&clients[0].pers.mage_resources);
 clients[0].pers.mage_resources.mana=37;clients[0].pers.mage_resources.concentration=10;
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);
 assert(e->s.origin[0]==164 && clients[0].pers.mage_resources.concentration==0 && clients[0].pers.mage_resources.mana==37);
 clients[0].oldbuttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(clients[0].pers.mage_resources.concentration==0);
 level.framenum=120;clients[0].oldbuttons=0;int before=queries;G_RecordSwordGuard(&edicts[1]);
 assert(queries==before && clients[0].sword_guard.repulse_ready_frame==120);
 G_UpdateClassDefense(&edicts[1]);assert(clients[0].ps.stats[STAT_HEATHEN_EVADE]==HEATHEN_REPULSE_EMPTY);
 clients[0].buttons=0;assert(G_StartMeleeTest(&edicts[1],(vec3_t){1,0,0}));
 for(int i=0;i<5;i++){level.framenum++;G_UpdateMeleeTest(&edicts[1]);}
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]);assert(!clients[0].melee_attack.defense_cancelled);
 reset();progression.value=repulse.value=1;clients[0].pers.character.class_id=3;
 clients[0].buttons=BUTTON_USE;G_RecordSwordGuard(&edicts[1]); // No target: old cast cooldown, no pool waste.
 assert(clients[0].pers.mage_resources.concentration==100 && clients[0].sword_guard.repulse_ready_frame==120);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_coop_respawn_preserves_current_pools_not_old_snapshot(self):
        def compile_resources(source, client=False):
            source = source.replace('heathen_character_t expected=clients[0].pers.character;', r'''
 clients[0].pers.mage_resources=(mage_resources_t){1,31,0};
 clients[0].resp.coop_respawn.mage_resources=(mage_resources_t){1,100,100};
 heathen_character_t expected=clients[0].pers.character;''')
            source = source.replace('// A fresh initialization must not inherit', r'''
 assert(clients[0].pers.mage_resources.mana==31 && clients[0].pers.mage_resources.concentration==0);
 assert(clients[0].resp.coop_respawn.mage_resources.concentration==0);
 // A fresh initialization must not inherit''')
            self.compile_run(source)
        test = test_character.CharacterTests('test_actual_coop_respawn_and_client_wipe_preserve_latest_progress')
        test.compile_run = compile_resources
        test.test_actual_coop_respawn_and_client_wipe_preserve_latest_progress()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis(self):
        save = (ROOT / 'src/game/g_save.c').read_text()
        source = test_character.character_harness().split('int main(void)')[0]
        source += '#include "' + str(ROOT / 'src/game/g_ptrs.h') + '"\n#include <setjmp.h>\n'
        source += r'''
const gitem_t itemlist[1]={{0}};const save_ptr_t save_ptrs[1]={{0}};const int num_save_ptrs=0;
game_export_t globals;
static cvar_t client_count={.value=2};cvar_t *maxclients=&client_count;
static jmp_buf error_jump;static bool expect_error;
static void *allocated[4];static int allocation_count;
static void free_tags(unsigned tag) {for(int i=0;i<allocation_count;i++)free(allocated[i]);allocation_count=0;}
static void *tag_malloc(unsigned size,unsigned tag) {
 assert(allocation_count<4);void *p=calloc(1,size);assert(p);allocated[allocation_count++]=p;return p;
}
static q_noreturn void fail(const char *fmt,...) {if(expect_error)longjmp(error_jump,1);abort();}
void SaveClientData(void) {}
'''
        source += save[save.index('#if USE_ZLIB'):save.index('static const save_field_t entityfields[]')]
        source += save[save.index('static const save_field_t clientfields[]'):save.index('static void write_data(')]
        source += save[save.index('static void write_data('):save.index('/*\n============\nWriteGame')]
        source += extract_function(save, 'void WriteGame(') + extract_function(save, 'void ReadGame(')
        with tempfile.TemporaryDirectory() as directory:
            main = r'''
int main(void) {
 const char *path=SAVE_PATH;
 reset();gi.error=fail;gi.FreeTags=free_tags;gi.TagMalloc=tag_malloc;game.csr.max_edicts=16;
 // Exact previous client codec, two different characters, no resource extension.
 clients[0].pers.character=(heathen_character_t){3,600,1,1,1};clients[1].pers.character=(heathen_character_t){2,100,1,0,0};
 FILE *f=fopen(path,"wb");assert(f);write_int(f,SAVE_MAGIC1);write_int(f,SAVE_CHARACTER);
 write_fields(f,gamefields,&game);write_fields(f,clientfields,&clients[0]);write_fields(f,clientfields,&clients[1]);fclose(f);
 ReadGame(path);assert(game.clients[0].pers.character.xp==600 && game.clients[1].pers.character.xp==100);
 for(int i=0;i<2;i++)assert(game.clients[i].pers.mage_resources.mana==100 && game.clients[i].pers.mage_resources.concentration==100);
 game.clients[0].pers.mage_resources=(mage_resources_t){1,31,0};game.clients[1].pers.mage_resources=(mage_resources_t){1,0,7};
 WriteGame(path,false);ReadGame(path);
 assert(game.clients[0].pers.mage_resources.mana==31 && !game.clients[0].pers.mage_resources.concentration);
 assert(game.clients[1].pers.mage_resources.mana==0 && game.clients[1].pers.mage_resources.concentration==7);
 assert(!game.clients[0].mage_resource_tick && game.clients[0].pers.character.might==1);
 f=fopen(path,"wb");assert(f);write_int(f,SAVE_MAGIC1);write_int(f,12345);fclose(f);
 expect_error=true;if(!setjmp(error_jump)){ReadGame(path);assert(false);}expect_error=false;
 free_tags(TAG_GAME);remove(path);return 0;
}
'''.replace('SAVE_PATH', json.dumps(str(Path(directory) / 'resources.ssv')))
            self.compile_run(source + main)
            self.compile_run('#define USE_NEW_GAME_API 1\n' + source + main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_mage_resource_hud_reads_only_acknowledged_stats_and_keeps_three_lines(self):
        def compile_hud(source, client=False):
            source = source[:source.index('int main(void)')] + r'''
int main(void) {
 r_config.width=640;r_config.height=480;cl.frame.valid=true;static bsp_t bsp;cl.bsp=&bsp;
 cl.frame.ps.stats[STAT_HEALTH]=100;cl.frame.ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_AXE;
 cl.frame.ps.stats[STAT_HEATHEN_CHARACTER]=HEATHEN_CLASS_BASE+3;
 cl.frame.ps.stats[STAT_HEATHEN_RESOURCES]=HEATHEN_MAGE_RESOURCES;
 cl.frame.ps.stats[STAT_HEATHEN_MANA]=37;cl.frame.ps.stats[STAT_HEATHEN_CONC]=0;
 cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_REPULSE_EMPTY;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[1],"NEED 10 CONC") && strstr(drawn[1],"C 0 M 37"));
 strings=0;cl.frame.ps.stats[STAT_HEATHEN_CONC]=10;cl.frame.ps.stats[STAT_HEATHEN_EVADE]=HEATHEN_REPULSE_READY;
 SCR_DrawSwordStatus();assert(strings==3 && strstr(drawn[1],"REPULSE READY") && strstr(drawn[1],"C 10 M 37"));
 return 0;
}
'''
            self.compile_run(source, client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compile_hud
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()

    def test_authority_no_movement_change_and_backward_reader_boundaries(self):
        save = (ROOT / 'src/game/g_save.c').read_text()
        self.assertIn('#define SAVE_PREVIOUS   10', save)
        self.assertIn('#define SAVE_PREVIOUS   0x102', save)
        read_level = extract_function(save, 'void ReadLevel(')
        self.assertIn('i != SAVE_VERSION && i != SAVE_PREVIOUS', read_level)
        for filename in ('g_spawn.c', 'g_save.c'):
            self.assertIn('mage_resource_tick = 0;', (ROOT / 'src/game' / filename).read_text())
        client = (ROOT / 'src/game/p_client.c').read_text()
        self.assertNotIn('mage_resources', extract_function(client, 'void ClientUserinfoChanged('))
        self.assertIn('pers.mage_resources, 0,', extract_function(client, 'void ClientDisconnect('))
        header = (ROOT / 'inc/shared/shared.h').read_text()
        for stat in ('MANA      20', 'CONC      21', 'RESOURCES 22'):
            self.assertIn('STAT_HEATHEN_' + stat, header)


if __name__ == '__main__':
    unittest.main()
