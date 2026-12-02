"""Private v1 codec, capability-gated publisher, receiver and observer draw."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class RemotePoseTests(unittest.TestCase):
    def compile_run(self, source, client=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory); (path / 'test.c').write_text(source)
            build = subprocess.run([shutil.which('cc'), '-std=c11', '-fms-extensions',
                                    '-DUSE_CLIENT=' + ('1' if client else '0'), '-DUSE_PROTOCOL_EXTENSIONS=1',
                                    '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1', '-I', str(ROOT / 'inc'),
                                    str(path / 'test.c'), '-lm', '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_opt_in_stream_and_lifecycle_scope(self):
        main = (ROOT / 'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_posebroadcast", "0", 0)', main)
        flow = extract_function(main, 'static void ClientEndServerFrames(')
        self.assertLess(flow.index('ClientEndServerFrame(ent);'), flow.index('G_SendPlayerPoses();'))
        publish = extract_function(main, 'static void G_SendPlayerPoses(')
        self.assertIn('pose_subscribed', publish)
        self.assertIn('gi.inPVS', publish)
        self.assertIn('gi.unicast(viewer, false)', publish)
        self.assertNotIn('gi.multicast', publish)
        self.assertNotIn('gi.WriteString', publish)
        client = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('{ "posefollow", CL_PoseFollow_f }', client)
        request = extract_function(client, 'static void CL_PoseFollow_f(')
        self.assertIn('cls.state != ca_active || cls.demo.playback', request)
        self.assertIn('"posecap 1" : "posecap 0"', request)
        self.assertNotIn('Cvar_Set', request)
        parse = (ROOT / 'src/client/parse.c').read_text()
        live = extract_function(parse, 'void CL_ParseServerMessage(')
        case = live.split('case svc_heathen_pose:')[1].split('case svc_nop:')[0]
        self.assertIn('continue;', case)  # Do not record/forward custom data to demos/GTV.
        self.assertIn('case svc_heathen_pose:', extract_function(parse, 'bool CL_SeekDemoMessage('))
        mvd = extract_function((ROOT / 'src/server/mvd.c').read_text(), 'void SV_MvdUnicast(')
        self.assertIn('msg_write.data[0] == svc_heathen_pose', mvd)
        self.assertLess(mvd.index('svc_heathen_pose'), mvd.index('filter_unicast_data'))
        save = (ROOT / 'src/game/g_save.c').read_text()
        self.assertIn('game.clients[i].pose_subscribed = false;', save)
        self.assertIn('ent->client->pose_subscribed = false;', save)
        spawn = extract_function((ROOT / 'src/game/p_client.c').read_text(), 'static void PutClientInServer(edict_t *ent)\n{')
        self.assertIn('client->pose_subscribed = pose_subscribed;', spawn)
        spawn_level = (ROOT / 'src/game/g_spawn.c').read_text()
        self.assertIn('game.clients[i].pose_subscribed = false;', spawn_level)
        disconnect = extract_function((ROOT / 'src/game/p_client.c').read_text(), 'void ClientDisconnect(')
        self.assertIn('ent->client->pose_subscribed = false;', disconnect)
        for path in (ROOT / 'mygame').glob('*.cfg'):
            self.assertNotIn('posefollow', path.read_text())
            self.assertEqual('set g_posebroadcast 1' in path.read_text(), path.name == 'heathen-test.cfg')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_capability_and_publisher(self):
        harness = (ROOT / 'tests/remote_pose_server_test.c').read_text().replace(
            '../src/game/g_local.h', (ROOT / 'src/game/g_local.h').as_posix())
        for marker, filename, signature in (
                ('POSE_CAP', 'src/game/g_cmds.c', 'static void Cmd_PoseCap_f('),
                ('POSE_SEND', 'src/game/g_main.c', 'static void G_SendPlayerPoses(')):
            helper = extract_function((ROOT / filename).read_text(), signature)
            if marker == 'POSE_DRAW':
                helper = extract_function((ROOT / filename).read_text(), 'static void CL_CacheSwordOwner(') + '\n' + helper
            harness = harness.replace('/* ' + marker + ' */', helper)
        self.compile_run(harness)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_receiver_and_remote_draw(self):
        harness = (ROOT / 'tests/remote_pose_client_test.c').read_text().replace(
            '../src/client/client.h', (ROOT / 'src/client/client.h').as_posix())
        for marker, filename, signature in (
                ('POSE_PARSE', 'src/client/parse.c', 'static void CL_ParseRemotePoses('),
                ('POSE_FRAMES', 'src/client/entities.c', 'static void CL_ApplyLegMotionFrames('),
                ('POSE_DRAW', 'src/client/entities.c', 'static bool CL_AddRemoteBodyPreview(')):
            helper = extract_function((ROOT / filename).read_text(), signature)
            if marker == 'POSE_DRAW':
                helper = extract_function((ROOT / filename).read_text(), 'static void CL_CacheSwordOwner(') + '\n' + helper
            harness = harness.replace('/* ' + marker + ' */', helper)
        self.compile_run(harness, client=True)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_receiver_fault_sequences_and_clock_wrap(self):
        harness = (ROOT / 'tests/remote_pose_client_test.c').read_text()
        harness = harness[:harness.index('int main(void)')]
        harness += (ROOT / 'tests/remote_pose_fault_test.c').read_text()
        harness = harness.replace('../src/client/client.h',
                                  (ROOT / 'src/client/client.h').as_posix())
        for marker, filename, signature in (
                ('POSE_PARSE', 'src/client/parse.c', 'static void CL_ParseRemotePoses('),
                ('POSE_FRAMES', 'src/client/entities.c', 'static void CL_ApplyLegMotionFrames('),
                ('POSE_DRAW', 'src/client/entities.c', 'static bool CL_AddRemoteBodyPreview(')):
            helper = extract_function((ROOT / filename).read_text(), signature)
            if marker == 'POSE_DRAW':
                helper = extract_function((ROOT / filename).read_text(), 'static void CL_CacheSwordOwner(') + '\n' + helper
            harness = harness.replace('/* ' + marker + ' */', helper)
        self.compile_run(harness, client=True)

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_codec_validation_and_exact_layout(self):
        code = '#include "shared/pose_wire.h"\n#include "common/protocol.h"\n#include <assert.h>\n' + '''
int main(void) {
 pose_wire_batch_t b={0},decoded;
 byte bytes[HEATHEN_POSE_BYTES];
 assert(svc_heathen_pose==HEATHEN_POSE_SVC && svc_heathen_pose<32);
 b.tick=0x12345678; b.count=1;
 b.entries[0].number=2; b.entries[0].yaw=0xabcd; b.entries[0].generation=0x6789;
 b.entries[0].flags=3|HEATHEN_POSE_MOVING|HEATHEN_POSE_GROUND;
 unsigned size=PoseWire_Encode(bytes,&b);
 const byte expected[]={1,0x78,0x56,0x34,0x12,1,2,0,0xcd,0xab,0x89,0x67,15};
 assert(size==sizeof(expected) && !memcmp(bytes,expected,size));
 assert(PoseWire_Decode(&decoded,bytes,size));
 assert(decoded.tick==b.tick && decoded.entries[0].yaw==0xabcd);
 for(unsigned n=0;n<size;n++) assert(!PoseWire_Decode(&decoded,bytes,n));
 assert(!PoseWire_Decode(&decoded,bytes,size+1));
 bytes[0]=2; assert(!PoseWire_Decode(&decoded,bytes,size));bytes[0]=1;
 bytes[6]=bytes[7]=0; assert(!PoseWire_Decode(&decoded,bytes,size));bytes[6]=2;
 bytes[12]=HEATHEN_POSE_MOVING; assert(!PoseWire_Decode(&decoded,bytes,size));
 bytes[12]=0x80; assert(!PoseWire_Decode(&decoded,bytes,size));
 b.count=2; b.entries[1]=b.entries[0];size=PoseWire_Encode(bytes,&b);
 assert(!PoseWire_Decode(&decoded,bytes,size));
 b.count=HEATHEN_POSE_LIMIT;
 for(unsigned i=0;i<b.count;i++) {b.entries[i]=b.entries[0];b.entries[i].number=i+1;}
 size=PoseWire_Encode(bytes,&b);assert(size==HEATHEN_POSE_BYTES);
 assert(PoseWire_Decode(&decoded,bytes,size));
 b.count++;assert(!PoseWire_Encode(bytes,&b));
 b.count=0;b.tick=0;assert(!PoseWire_Encode(bytes,&b));
 b.tick=1;size=PoseWire_Encode(bytes,&b);assert(size==HEATHEN_POSE_HEADER);
 assert(PoseWire_Decode(&decoded,bytes,size) && !decoded.count);
 for(unsigned i=0;i<4;i++)bytes[i+1]=0;assert(!PoseWire_Decode(&decoded,bytes,size));
 assert(PoseWire_Yaw(359,1,50)==0);assert(PoseWire_Yaw(1,359,50)==0);
 assert(PoseWire_Yaw(0,90,999)==90);
 return 0;
}
'''
        self.compile_run(code)
