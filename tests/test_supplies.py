"""Original shared loot bags, authoritative healing inventory and save migration."""
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

import test_camera_aim
import test_character
import test_mage_resources
import test_starter_weapons
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


def supplies_harness():
    source = test_character.character_harness().split('int main(void)')[0]
    source = source.replace('edicts[16]', 'edicts[80]')
    source = source.replace(extract_function(source, 'void G_DropSentinelLoot('), '')
    source += r'''
game_export_t globals;
static cvar_t loot_gate={.value=1};cvar_t *g_lootbags=&loot_gate;
static int bag_allocations,bag_frees,bag_links;
static bool bag_wall,bag_no_floor,bag_steep,bag_solid;
static int loot_model(const char *name) {assert(!strcmp(name,"models/heathen_loot/model.md2"));return 77;}
static void loot_link(edict_t *e){assert(e>=edicts+11);bag_links++;}
edict_t *G_Spawn(void) {
 for(int i=11;i<game.maxentities;i++)if(!edicts[i].inuse){memset(&edicts[i],0,sizeof(edicts[i]));edicts[i].inuse=true;bag_allocations++;return &edicts[i];}
 assert(false);return NULL;
}
void G_FreeEdict(edict_t *e) {assert(e>=edicts+11);memset(e,0,sizeof(*e));bag_frees++;}
static trace_t q_gameabi loot_trace(const vec3_t start,const vec3_t mins,const vec3_t maxs,
                                  const vec3_t end,edict_t *ignore,int mask) {
 trace_t t={0};queries++;assert(mask==MASK_SOLID);t.fraction=1;VectorCopy(end,t.endpos);
 if(mins) {
  assert(mins[0]==-7 && maxs[2]==12 && !ignore->client);
  t.fraction=bag_no_floor?1:.5f;t.startsolid=bag_solid;t.ent=edicts;t.plane.normal[2]=bag_steep?.1f:1;
  VectorCopy(start,t.endpos);t.endpos[2]-=24;
 } else if(ignore->client && bag_wall)t.fraction=.5f;
 return t;
}
'''
    source += (ROOT / 'src/game/g_supplies.c').read_text().replace('#include "g_local.h"', '')
    source += r'''
static void prepare(void) {
 reset();game.maxentities=80;globals.num_edicts=80;
 loot_gate.value=1;bag_allocations=bag_frees=bag_links=0;bag_wall=bag_no_floor=bag_steep=bag_solid=false;
 gi.trace=loot_trace;gi.modelindex=loot_model;gi.linkentity=loot_link;
 edicts[1].max_health=edicts[2].max_health=100;edicts[1].viewheight=edicts[2].viewheight=22;
}
static void supply(edict_t *e,const char *action) {
 arguments=2;words[0]="supplies";words[1]=action;G_SuppliesCommand(e);
}
static edict_t *drop(void) {
 G_CharacterKilled(&edicts[11],&edicts[1]);
 for(int i=12;i<80;i++)if(edicts[i].inuse && Supplies_Bag(&edicts[i]))return &edicts[i];
 return NULL;
}
'''
    return source


class SupplyTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_single_death_drop_inspection_shared_claim_and_full_inventory(self):
        self.compile_run(supplies_harness() + r'''
int main(void) {
 prepare();edict_t *bag=drop();assert(bag && bag_allocations==1 && bag->count==1 && bag->solid==SOLID_NOT && bag->s.modelindex==77);
 assert(edicts[11].count==2 && clients[0].pers.character.xp==50 && clients[1].pers.character.xp==50);
 G_CharacterKilled(&edicts[11],&edicts[1]);G_DropSentinelLoot(&edicts[11]);assert(bag_allocations==1);
 supply(&edicts[1],"inspect");assert(strstr(last_notice,"1 healing draught") && !clients[0].pers.healing_draughts && bag->inuse);
 clients[0].pers.healing_draughts=9;supply(&edicts[1],"take");assert(bag->inuse && clients[0].pers.healing_draughts==9);
 edicts[2].s.origin[0]=10;supply(&edicts[2],"take");assert(!bag->inuse && clients[1].pers.healing_draughts==1 && bag_frees==1);
 supply(&edicts[1],"take");assert(clients[0].pers.healing_draughts==9 && bag_frees==1);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_visibility_range_nearest_and_no_client_target_or_amount_claim(self):
        self.compile_run(supplies_harness() + r'''
int main(void) {
 prepare();edict_t *bag=drop();bag_wall=true;supply(&edicts[1],"take");assert(bag->inuse && !clients[0].pers.healing_draughts);
 bag_wall=false;bag->s.origin[0]=100;supply(&edicts[1],"take");assert(bag->inuse);
 bag->s.origin[0]=30;edict_t *near=G_Spawn();*near=*bag;near->s.origin[0]=5;
 supply(&edicts[1],"take");assert(!near->inuse && bag->inuse && clients[0].pers.healing_draughts==1);
 arguments=3;words[1]="take";words[2]="999";G_SuppliesCommand(&edicts[1]);assert(bag->inuse);
 supply(&edicts[1],"take 999");assert(bag->inuse && clients[0].pers.healing_draughts==1);
 supply(&edicts[1],"give");assert(bag->inuse);
 supply(&edicts[1],"take");assert(!bag->inuse && clients[0].pers.healing_draughts==2);
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_heal_cap_no_free_supply_no_recovery_cancel_and_invalid_states(self):
        self.compile_run(supplies_harness() + r'''
int main(void) {
 prepare();clients[0].pers.healing_draughts=2;edicts[1].health=50;
 supply(&edicts[1],"use");assert(edicts[1].health==75 && clients[0].pers.health==75 && clients[0].pers.healing_draughts==1);
 edicts[1].health=95;supply(&edicts[1],"use");assert(edicts[1].health==100 && !clients[0].pers.healing_draughts);
 edicts[1].health=20;supply(&edicts[1],"use");assert(edicts[1].health==20);
 clients[0].pers.healing_draughts=2;edicts[1].health=100;supply(&edicts[1],"use");assert(clients[0].pers.healing_draughts==2);
 for(int reason=0;reason<10;reason++) {
  prepare();clients[0].pers.healing_draughts=1;edicts[1].health=50;
  if(reason==0)clients[0].resp.spectator=true;
  if(reason==1)clients[0].pers.connected=false;
  if(reason==2)edicts[1].deadflag=DEAD_DEAD;
  if(reason==3)clients[0].melee_attack.active=true;
  if(reason==4)clients[0].ps.pmove.pm_type=PM_HEATHEN_ROLL;
  if(reason==5)clients[0].buttons=BUTTON_USE;
  if(reason==6)clients[0].grenade_framenum=1;
  if(reason==7)clients[0].weaponstate=WEAPON_FIRING;
  if(reason==8)loot_gate.value=0;
  if(reason==9)level.intermission_framenum=1;
  supply(&edicts[1],"use");assert(edicts[1].health==50 && clients[0].pers.healing_draughts==1);
 }
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_safe_drop_bounded_entities_and_malformed_bag_cleanup(self):
        self.compile_run(supplies_harness() + r'''
int main(void) {
 for(int reason=0;reason<4;reason++) {
  prepare();bag_no_floor=reason==0;bag_steep=reason==1;bag_solid=reason==2;loot_gate.value=reason!=3;
  assert(!drop() && !bag_allocations);
 }
 prepare();edict_t *bag=drop();bag->count=0;G_UpdateSupplies();assert(!bag->inuse && bag_frees==1);
 prepare();for(int i=12;i<44;i++) {
  edicts[i].inuse=true;edicts[i].classname="heathen_loot_bag";edicts[i].count=1;
 }
 assert(!bag_allocations);G_CharacterKilled(&edicts[11],&edicts[1]);assert(!bag_allocations); // 32-bag cap.
 prepare();for(int i=3;i<80;i++)edicts[i].inuse=true;
 G_CharacterKilled(&edicts[11],&edicts[1]);assert(!bag_allocations); // No safe allocator slot.
 return 0;
}
''')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_new_inventory_and_bag_codec_roundtrip_and_both_previous_schemas(self):
        def compile_inventory(source, client=False):
            save = (ROOT / 'src/game/g_save.c').read_text()
            fields = save[save.index('static const save_field_t entityfields[]'):save.index('static const save_field_t levelfields[]')]
            source = source.replace('int main(void) {', fields + '\nint main(void) {', 1)
            source = source.replace('game.clients[0].pers.mage_resources=(mage_resources_t){1,31,0};',
                                    'game.clients[0].pers.healing_draughts=3;game.clients[1].pers.healing_draughts=7;\n'
                                    'game.clients[0].pers.mage_resources=(mage_resources_t){1,31,0};', 1)
            source = source.replace('assert(!game.clients[0].mage_resource_tick', r'''
 assert(game.clients[0].pers.healing_draughts==3 && game.clients[1].pers.healing_draughts==7);
 // Read the intervening Mage-resource schema (10/0x102), with no inventory.
 f=fopen(path,"wb");assert(f);write_int(f,SAVE_MAGIC1);write_int(f,SAVE_PREVIOUS);write_fields(f,gamefields,&game);
 for(int i=0;i<2;i++){write_fields(f,clientfields,&game.clients[i]);write_fields(f,resourcefields,&game.clients[i]);}fclose(f);
 ReadGame(path);assert(!game.clients[0].pers.healing_draughts && !game.clients[1].pers.healing_draughts);
 assert(game.clients[0].pers.mage_resources.mana==31 && game.clients[1].pers.mage_resources.concentration==7);
 // No callback pointer or new entity-field layout: bag contents/visuals persist.
 edict_t bag={0},loaded={0};bag.classname="heathen_loot_bag";bag.count=1;bag.s.modelindex=77;
 bag.s.origin[0]=20;bag.s.effects=EF_COLOR_SHELL;bag.s.renderfx=RF_SHELL_GREEN;
 FILE *level_file=tmpfile();assert(level_file);write_fields(level_file,entityfields,&bag);rewind(level_file);
 read_fields(level_file,entityfields,&loaded);fclose(level_file);
 assert(!strcmp(loaded.classname,bag.classname) && loaded.count==1 && loaded.s.modelindex==77 && !loaded.think);
 assert(loaded.s.origin[0]==20 && loaded.s.effects==EF_COLOR_SHELL);
 assert(!game.clients[0].mage_resource_tick''', 1)
            self.compile_run(source)
        test = test_mage_resources.MageResourceTests('test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis')
        test.compile_run = compile_inventory
        test.test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_respawn_keeps_latest_inventory_not_old_coop_snapshot(self):
        def compile_inventory(source, client=False):
            source = source.replace('heathen_character_t expected=clients[0].pers.character;',
                                    'clients[0].pers.healing_draughts=2;clients[0].resp.coop_respawn.healing_draughts=9;\n'
                                    'heathen_character_t expected=clients[0].pers.character;', 1)
            source = source.replace('// A fresh initialization must not inherit',
                                    'assert(clients[0].pers.healing_draughts==2 && clients[0].resp.coop_respawn.healing_draughts==2);\n'
                                    '// A fresh initialization must not inherit', 1)
            self.compile_run(source)
        test = test_character.CharacterTests('test_actual_coop_respawn_and_client_wipe_preserve_latest_progress')
        test.compile_run = compile_inventory
        test.test_actual_coop_respawn_and_client_wipe_preserve_latest_progress()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_real_damage_death_drops_once_then_pickup_and_healing_use_actual_modules(self):
        def compile_loop(source, client=False):
            source = source[:source.index('int main(void)')]
            source = source.replace(extract_function(source, 'void G_DropSentinelLoot('), '')
            source = source.replace('if (mask==MASK_SOLID) return t;', r'''
    if(mask==MASK_SOLID) {
     if(mins){assert(mins[0]==-7);t.fraction=.5f;t.ent=edicts;t.plane.normal[2]=1;VectorCopy(start,t.endpos);t.endpos[2]-=24;}
     return t;
    }''')
            source = source.replace('!strcmp(path, "models/heathen_sentinel/tris.md2")',
                                    '(!strcmp(path, "models/heathen_sentinel/tris.md2") || !strcmp(path, "models/heathen_loot/model.md2"))')
            source += '\nstatic cvar_t loot_gate={.value=1};cvar_t *g_lootbags=&loot_gate;\n'
            source += (ROOT / 'src/game/g_supplies.c').read_text().replace('#include "g_local.h"', '')
            source += r'''
int main(void) {
 reset();game.maxentities=32;progression.value=1;edict_t *e=spawn();sword_contact=e;
 for(int i=0;i<6;i++)swing(&edicts[1]);
 assert(!e->inuse && clients[0].pers.character.xp==50 && clients[1].pers.character.xp==50);
 int bags=0;for(int i=11;i<32;i++)if(Supplies_Bag(&edicts[i]))bags++;
 assert(bags==1);G_CharacterKilled(e,&edicts[1]);
 edicts[2].s.origin[0]=60;args=2;action="take";G_SuppliesCommand(&edicts[1]);G_SuppliesCommand(&edicts[2]);
 assert(clients[0].pers.healing_draughts==1 && !clients[1].pers.healing_draughts);
 edicts[1].health=50;edicts[1].max_health=100;action="use";G_SuppliesCommand(&edicts[1]);
 assert(edicts[1].health==75 && !clients[0].pers.healing_draughts && clients[0].pers.character.xp==50);
 return 0;
}
'''
            self.compile_run(source)
        test = test_character.CharacterTests('test_real_damage_death_awards_once_and_weapon_damage_is_authoritative')
        test.compile_run = compile_loop
        test.test_real_damage_death_awards_once_and_weapon_damage_is_authoritative()

    def test_original_bag_generation_and_runtime_integration(self):
        models = test_starter_weapons.static_model
        with tempfile.TemporaryDirectory() as directory:
            models.generate_loot_bag(directory)
            path = Path(directory) / 'models/heathen_loot/model.md2'
            data = path.read_bytes()
            models.generate_loot_bag(directory)
            self.assertEqual(data, path.read_bytes())
            header = struct.unpack_from('<17I', data)
            self.assertEqual(header[-1], len(data))
            self.assertEqual(header[8], 36)
            self.assertEqual(data[68:132].rstrip(b'\0'), b'models/heathen_loot/skin.tga')
        self.assertIn('generate_loot_bag(game)', (ROOT / 'tools/stage_runtime.py').read_text())
        menu = (ROOT / 'mygame/q2pro.menu').read_text()
        for action in ('status', 'inspect', 'take', 'use'):
            self.assertIn('cmd supplies ' + action, menu)
        self.assertIn('set g_lootbags 1', (ROOT / 'mygame/heathen-test.cfg').read_text())
        self.assertIn('gi.cvar("g_lootbags", "0", 0)', (ROOT / 'src/game/g_main.c').read_text())
        module = (ROOT / 'src/game/g_supplies.c').read_text()
        for forbidden in ('ps.pmove.origin =', 'ps.pmove.velocity =', 'ent->velocity', 'gi.cvar_set', 'gi.TagMalloc', 'atoi('):
            self.assertNotIn(forbidden, module)


if __name__ == '__main__':
    unittest.main()
