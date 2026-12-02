"""Split asset equivalence and actual client draw helper with mocked renderer."""
from collections import Counter
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import generate_runtime


def frame_vertices(data, frame):
    h = struct.unpack_from('<17I', data)
    offset = h[14] + frame * h[4]
    transform = struct.unpack_from('<6f', data, offset)
    result = []
    for i in range(h[6]):
        v = struct.unpack_from('<4B', data, offset + 40 + i * 4)
        result.append(tuple(v[j] * transform[j] + transform[j + 3] for j in range(3)) + (v[3],))
    return result


class SplitBodyTests(unittest.TestCase):
    def test_split_matches_original_every_pose_with_hard_normals(self):
        with tempfile.TemporaryDirectory() as directory:
            files = generate_runtime.generate_runtime_assets(directory)
            root = Path(directory)
            full = (root / 'players/male/tris.md2').read_bytes()
            upper = (root / 'players/heathen_preview/upper.md2').read_bytes()
            lower = (root / 'players/heathen_preview/lower.md2').read_bytes()
            self.assertIn('players/heathen_preview/upper.md2', files)
        for data, count, tris in ((upper, 96, 48), (lower, 48, 24)):
            h = struct.unpack_from('<17I', data)
            self.assertEqual((h[6], h[8], h[10], h[16]), (count, tris, 198, len(data)))
            self.assertEqual(data[h[11]:h[11]+64].split(b'\0')[0], b'players/male/grunt.pcx')
            for offset in range(h[13], h[14], 12):
                indices = struct.unpack_from('<6H', data, offset)
                self.assertTrue(all(i < count for i in indices[:3]))
                self.assertTrue(all(i < 4 for i in indices[3:]))
        for frame in range(198):
            original = frame_vertices(full, frame)
            u, l = frame_vertices(upper, frame), frame_vertices(lower, frame)
            self.assertEqual(Counter(u + l), Counter(original))
            self.assertEqual(l, original[48:96])
            self.assertEqual(u, original[:48] + original[96:])
            # Torso and legs meet at the same waist plane for stand and crouch.
            waist = -17 if 135 <= frame <= 177 else -10
            self.assertEqual(min(v[2] for v in u[:24]), waist)
            # Walking lifts one leg at most two units; the other retains contact.
            self.assertEqual(min(max(v[2] for v in l[i:i+24]) for i in (0, 24)), waist)

    def test_scope_default_and_refresh_reset(self):
        main = (ROOT / 'src/client/main.c').read_text()
        self.assertIn('Cvar_Get("cl_splitbodypreview", "0", 0)', main)
        precache = (ROOT / 'src/client/precache.c').read_text()
        prep = extract_function(precache, 'void CL_PrepRefresh(void)')
        self.assertIn('cl.splitBodyRegistered = false;', prep)
        self.assertIn('cl.splitBodyBase = cl.splitBodyUpper = cl.splitBodyLower = 0;', prep)
        source = (ROOT / 'src/client/entities.c').read_text()
        packet = extract_function(source, 'static void CL_AddPacketEntities(void)')
        self.assertIn('CL_CacheSwordOwner(&ent, s1->number);', packet)
        self.assertIn('memset(cl.swordOwnerDrawValid, 0, sizeof(cl.swordOwnerDrawValid));', packet)
        self.assertLess(packet.index('custom_alpha *= cl.thirdPersonAlpha;'), packet.index('CL_AddSplitBodyPreview(&ent'))
        for config in (ROOT / 'mygame').glob('*.cfg'):
            self.assertEqual('set cl_splitbodypreview 1' in config.read_text(), config.name == 'heathen-client-test.cfg')

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_helper_copies_render_state_and_falls_back(self):
        source = (ROOT / 'src/client/entities.c').read_text()
        function = extract_function(source, 'static void CL_CacheSwordOwner(') + '\n' + extract_function(source, 'static void CL_ApplyLegMotionFrames(') + '\n' + extract_function(source, 'static bool CL_AddSplitBodyPreview(')
        harness = '#include "' + (ROOT / 'src/client/client.h').as_posix() + '"\n#include <assert.h>\n' + '''
client_state_t cl;
static cvar_t enabled;
cvar_t *cl_splitbodypreview = &enabled;
static cvar_t legmotion;
cvar_t *cl_legmotionpreview = &legmotion;
static entity_t draws[2];
static int registrations, drawcount;
static bool missing, missingdirectional;
qhandle_t R_RegisterModel(const char *name) {
 registrations++;
 if (!strcmp(name,"players/heathen_preview/legs4.md2")) return missingdirectional ? 0 : 14;
 if (!strcmp(name,"players/male/tris.md2")) return 11;
 if (!strcmp(name,"players/heathen_preview/upper.md2")) return 12;
 assert(!strcmp(name,"players/heathen_preview/lower.md2"));
 return missing ? 0 : 13;
}
void V_AddEntity(const entity_t *ent) { assert(drawcount<2); draws[drawcount++]=*ent; }
''' + function + '''
int main(void) {
 entity_t ent={0}, before, expected;
 ent.model=11; ent.skin=5; ent.frame=42; ent.oldframe=41; ent.backlerp=0.4f;
 ent.alpha=0.25f; ent.flags=RF_TRANSLUCENT; ent.scale=1.25f;
 VectorSet(ent.origin,10,20,30); VectorSet(ent.oldorigin,9,19,29);
 VectorSet(ent.angles,20,90,5);
 before=ent;
 cl.frame.clientNum=0; cl.thirdPersonView=true;
 cl.bodyTurnValid=true; cl.bodyTurnYaw=90; cl.playerEntityAngles[YAW]=120;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(!registrations && !drawcount);
 enabled.integer=1;
 assert(!CL_AddSplitBodyPreview(&ent,2,MODELINDEX_PLAYER,0));
 assert(!CL_AddSplitBodyPreview(&ent,1,1,0));
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,EF_COLOR_SHELL));
 assert(!registrations && !drawcount);
 cl.thirdPersonView=false;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 cl.thirdPersonView=true; cl.bodyTurnValid=false;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 cl.bodyTurnValid=true;
 assert(CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(registrations==3 && drawcount==2);
 expected=ent; expected.model=13; VectorSet(expected.angles,0,90,0);
 assert(!memcmp(&expected,&draws[0],sizeof(expected)));
 expected.model=12; expected.angles[YAW]=120; expected.angles[PITCH]=ent.angles[PITCH];
 assert(!memcmp(&expected,&draws[1],sizeof(expected)));
 assert(cl.swordOwnerDrawValid[0] && !memcmp(&expected,&cl.swordOwnerDraw[0],sizeof(expected)));
 assert(!memcmp(&before,&ent,sizeof(ent))); // caller never mutated
 drawcount=0;
 ent.oldframe=ent.frame; // stepped pose copies remain stepped
 assert(CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(registrations==3 && draws[0].oldframe==42 && draws[1].oldframe==42);
 drawcount=0;
 ent.model=99; assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.model=11; ent.frame=198; assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.frame=42; ent.oldframe=-1; assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.oldframe=41; ent.flags=RF_BEAM;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.flags=RF_USE_DISGUISE;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.flags=RF_SHELL_RED;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 ent.flags=0; missing=true; cl.splitBodyRegistered=false;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 int calls=registrations;
 assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(registrations==calls && drawcount==0); // no per-frame missing registrations
 enabled.integer=0; assert(!CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 // Directional lower frames must never contaminate upper animation.
 enabled.integer=legmotion.integer=1; missing=false;
 memset(&cl,0,sizeof(cl)); cl.bodyTurnValid=cl.thirdPersonView=true;
 cl.legMotionActive=true; cl.legMotionBank=3;
 ent=before; drawcount=0;
 assert(CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(draws[0].model==14 && draws[0].frame==42+594 && draws[0].oldframe==41+594);
 assert(draws[1].model==12 && draws[1].frame==42 && draws[1].oldframe==41);
 assert(draws[0].alpha==ent.alpha && draws[0].backlerp==ent.backlerp);
 cl.legMotionActive=false; drawcount=0;
 assert(CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(draws[0].frame==0 && draws[0].oldframe==0 && draws[1].frame==42);
 cl.legMotionRegistered=false; missingdirectional=true; drawcount=0;
 assert(CL_AddSplitBodyPreview(&ent,1,MODELINDEX_PLAYER,0));
 assert(draws[0].model==13 && draws[0].frame==42); // original split fallback
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.c').write_text(harness)
            build = subprocess.run([shutil.which('cc'), '-std=c11', '-fms-extensions',
                                    '-DUSE_CLIENT=1', '-DUSE_' + sys.byteorder.upper() + '_ENDIAN=1',
                                    '-I', str(ROOT / 'inc'), str(path / 'test.c'), '-lm', '-o', str(path / 'test')],
                                   capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
