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
import audit_crate_mesh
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
        for size in (64,128,256,512,1024):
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

    def test_repeating_uvs_keep_signed_tile_offsets_and_do_not_change_atlas_bytes(self):
        import math
        import static_model
        data=fixture_mesh()
        data['triangles'][0][0]['uv']=[.984,-1.971]
        data['triangles'][0][1]['uv']=[1.984,-1.971]
        data['triangles'][0][2]['uv']=[.984,-.971]
        raw=json.dumps(data).encode()
        skin=png(64,64,channels=3,pixels=bytes((150,100,50))*(64*64))
        output=crate.convert(raw,skin)['model.md2']
        header=struct.unpack_from('<17I',output)
        expected=[(math.floor(c['uv'][0]*64),math.floor((1-c['uv'][1])*64))
                  for c in (data['triangles'][0][i] for i in (0,2,1))]
        actual=[struct.unpack_from('<2h',output,header[12]+4*i) for i in range(3)]
        self.assertEqual(actual,expected)
        self.assertEqual(actual[2][0]-actual[0][0],64) # A full tile, not a collapsed edge.
        for i,(u,v) in enumerate(expected):
            # MD2 command stream keeps the same signed/unwrapped coordinates.
            s,t,index=struct.unpack_from('<ffi',output,header[15]+4+i*12)
            self.assertEqual(index,i)
            self.assertAlmostEqual(s,(u+.5)/64)
            self.assertAlmostEqual(t,(v+.5)/64)
        with self.assertRaises(RuntimeError):static_model.validate_mesh(data) # Sword stays atlas-only.
        atlas=fixture_mesh()
        self.assertEqual(crate.convert(json.dumps(atlas),skin)['model.md2'],
                         static_model.encode_md2(atlas,64,64,skin_path=crate.SLOT+'/skin.tga',atlas_sizes=(64,)))
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'crate.json';texture=Path(directory)/'crate.png'
            source.write_bytes(raw);texture.write_bytes(skin)
            report=audit_crate_mesh.audit(source)
            self.assertFalse(report['issues'])
            self.assertEqual(report['repeated_uv_corners'],3)
            destination=crate.import_crate(source,texture,'Original artist','Original test art',Path(directory)/'mygame')
            self.assertEqual(crate.registered_crate(Path(directory)/'mygame')[1]['model.md2'],output)
            self.assertEqual((destination/'mesh.json').read_bytes(),raw)
        for corner in data['triangles'][0]:
            corner['uv']=[corner['uv'][0]-3,corner['uv'][1]+4]
        negative=crate.convert(json.dumps(data),skin)['model.md2']
        h=struct.unpack_from('<17I',negative)
        self.assertTrue(all(c<0 for i in range(3) for c in struct.unpack_from('<2h',negative,h[12]+i*4)))
        data['triangles'][0][0]['uv']=[-8.001,0]
        with self.assertRaisesRegex(RuntimeError,'uv='):crate.convert(json.dumps(data),skin)

    def test_registry_no_overwrite_tamper_regeneration_and_staging(self):
        from test_runtime_tools import StagingTests
        import stage_runtime
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root;game=root/'mygame'
            source=root/'crate.mesh.json';skin=root/'crate.png'
            data=json.dumps(fixture_mesh()).encode();source.write_bytes(data)
            pixels=png(64,64,channels=3,pixels=bytes((150,100,50))*(64*64));skin.write_bytes(pixels)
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

    def test_readonly_audit_and_actionable_field_errors_without_uv_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'crate.mesh.json'
            data=fixture_mesh();data['triangles'][0][1]['uv']=[8.5,-.2]
            raw=json.dumps(data).encode();path.write_bytes(raw)
            result=audit_crate_mesh.audit(path)
            self.assertEqual(result['ranges']['uv'],[[0,8.5],[-.2,1]])
            self.assertTrue(any('triangle 0 corner 1 uv' in i for i in result['issues']))
            self.assertEqual(path.read_bytes(),raw)
            skin=png(64,64,channels=3,pixels=bytes((150,100,50))*(64*64))
            with self.assertRaisesRegex(RuntimeError,'Triangle 0 corner 1 uv='):
                crate.convert(raw,skin)
            for key,value in (('position',[129,0,0]),('normal',[2,0,0]),('uv',[float('nan'),0])):
                bad=fixture_mesh();bad['triangles'][0][0][key]=value
                with self.assertRaisesRegex(RuntimeError,'Triangle 0 corner 0 '+key+'='):
                    crate.convert(json.dumps(bad),skin)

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

    def test_host_enables_extensions_before_first_map_without_changing_engine_default(self):
        config=(ROOT/'mygame/heathen-test.cfg').read_text()
        commands=[line.strip() for line in config.splitlines()
                  if line.strip() and not line.lstrip().startswith('//')]
        self.assertLess(commands.index('set g_protocol_extensions 1'),
                        next(i for i,line in enumerate(commands) if line.startswith('map ')))
        main=(ROOT/'src/game/g_main.c').read_text()
        self.assertIn('gi.cvar("g_protocol_extensions", "0", CVAR_LATCH)',main)
        import stage_runtime
        self.assertIn('set g_protocol_extensions 1',stage_runtime.host_config_for_map(config.encode(),'tpp_sandbox').decode())

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_real_extension_gate_crate_scale_and_entity_packet_packing(self):
        main=(ROOT/'src/game/g_main.c').read_text()
        gate=main[main.index('    // enable protocol extensions if supported'):main.index('    // export our own features')]
        misc=(ROOT/'src/game/g_misc.c').read_text()
        scale=extract_function(misc,'static void SetCrateScale(')
        msg=(ROOT/'src/common/msg.c').read_text()
        pack=msg[msg.index('#define PACK_COORDS(out, in)'):msg.index('void MSG_WriteDeltaEntity(')]
        extension=next(line for line in (ROOT/'src/server/server.h').read_text().splitlines()
                       if line.startswith('#define ENT_EXTENSION('))
        header=(ROOT/'inc/common/msg.h').read_text()
        packet_type=header[header.index('typedef struct {'):header.index('} entity_packed_t;')+len('} entity_packed_t;')]
        source='#include "'+str(ROOT/'src/game/g_local.h')+'"\n#include <assert.h>\n'+packet_type+'\n'
        source+='''
game_locals_t game;
void q_noreturn Com_Error(error_type_t code,const char *fmt,...) { abort(); }
const cs_remap_t cs_remap_new={.extended=true},cs_remap_old={0};
static cvar_t support,enabled;
cvar_t *sv_features=&support,*g_protocol_extensions=&enabled;
static void select_features(void) {
 int features=0;
'''+gate+'''
 assert(!!(features & GMF_PROTOCOL_EXTENSIONS)==game.csr.extended);
}
'''+extension+'\n'+scale+'\n'+pack+'''
int main(void) {
 for(int supported=0;supported<2;supported++) for(int active=0;active<2;active++) {
  support.value=supported?GMF_PROTOCOL_EXTENSIONS:0;enabled.value=active;select_features();
  edict_t crate={0};crate.s.number=1;SetCrateScale(&crate,2);
  bool extended=supported && active;
  assert(crate.x.scale==(extended?2:1));assert(crate.maxs[2]==(extended?64:32));
  entity_packed_t packet={0};MSG_PackEntity(&packet,&crate.s,ENT_EXTENSION(&game.csr,&crate));
  assert(packet.scale==(extended?32:0));
  float client_scale=packet.scale?packet.scale/16.0f:1;
  assert(client_scale==crate.x.scale);
 }
 return 0;
}
'''
        self.compile_run(source)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_save_codec_retains_scale_without_new_save_fields_both_abis(self):
        import test_mage_resources
        def compile_scaled(source,client=False):
            save=(ROOT/'src/game/g_save.c').read_text()
            fields=save[save.index('static const save_field_t entityfields[]'):save.index('static const save_field_t levelfields[]')]
            misc=(ROOT/'src/game/g_misc.c').read_text()
            helpers='\n'.join(extract_function(misc,name) for name in
                ('static void SetCrateScale(', 'void G_RestoreCrateScale('))
            source=source.replace('allocated[4]','allocated[32]').replace('allocation_count<4','allocation_count<32')
            source=source.replace('int main(void) {',fields+'\n'+helpers+'\nint main(void) {',1)
            source=source.replace('assert(!game.clients[0].mage_resource_tick','''
 bool extended_before=game.csr.extended;game.csr.extended=true;
 for(int half=1;half<=8;half++) for(int mode=0;mode<2;mode++) {
  edict_t prop={0},loaded={0};prop.classname="misc_heathen_crate";
  SetCrateScale(&prop,half*.5f);prop.s.modelindex=77;prop.spawnflags=mode;prop.solid=mode?SOLID_NOT:SOLID_BBOX;
  FILE *level_file=tmpfile();assert(level_file);write_fields(level_file,entityfields,&prop);rewind(level_file);
  read_fields(level_file,entityfields,&loaded);fclose(level_file);
  assert(!loaded.x.scale);G_RestoreCrateScale(&loaded);
  assert(loaded.x.scale==half*.5f && loaded.maxs[2]==prop.maxs[2]);
  assert(loaded.s.modelindex==77 && loaded.solid==prop.solid && loaded.spawnflags==mode && !loaded.think);
 }
 game.csr.extended=extended_before;
 assert(!game.clients[0].mage_resource_tick''',1)
            self.compile_run(source)
        test=test_mage_resources.MageResourceTests('test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis')
        test.compile_run=compile_scaled
        test.test_actual_readgame_previous_migration_new_roundtrip_and_version_rejection_both_abis()

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_spawn_fixed_path_authoritative_solid_and_yaw_bounds(self):
        misc=(ROOT/'src/game/g_misc.c').read_text()
        functions='\n'.join(extract_function(misc,name) for name in
            ('static void SetCrateScale(', 'void SP_misc_heathen_crate(', 'void G_RestoreCrateScale('))
        messages=(ROOT/'inc/common/msg.h').read_text()
        functions='\n'.join(extract_function(messages,name) for name in
            ('static inline uint32_t MSG_PackSolid32_Ver1(', 'static inline uint32_t MSG_PackSolid32_Ver2(',
             'static inline void MSG_UnpackSolid32_Ver1(', 'static inline void MSG_UnpackSolid32_Ver2('))+'\n'+functions
        source='#include "'+str(ROOT/'src/game/g_local.h')+'"\n#include <assert.h>\n'
        source+='''
game_import_t gi;
game_locals_t game;
spawn_temp_t st;
static int links;
static int model(const char *path) { assert(!strcmp(path,"models/heathen_crate/model.md2"));return 7; }
static void link_model(edict_t *e) { assert(e->solid==SOLID_BBOX);links++; }
'''+functions+'''
int main(void) {
 gi.modelindex=model;gi.linkentity=link_model;game.csr.extended=true;
 float requested[]={0,0.5f,1,1.5f,2,3,4,100,-1,NAN,INFINITY};
 float expected[]={1,0.5f,1,1.5f,2,3,4,4,1,1,1};
 for(int k=0;k<q_countof(requested);k++) for(int i=0;i<3;i++) {
  edict_t ent={0};ent.s.angles[YAW]=i*45;ent.s.angles[PITCH]=30;
  st.crate_scale=requested[k];SP_misc_heathen_crate(&ent);
  float scale=expected[k];
  assert(ent.s.modelindex==7 && ent.movetype==MOVETYPE_NONE && ent.takedamage==DAMAGE_NO);
  assert(!ent.s.angles[PITCH] && !ent.s.angles[ROLL]);
  assert(ent.mins[2]==0 && ent.maxs[2]==32*scale && !ent.think && !ent.touch && !ent.die);
  assert(ent.x.scale==scale && ent.x.scale*16==floorf(ent.x.scale*16));
  assert(ent.mins[0]==-ent.maxs[0] && fmodf(ent.maxs[0],8)==0);
  if(i!=1) assert(fabsf(ent.maxs[0]-16*scale)<.001f);
  vec3_t mins,maxs;
  MSG_UnpackSolid32_Ver1(MSG_PackSolid32_Ver1(ent.mins,ent.maxs),mins,maxs);
  for(int axis=0;axis<3;axis++) assert(mins[axis]==ent.mins[axis] && maxs[axis]==ent.maxs[axis]);
  MSG_UnpackSolid32_Ver2(MSG_PackSolid32_Ver2(ent.mins,ent.maxs),mins,maxs);
  for(int axis=0;axis<3;axis++) assert(mins[axis]==ent.mins[axis] && maxs[axis]==ent.maxs[axis]);
  ent.classname="misc_heathen_crate";ent.x.scale=0;
  G_RestoreCrateScale(&ent);assert(ent.x.scale==scale && ent.maxs[2]==32*scale);
 }
 edict_t other={0};other.classname="monster_heathen_sentinel";other.maxs[2]=200;
 G_RestoreCrateScale(&other);assert(!other.x.scale && other.maxs[2]==200);
 game.csr.extended=false;st.crate_scale=4;
 edict_t legacy={0};SP_misc_heathen_crate(&legacy);assert(legacy.x.scale==1 && legacy.maxs[2]==32);
 return 0;
}
'''
        self.compile_run(source)
        self.assertIn('{ "misc_heathen_crate", SP_misc_heathen_crate }',(ROOT/'src/game/g_spawn.c').read_text())
        self.assertIn('= misc_heathen_crate :',(ROOT/'game.fgd').read_text())
        self.assertIn('crate_scale(choices)',(ROOT/'game.fgd').read_text())
        self.assertIn('model({ "path": ":models/heathen_crate/model.md2", "scale": [ crate_scale, 1 ] })',(ROOT/'game.fgd').read_text())
        save=extract_function((ROOT/'src/game/g_save.c').read_text(),'void ReadLevel(')
        self.assertLess(save.index('read_fields(f, entityfields, ent)'),save.index('G_RestoreCrateScale(ent)'))
        self.assertLess(save.index('G_RestoreCrateScale(ent)'),save.index('gi.linkentity(ent)'))


if __name__=='__main__':unittest.main()
