"""Character authority, actual client-field codec and co-op spawn preservation."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
import test_sentinel
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


def character_harness():
    return (ROOT / 'tests/character_test.c').read_text().replace(
        '../src/game/g_local.h', str(ROOT / 'src/game/g_local.h')).replace(
        '/* CHARACTER */', (ROOT / 'src/game/g_character.c').read_text().replace('#include "g_local.h"', ''))


class CharacterTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_awards_party_filters_validation_skill_spending_and_gate(self):
        self.compile_run(character_harness())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_clientfields_codec_roundtrip_two_different_characters(self):
        save = (ROOT / 'src/game/g_save.c').read_text()
        source = character_harness().split('int main(void)')[0]
        source += '#include "' + str(ROOT / 'src/game/g_ptrs.h') + '"\n'
        source += r'''
const gitem_t itemlist[1] = {{0}};
const save_ptr_t save_ptrs[1] = {{0}};
const int num_save_ptrs = 0;
static q_noreturn void fail(const char *fmt,...) { abort(); }
'''
        source += save[save.index('#if USE_ZLIB'):save.index('static const save_field_t entityfields[]')]
        source += save[save.index('static const save_field_t clientfields[]'):save.index('static const save_field_t gamefields[]')]
        source += save[save.index('static void write_data('):save.index('#define SAVE_MAGIC1')]
        source += r'''
int main(void) {
 reset();gi.error=fail;
 clients[0].pers.character=(heathen_character_t){2,600,1,1,1};
 clients[1].pers.character=(heathen_character_t){3,300,0,2,0};
 FILE *f=tmpfile();assert(f);
 write_fields(f,clientfields,&clients[0]);write_fields(f,clientfields,&clients[1]);
 long length=ftell(f);rewind(f);gclient_t loaded[2]={{0}};
 read_fields(f,clientfields,&loaded[0]);read_fields(f,clientfields,&loaded[1]);
 assert(ftell(f)==length);fclose(f);
 for(int i=0;i<2;i++) {
  assert(!memcmp(&loaded[i].pers.character,&clients[i].pers.character,sizeof(heathen_character_t)));
  G_ValidateCharacter(&loaded[i].pers.character);
  assert(!memcmp(&loaded[i].pers.character,&clients[i].pers.character,sizeof(heathen_character_t)));
 }
 assert(loaded[0].pers.character.class_id==2 && loaded[1].pers.character.class_id==3);
 return 0;
}
'''
        self.compile_run(source)
        self.compile_run('#define USE_NEW_GAME_API 1\n' + source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_coop_respawn_and_client_wipe_preserve_latest_progress(self):
        source = character_harness().split('int main(void)')[0]
        source += r'''
static cvar_t yes={.value=1},zero;
cvar_t *coop=&yes,*deathmatch=&zero,*dmflags=&zero;
const gitem_t itemlist[1]={{.view_model="original"}};
const gitem_t *FindItem(const char *name) { return itemlist; }
static void SelectSpawnPoint(edict_t *ent,vec3_t origin,vec3_t angles) { VectorClear(origin);VectorClear(angles); }
void ClientUserinfoChanged(edict_t *ent,char *userinfo) {}
char *Info_ValueForKey(const char *s,const char *key) { return "90"; }
int Q_strcasecmp(const char *a,const char *b) { return strcmp(a,b); }
bool KillBox(edict_t *ent) { return true; }
void ChangeWeapon(edict_t *ent) {}
void player_pain(edict_t *self,edict_t *other,float kick,int damage) {}
void player_die(edict_t *self,edict_t *inflictor,edict_t *attacker,int damage,vec3_t point) {}
int Q_atoi(const char *s) { return atoi(s); }
static void link_mock(edict_t *ent) {}
static int model_mock(const char *name) { return 1; }
static trace_t q_gameabi spawn_trace(const vec3_t s,const vec3_t mins,const vec3_t maxs,
                                    const vec3_t e,edict_t *ignore,int mask) {
 trace_t t={0};t.fraction=.5f;return t;
}
'''
        client = (ROOT / 'src/game/p_client.c').read_text()
        for signature in ('static void InitClientPersistant(', 'void FetchClientEntData(', 'static void PutClientInServer('):
            # Skip the forward declaration of PutClientInServer.
            text = client[client.index(signature, client.index('PutClientInServer\n')):] if signature.startswith('static void Put') else client
            source += extract_function(text, signature)
        source += r'''
int main(void) {
 reset();gi.trace=spawn_trace;gi.linkentity=link_mock;gi.modelindex=model_mock;
 clients[0].pers.weapon=itemlist;clients[0].pers.health=0;
 clients[0].pers.character=(heathen_character_t){3,600,1,1,1};
 // The old co-op snapshot intentionally predates every XP award and skill.
 clients[0].resp.coop_respawn.weapon=itemlist;clients[0].resp.coop_respawn.health=100;
 clients[0].resp.coop_respawn.character=(heathen_character_t){1,0,0,0,0};
 heathen_character_t expected=clients[0].pers.character;
 PutClientInServer(&edicts[1]);
 assert(!memcmp(&expected,&clients[0].pers.character,sizeof(expected)));
 assert(!memcmp(&expected,&clients[0].resp.coop_respawn.character,sizeof(expected)));
 assert(edicts[1].health==100 && !clients[0].melee_attack.active);
 // A fresh initialization must not inherit an old occupant's character.
 InitClientPersistant(&clients[0]);
 assert(clients[0].pers.character.class_id==1 && !clients[0].pers.character.xp);
 return 0;
}
'''
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_real_damage_death_awards_once_and_skill_damage_is_authoritative(self):
        # Reuse the existing real-T_Damage assembly, replacing only the isolated
        # progression stubs with the actual module and this focused main.
        def compile_progression(source, client=False):
            for name in ('int G_CharacterSwordDamage(', 'int G_CharacterIncomingDamage(',
                         'int G_CharacterParryFrames(', 'void G_CharacterKilled('):
                source = source.replace(extract_function(source, name), '')
            source = source[:source.index('int main(void)')]
            source = source.replace('queries++; t.fraction = 1; VectorCopy(end, t.endpos);',
                                    'queries++; t.fraction = 1; VectorCopy(end, t.endpos);\n    if (mask==MASK_SOLID) return t;')
            source += '\nstatic cvar_t progression={.value=1};\ncvar_t *g_progression=&progression;\n'
            source += (ROOT / 'src/game/g_character.c').read_text().replace('#include "g_local.h"', '')
            source += r'''
int main(void) {
 reset();edict_t *e=spawn();sword_contact=e;
 for(int kill=0;kill<2;kill++) {
  for(int i=0;i<6;i++)swing(&edicts[1+i%2]);
  assert(!e->inuse && clients[0].pers.character.xp==50*(kill+1));
  assert(clients[1].pers.character.xp==50*(kill+1));
  if(!kill){e=spawn();sword_contact=e;}
 }
 assert(clients[0].ps.stats[STAT_HEATHEN_LEVEL]==2 && clients[0].ps.stats[STAT_HEATHEN_POINTS]==1);
 clients[0].pers.character.might=1;e=spawn();sword_contact=e;
 swing(&edicts[1]);assert(e->health==123);
 swing(&edicts[2]);assert(e->health==98); // Other player's rank remains zero.
 G_FreeEdict(e);assert(clients[0].pers.character.xp==100);
 return 0;
}
'''
            self.compile_run(source)
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compile_progression
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_loaded_existing_connections_begin_without_connect_and_character_actions_work(self):
        source = character_harness().split('int main(void)')[0]
        source += r"""
static cvar_t zero;
cvar_t *deathmatch=&zero;
static void ClientBeginDeathmatch(edict_t *ent) { assert(false); }
static void InitClientResp(gclient_t *client) { assert(false); }
static void PutClientInServer(edict_t *ent) { assert(false); }
void G_InitEdict(edict_t *ent) { assert(false); }
void MoveClientToIntermission(edict_t *ent) { assert(false); }
void ClientEndServerFrame(edict_t *ent) { G_UpdateCharacter(ent); }
static void broadcast(int priority,const char *fmt,...) {}
static void write_int(int value) {}
static void multicast(const vec3_t origin,multicast_t to) {}
"""
        source += extract_function((ROOT / 'src/game/p_client.c').read_text(), 'void ClientBegin(')
        source += r"""
int main(void) {
 reset();gi.bprintf=broadcast;gi.WriteByte=write_int;gi.WriteShort=write_int;gi.multicast=multicast;
 clients[0].pers.character=(heathen_character_t){3,100,0,0,0};
 clients[1].pers.character=(heathen_character_t){2,200,0,0,1};
 // ReadLevel marks game clients unconnected. The existing engine connections
 // resume through Begin, not through another ClientConnect call.
 clients[0].pers.connected=clients[1].pers.connected=false;
 arguments=2;words[1]="status";G_CharacterCommand(&edicts[1]);assert(!notices);
 vec3_t position;VectorCopy(edicts[1].s.origin,position);
 ClientBegin(&edicts[1]);ClientBegin(&edicts[2]);
 assert(clients[0].pers.connected && clients[1].pers.connected);
 assert(VectorCompare(edicts[1].s.origin,position) && clients[0].pers.character.xp==100);
 assert(clients[1].pers.character.xp==200 && clients[1].pers.character.technique==1);
 G_CharacterCommand(&edicts[1]);assert(strstr(last_notice,"Mage - level 2"));
 command("skill","technique");assert(clients[0].pers.character.technique==1);
 command("skill","might");assert(!clients[0].pers.character.might && strstr(last_notice,"No free skill points"));
 command("class","rogue");assert(clients[0].pers.character.class_id==3 && strstr(last_notice,"Class locked"));
 command("class","mage");assert(strstr(last_notice,"Mage - level 2")); // Idempotent current class.
 G_CharacterKilled(&edicts[11],&edicts[1]);
 assert(clients[0].pers.character.xp==150 && clients[1].pers.character.xp==250);
 return 0;
}
"""
        self.compile_run(source)

    def test_server_dispatch_save_version_ownership_and_no_userinfo_identity(self):
        save = (ROOT / 'src/game/g_save.c').read_text()
        self.assertIn('#define SAVE_VERSION    9', save)
        self.assertIn('#define SAVE_VERSION    0x101', save)
        for field in ('class_id', 'xp', 'might', 'fortitude', 'technique'):
            self.assertIn('I(pers.character.' + field + ')', save)
        read = extract_function(save, 'void ReadGame(')
        self.assertLess(read.index('i != SAVE_VERSION'), read.index('read_fields(f, gamefields'))
        self.assertIn('G_ValidateCharacter(&game.clients[i].pers.character);', read)
        client = (ROOT / 'src/game/p_client.c').read_text()
        disconnect = extract_function(client, 'void ClientDisconnect(')
        self.assertIn('memset(&ent->client->pers.character, 0,', disconnect)
        info = extract_function(client, 'void ClientUserinfoChanged(')
        self.assertNotIn('character', info)
        module = (ROOT / 'src/game/g_character.c').read_text()
        for forbidden in ('Info_ValueForKey', 'fopen(', 'Cvar_Set', 'gi.cvar_set', 'pmove =', '->health ='):
            self.assertNotIn(forbidden, module)
        self.assertIn('gi.cvar("g_progression", "0", 0)', (ROOT / 'src/game/g_main.c').read_text())
        self.assertIn('G_CharacterKilled(targ, attacker)', (ROOT / 'src/game/g_combat.c').read_text())
        self.assertIn('cmd character skill might', (ROOT / 'mygame/q2pro.menu').read_text())
        self.assertIn('g_progression 1', (ROOT / 'game.fgd').read_text())


if __name__ == '__main__':
    unittest.main()
