"""Server-owned planning baseline; no snapshot transport or remote rendering."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class ServerPoseTests(unittest.TestCase):
    def test_scope_shared_math_and_lifecycle(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_posecheck", "0", 0)', main)
        source = (ROOT / 'src/game/p_view.c').read_text()
        update = extract_function(source, 'static void G_UpdatePlayerPose(')
        for forbidden in ('gi.trace', 'gi.Write', 'gi.unicast', 'T_Damage',
                          'ent->s.angles[', 'client->v_angle[YAW] =', 'ps.stats['):
            self.assertNotIn(forbidden, update)
        self.assertIn('ent->velocity[0]', update)
        self.assertIn('ent->groundentity != NULL', update)
        flow = extract_function(source, 'void ClientEndServerFrame(')
        self.assertLess(flow.index('P_WorldEffects();'), flow.index('G_UpdatePlayerPose(ent);'))
        self.assertLess(flow.index('G_UpdatePlayerPose(ent);'), flow.index('G_SetClientFrame(ent);'))
        self.assertIn('current_client->pose.valid = false;', flow)
        client = (ROOT / 'src/client/entities.c').read_text()
        self.assertIn('PlayerPose_Turn(body, aim, moving, seconds)', client)
        self.assertIn('PlayerPose_LegTarget(aim, vx, vy, bank)', client)
        command = (ROOT / 'src/game/g_cmds.c').read_text()
        dispatch = extract_function(command, 'void ClientCommand(')
        self.assertIn('Cmd_PoseCheck_f(ent);', dispatch)
        self.assertLess(dispatch.index('if (level.intermission_framenum)'), dispatch.index('Cmd_PoseCheck_f(ent);'))
        report = extract_function(command, 'static void Cmd_PoseCheck_f(')
        for forbidden in ('gi.argv(', 'gi.args(', 'gi.Write', 'gi.multicast', 'gi.unicast', 'gi.trace', 'G_UpdatePlayerPose('):
            self.assertNotIn(forbidden, report)
        self.assertIn('gi.argc() != 1', report)
        self.assertIn('BASE_FRAMERATE', report)
        self.assertEqual(report.count('gi.cprintf('), report.count('gi.cprintf(ent, PRINT_HIGH,'))
        save = (ROOT / 'src/game/g_save.c').read_text()
        self.assertIn('memset(&game.clients[i].pose, 0, sizeof(game.clients[i].pose));', save)
        self.assertIn('memset(&ent->client->pose, 0, sizeof(ent->client->pose));', save)
        table = save.split('static const save_field_t clientfields[] = {')[1].split('};', 1)[0]
        self.assertNotIn('pose', table)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('g_posecheck', path.read_text())

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_update_and_requester_only_report(self):
        source = (ROOT / 'src/game/p_view.c').read_text()
        command = (ROOT / 'src/game/g_cmds.c').read_text()
        code = '#include "' + (ROOT / 'src/game/g_local.h').as_posix() + '"\n#include <assert.h>\n#include <stdarg.h>\n' + '''
static edict_t edicts[3];
edict_t *g_edicts=edicts;
static gclient_t clients[2];
game_import_t gi;
level_locals_t level;
game_locals_t game;
static cvar_t enabled;
cvar_t *g_posecheck=&enabled;
static cvar_t broadcast;
cvar_t *g_posebroadcast=&broadcast;
static char output[8192];
static int argc_value=1;
static int mock_argc(void) { return argc_value; }
static void mock_print(edict_t *ent,int priority,const char *format,...) {
 assert(ent==&edicts[1] && priority==PRINT_HIGH);
 va_list args; va_start(args,format);
 size_t used=strlen(output);
 int count=vsnprintf(output+used,sizeof(output)-used,format,args);
 va_end(args); assert(count>=0 && (size_t)count<sizeof(output)-used);
}
''' + extract_function(source, 'static void G_UpdatePlayerPose(') + '\n' + extract_function(command, 'static void Cmd_PoseCheck_f(') + '''
static void near(float a,float b) { assert(fabsf(a-b)<0.01f); }
static void reset(void) {
 memset(edicts,0,sizeof(edicts)); memset(clients,0,sizeof(clients));
 memset(&level,0,sizeof(level)); enabled.value=1; argc_value=1; output[0]=0;
 level.framenum=1; game.maxclients=2;
 gi.argc=mock_argc; gi.cprintf=mock_print;
 for(int i=0;i<2;i++) {
  edicts[i+1].inuse=true; edicts[i+1].health=100;
  edicts[i+1].s.modelindex=MODELINDEX_PLAYER;
  edicts[i+1].client=&clients[i]; edicts[i+1].groundentity=&edicts[0];
  clients[i].pers.connected=true; clients[i].v_angle[YAW]=10+i*180;
  clients[i].ps.pmove.pm_type=PM_NORMAL;
 }
}
int main(void) {
 reset();
 entity_state_t original=edicts[1].s;
 player_state_t ps=clients[0].ps;
 G_UpdatePlayerPose(&edicts[1]);
 assert(clients[0].pose.valid && clients[0].pose.grounded && !clients[0].pose.moving);
 near(clients[0].pose.lower_yaw,10);
 assert(!memcmp(&original,&edicts[1].s,sizeof(original)));
 assert(!memcmp(&ps,&clients[0].ps,sizeof(ps)));
 level.framenum++; clients[0].v_angle[YAW]=40;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,10);
 level.framenum++; clients[0].v_angle[YAW]=100;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,28);
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,28); // same tick
 level.framenum++; clients[0].v_angle[YAW]=0;
 VectorSet(edicts[1].velocity,100,100,999);
 G_UpdatePlayerPose(&edicts[1]);
 assert(clients[0].pose.bank==0 && clients[0].pose.moving);
 near(clients[0].pose.lower_yaw,45); near(clients[0].pose.speed,sqrtf(20000));
 near(clients[0].v_angle[YAW],0);
 server_pose_t first=clients[0].pose;
 G_UpdatePlayerPose(&edicts[2]);
 assert(!memcmp(&first,&clients[0].pose,sizeof(first))); // per-player isolation
 near(clients[1].pose.aim_yaw,190); near(clients[1].pose.lower_yaw,190);
 level.framenum++; VectorSet(edicts[1].velocity,0,100,0);
 G_UpdatePlayerPose(&edicts[1]); assert(clients[0].pose.bank==2); near(clients[0].pose.lower_yaw,9);
 level.framenum++; VectorSet(edicts[1].velocity,-100,0,0);
 G_UpdatePlayerPose(&edicts[1]); assert(clients[0].pose.bank==1); near(clients[0].pose.lower_yaw,0);
 level.framenum++; VectorSet(edicts[1].velocity,0,-100,0);
 clients[0].ps.pmove.pm_flags|=PMF_DUCKED;
 G_UpdatePlayerPose(&edicts[1]); assert(clients[0].pose.bank==3 && clients[0].pose.crouched);
 level.framenum++; edicts[1].groundentity=NULL;
 G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.moving && clients[0].pose.bank==0);
 level.framenum+=2; clients[0].v_angle[YAW]=80;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,80); // skipped tick
 level.framenum--; clients[0].v_angle[YAW]=90;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,90); // rewind
 level.framenum++; clients[0].v_angle[YAW]=120; edicts[1].s.origin[0]=129;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,120);
 level.framenum++; clients[0].v_angle[YAW]=150; clients[0].respawn_framenum++;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,150);
 level.framenum++; clients[0].v_angle[YAW]=180; edicts[1].s.event=EV_PLAYER_TELEPORT;
 G_UpdatePlayerPose(&edicts[1]); near(clients[0].pose.lower_yaw,180);
 enabled.value=0; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 enabled.value=1; G_UpdatePlayerPose(&edicts[1]); assert(clients[0].pose.valid);
 edicts[1].health=0; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); clients[0].resp.spectator=true; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); level.intermission_framenum=1; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); clients[0].ps.pmove.pm_type=PM_SPECTATOR; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); clients[0].v_angle[YAW]=NAN; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); edicts[1].velocity[0]=INFINITY; G_UpdatePlayerPose(&edicts[1]); assert(!clients[0].pose.valid);
 reset(); enabled.value=0; Cmd_PoseCheck_f(&edicts[1]); assert(strstr(output,"host must set"));
 enabled.value=1; output[0]=0; argc_value=2;
 Cmd_PoseCheck_f(&edicts[1]); assert(strstr(output,"Usage:") && !clients[0].pose_reported);
 argc_value=1;output[0]=0;
 G_UpdatePlayerPose(&edicts[1]);G_UpdatePlayerPose(&edicts[2]);
 Cmd_PoseCheck_f(&edicts[1]);
 assert(strstr(output,"PLAN ONLY") && strstr(output,"slot=1") && strstr(output,"slot=2"));
 assert(strstr(output,"aim=190.0"));
 output[0]=0; Cmd_PoseCheck_f(&edicts[1]);assert(!output[0]); // per-requester throttle
 level.framenum+=BASE_FRAMERATE;
 Cmd_PoseCheck_f(&edicts[1]);assert(strstr(output,"pose unavailable/inactive"));
 level.framenum=0; output[0]=0;
 Cmd_PoseCheck_f(&edicts[1]);assert(strstr(output,"SERVER POSE CHECK")); // rewind resets throttle
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory); (path / 'test.c').write_text(code)
            build = subprocess.run([shutil.which('cc'), '-std=c11', '-fms-extensions', '-DUSE_PROTOCOL_EXTENSIONS=1',
                                    '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                                    str(path / 'test.c'), '-lm', '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
