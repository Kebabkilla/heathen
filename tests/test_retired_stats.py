"""Retire prototype rank state/effects without inventing replacement progression."""
from pathlib import Path
import re
import shutil
import unittest

import test_camera_aim
import test_character
import test_mage_resources
import test_sentinel

ROOT = Path(__file__).resolve().parents[1]


class RetiredStatTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_old_rank_slots_are_discarded_and_new_writes_zero_in_both_debug_abis(self):
        sources = []
        def collect(source, client=False):
            sources.append(source[:source.index('int main(void)')])
        test = test_character.CharacterTests('test_actual_clientfields_codec_roundtrip_two_different_characters')
        test.compile_run = collect
        test.test_actual_clientfields_codec_roundtrip_two_different_characters()
        main = r'''
int main(void) {
 reset();gi.error=fail;
 save_field_t oldfields[sizeof(clientfields)/sizeof(clientfields[0])];memcpy(oldfields,clientfields,sizeof(oldfields));
 int retired=0;for(int i=0;oldfields[i].type;i++)if(oldfields[i].type==F_IGNORE) {
  oldfields[i].type=F_INT;oldfields[i].ofs=CLOFS(melee_attack.hit_numbers);retired++;assert(oldfields[i].size==3);
 }
 assert(retired==1 && sizeof(heathen_character_t)==2*sizeof(int));
 clients[0].pers.character=(heathen_character_t){3,600};
 clients[0].melee_attack.hit_numbers[0]=5;clients[0].melee_attack.hit_numbers[1]=2147483647;clients[0].melee_attack.hit_numbers[2]=-999;
 FILE *f=tmpfile();assert(f);write_fields(f,oldfields,&clients[0]);long length=ftell(f);rewind(f);
 gclient_t loaded={0};loaded.melee_attack.hit_numbers[0]=123;read_fields(f,clientfields,&loaded);
 assert(ftell(f)==length && loaded.pers.character.class_id==3 && loaded.pers.character.xp==600);
 assert(loaded.melee_attack.hit_numbers[0]==123);fclose(f); // No hidden rank storage.
 f=tmpfile();assert(f);write_fields(f,clientfields,&clients[0]);assert(ftell(f)==length);rewind(f);
 memset(&loaded,0,sizeof(loaded));read_fields(f,oldfields,&loaded);fclose(f);
 for(int i=0;i<3;i++)assert(!loaded.melee_attack.hit_numbers[i]);
 assert(loaded.pers.character.xp==600);
 return 0;
}
'''
        for source in sources:
            self.compile_run(source + main)
            self.compile_run('#define USE_DEBUG 1\n' + source + main)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_readgame_retires_nonzero_ranks_from_all_supported_schemas(self):
        def compile_retired(source, client=False):
            path = re.search(r' const char \*path=(.*);', source).group(1)
            source = source[:source.index('int main(void)')]
            source += r'''
int main(void) {
 const char *path=SAVE_PATH;
 for(int version=SAVE_CHARACTER;version<=SAVE_VERSION;version++) {
  reset();g_edicts=edicts;game.clients=clients;gi.error=fail;gi.FreeTags=free_tags;gi.TagMalloc=tag_malloc;game.csr.max_edicts=16;
  save_field_t oldfields[sizeof(clientfields)/sizeof(clientfields[0])];memcpy(oldfields,clientfields,sizeof(oldfields));
  for(int i=0;oldfields[i].type;i++)if(oldfields[i].type==F_IGNORE){oldfields[i].type=F_INT;oldfields[i].ofs=CLOFS(melee_attack.hit_numbers);}
  clients[0].pers.character=(heathen_character_t){3,600};clients[1].pers.character=(heathen_character_t){2,100};
  clients[0].pers.mage_resources=(mage_resources_t){1,31,0};clients[1].pers.mage_resources=(mage_resources_t){1,0,7};
  clients[0].pers.healing_draughts=3;clients[1].pers.healing_draughts=7;
  FILE *f=fopen(path,"wb");assert(f);write_int(f,SAVE_MAGIC1);write_int(f,version);write_fields(f,gamefields,&game);
  for(int i=0;i<2;i++){
   for(int j=0;j<3;j++)clients[i].melee_attack.hit_numbers[j]=5;
   write_fields(f,oldfields,&clients[i]);
   if(version!=SAVE_CHARACTER)write_fields(f,resourcefields,&clients[i]);
   if(version==SAVE_VERSION)write_fields(f,supplyfields,&clients[i]);
  }fclose(f);ReadGame(path);
  assert(game.clients[0].pers.character.class_id==3 && game.clients[0].pers.character.xp==600);
  assert(game.clients[1].pers.character.class_id==2 && game.clients[1].pers.character.xp==100);
  assert(game.clients[0].pers.mage_resources.mana==(version==SAVE_CHARACTER?100:31));
  assert(game.clients[0].pers.healing_draughts==(version==SAVE_VERSION?3:0));
  assert(game.clients[1].pers.healing_draughts==(version==SAVE_VERSION?7:0));
  free_tags(TAG_GAME);
 }
 remove(path);return 0;
}
'''.replace('SAVE_PATH', path)
            self.compile_run(source)
        test = test_mage_resources.MageResourceTests('test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis')
        test.compile_run = compile_retired
        test.test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_retired_commands_cannot_spend_refund_or_change_current_state(self):
        self.compile_run(test_character.character_harness().split('int main(void)')[0] + r'''
int main(void) {
 reset();clients[0].pers.character=(heathen_character_t){3,600};
 clients[0].pers.mage_resources=(mage_resources_t){1,31,17};clients[0].pers.healing_draughts=4;
 heathen_character_t expected=clients[0].pers.character;
 const char *retired[]={"might","fortitude","technique"};
 for(int i=0;i<3;i++)command("skill",retired[i]);
 assert(!memcmp(&expected,&clients[0].pers.character,sizeof(expected)));
 assert(clients[0].pers.mage_resources.concentration==17 && clients[0].pers.healing_draughts==4);
 clients[0].ps.stats[STAT_HEATHEN_RESERVED]=999;G_UpdateCharacter(&edicts[1]);assert(!clients[0].ps.stats[STAT_HEATHEN_RESERVED]);
 arguments=2;words[1]="skills";G_CharacterCommand(&edicts[1]);
 assert(strstr(last_notice,"Basic skills at the top") && strstr(last_notice,"Every 3 points spent in a tree"));
 assert(strstr(last_notice,"not implemented"));
 command("class","rogue");assert(clients[0].pers.character.class_id==3); // Not a free class reset.
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_max_level_does_not_reduce_incoming_damage_or_shorten_parry_rearm(self):
        self.compile_run(test_sentinel.sentinel_harness().split('int main(void)')[0] + r'''
int main(void) {
 reset();progression.value=1;clients[0].pers.character=(heathen_character_t){1,4500};
 clients[0].buttons=BUTTON_USE;clients[0].v_angle[YAW]=180;G_RecordSwordGuard(&edicts[1]);
 assert(clients[0].sword_guard.ready_frame==110);
 reset();progression.value=1;clients[0].pers.character=(heathen_character_t){1,4500};
 edict_t *e=spawn();ticks(16);assert(edicts[1].health==90 && player_damage==1);
 assert(e->sentinel.phase==SENTINEL_RECOVER);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_hud_never_shows_stale_point_count_from_an_old_snapshot(self):
        def compile_hud(source, client=False):
            source = source.replace('cl.frame.ps.stats[STAT_HEALTH]=90;',
                                    'cl.frame.ps.stats[STAT_HEATHEN_RESERVED]=999;cl.frame.ps.stats[STAT_HEALTH]=90;', 1)
            source = source.replace('assert(strings==3 && strstr(drawn[2],"ROGUE LV 2")',
                                    'assert(!strstr(drawn[2],"POINTS"));assert(strings==3 && strstr(drawn[2],"ROGUE LV 2")', 1)
            self.compile_run(source, client=True)
        test = test_sentinel.SentinelTests('test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators')
        test.compile_run = compile_hud
        test.test_actual_health_strip_reads_authoritative_stats_and_hides_for_spectators()

    def test_no_live_rank_storage_bonus_helpers_or_purchase_menu(self):
        header = (ROOT / 'src/game/g_local.h').read_text()
        character = (ROOT / 'src/game/g_character.c').read_text()
        menu = (ROOT / 'mygame/q2pro.menu').read_text()
        for name in ('might', 'fortitude', 'technique'):
            self.assertNotIn('int ' + name + ';', header)
            self.assertNotIn('character->' + name, character)
            self.assertNotIn('cmd character skill ' + name, menu)
        for name in ('G_CharacterSwordDamage', 'G_CharacterIncomingDamage', 'G_CharacterParryFrames'):
            for filename in ('g_character.c', 'g_melee.c', 'g_sentinel.c', 'g_sword_guard.c'):
                self.assertNotIn(name, (ROOT / 'src/game' / filename).read_text())
        self.assertIn('Future skill tree plan', menu)


if __name__ == '__main__':
    unittest.main()
