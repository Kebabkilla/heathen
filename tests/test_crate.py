"""Static original prop conversion/registry/staging and production spawn checks."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import import_crate as crate
import blender_export_crate as exporter
from test_import_texture import png
from test_static_model import mesh
from test_camera_shoulder import extract_function
import test_camera_aim


def fixture_mesh():
    result=mesh()
    result['purpose']='heathen-static-crate'
    for c,p in zip(result['triangles'][0],((-16,-16,0),(16,-16,0),(-16,16,32))):
        c['position']=list(p)
    return result


class CrateTests(unittest.TestCase):
    compile_run=test_camera_aim.CameraAimTests.compile_run

    def test_blender_exchange_normalization_units_and_rejection(self):
        points = fixture_mesh()['triangles']
        for triangle in points:
            for c in triangle:
                c['position'] = [v/16+10 for v in c['position']]
        # Fixture has equal XYZ spans, with a translated center; fitted result
        # matches the game's fixed collider regardless of Blender unit scale.
        exporter.normalize_crate(points)
        self.assertEqual([c['position'] for c in points[0]],
                         [[-16,-16,0],[16,-16,0],[-16,16,32]])
        for c in points[0]:self.assertAlmostEqual(sum(v*v for v in c['normal']),1)
        points[0][1]['position'][0] = 80
        with self.assertRaisesRegex(RuntimeError,'equal XYZ'):
            exporter.normalize_crate(points)

    def test_conversion_paths_skin_sizes_bounds_and_source_preservation(self):
        source=json.dumps(fixture_mesh()).encode()
        for size in (128,256,512,1024):
            skin=png(size,size,channels=3,pixels=bytes((150,100,50))*(size*size))
            output=crate.convert(source,skin)
            header=struct.unpack_from('<17I',output['model.md2'])
            self.assertEqual(header[2:4],(size,size))
            self.assertEqual(header[-1],len(output['model.md2']))
            self.assertEqual(output['model.md2'][68:132].rstrip(b'\0'),b'models/heathen_crate/skin.tga')
            self.assertEqual(len(output['skin.tga']),18+size*size*3)
        bad=fixture_mesh();bad['triangles'][0][0]['position'][0]=-17
        with self.assertRaisesRegex(RuntimeError,'bounds'):
            crate.convert(json.dumps(bad),skin)
        bad=fixture_mesh();bad['purpose']='sword'
        with self.assertRaisesRegex(RuntimeError,'crate exchange'):
            crate.convert(json.dumps(bad),skin)
        with self.assertRaises(RuntimeError):crate.convert(source,b'not png')

    def test_registry_no_overwrite_tamper_regeneration_and_staging(self):
        from test_runtime_tools import StagingTests
        import stage_runtime
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root;game=root/'mygame'
            source=root/'crate.mesh.json';skin=root/'crate.png'
            data=json.dumps(fixture_mesh()).encode();source.write_bytes(data)
            pixels=png(128,128,channels=3,pixels=bytes((150,100,50))*(128*128));skin.write_bytes(pixels)
            destination=crate.import_crate(source,skin,'Original artist','Original mesh and texture',game)
            registered=crate.registered_crate(game)
            self.assertEqual(source.read_bytes(),data)
            self.assertEqual(skin.read_bytes(),pixels)
            with self.assertRaisesRegex(RuntimeError,'already exists'):
                crate.import_crate(source,skin,'a','b',game)
            staged=stage_runtime.stage_runtime(root,'build-runtime-crate')
            for name,data in registered[1].items():
                self.assertEqual((staged/'mygame'/crate.SLOT/name).read_bytes(),data)
            self.assertFalse((staged/'mygame'/crate.SLOT/'mesh.json').exists())
            self.assertFalse((staged/'mygame'/crate.SLOT/'skin.png').exists())
            manifest=json.loads((staged/'manifest.json').read_text())
            self.assertEqual(manifest['crate'],registered[0])
            changed=bytearray((destination/'model.md2').read_bytes());changed[-8]^=1
            (destination/'model.md2').write_bytes(changed)
            receipt=json.loads((destination/'receipt.json').read_text())
            receipt['files']['model.md2']=hashlib.sha256(changed).hexdigest()
            (destination/'receipt.json').write_text(json.dumps(receipt))
            with self.assertRaisesRegex(RuntimeError,'validated sources'):
                crate.registered_crate(game)
            with self.assertRaises(RuntimeError):stage_runtime.stage_runtime(root,'build-runtime-bad-crate')
            self.assertFalse((root/'build-runtime-bad-crate').exists())
        finally:fixture.doCleanups()

    def test_missing_import_is_optional_invalid_inputs_publish_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            game=Path(directory)/'mygame'
            self.assertIsNone(crate.registered_crate(game))
            source=Path(directory)/'mesh.json';source.write_text('{}')
            skin=Path(directory)/'skin.png';skin.write_bytes(b'bad')
            with self.assertRaises(RuntimeError):crate.import_crate(source,skin,'a','b',game)
            self.assertFalse((game/crate.IMPORTED).exists())
            with self.assertRaises(RuntimeError):crate.import_crate(source,skin,'','b',game)
            link=Path(directory)/'linked';link.symlink_to(Path(directory),target_is_directory=True)
            with self.assertRaises(RuntimeError):crate.registered_crate(link/'mygame')

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_spawn_fixed_path_authoritative_solid_and_yaw_bounds(self):
        function=extract_function((ROOT/'src/game/g_misc.c').read_text(),'void SP_misc_heathen_crate(')
        source='#include "'+str(ROOT/'src/game/g_local.h')+'"\n#include <assert.h>\n'
        source+='''
game_import_t gi;
static int links;
static int model(const char *path) { assert(!strcmp(path,"models/heathen_crate/model.md2"));return 7; }
static void link_model(edict_t *e) { assert(e->solid==SOLID_BBOX);links++; }
'''+function+'''
int main(void) {
 gi.modelindex=model;gi.linkentity=link_model;
 for(int i=0;i<3;i++) {
  edict_t ent={0};ent.s.angles[YAW]=i*45;ent.s.angles[PITCH]=30;
  SP_misc_heathen_crate(&ent);
  assert(ent.s.modelindex==7 && ent.movetype==MOVETYPE_NONE && ent.takedamage==DAMAGE_NO);
  assert(!ent.s.angles[PITCH] && !ent.s.angles[ROLL]);
  assert(ent.mins[2]==0 && ent.maxs[2]==32 && !ent.think && !ent.touch && !ent.die);
  assert(ent.mins[0]==-ent.maxs[0] && ent.maxs[0]>=15.99f && ent.maxs[0]<22.63f);
  if(i!=1) assert(fabsf(ent.maxs[0]-16)<.001f);
 }
 assert(links==3);return 0;
}
'''
        self.compile_run(source)
        self.assertIn('{ "misc_heathen_crate", SP_misc_heathen_crate }',(ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn('= misc_heathen_crate :',(ROOT/'game.fgd').read_text())


if __name__=='__main__':unittest.main()
