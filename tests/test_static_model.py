"""Static sword conversion: bounded geometry, exact provenance and staging."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import static_model as models
from test_import_texture import png


def mesh():
    return {'schema': 1, 'triangles': [[
        {'position': [0,0,0], 'normal': [0,0,1], 'uv': [0,0]},
        {'position': [8,0,0], 'normal': [0,0,1], 'uv': [1,0]},
        {'position': [0,2,32], 'normal': [0,0,1], 'uv': [0,1]},
    ]]}


class StaticModelTests(unittest.TestCase):
    def test_md2_indices_bounds_normals_uv_and_offsets(self):
        data = models.encode_md2(mesh(),128,128)
        h = struct.unpack_from('<17I',data)
        self.assertEqual(h[:4],(int.from_bytes(b'IDP2','little'),8,128,128))
        self.assertEqual(h[5:11],(1,3,3,1,11,1))
        self.assertEqual(h[-1],len(data))
        self.assertEqual(h[12],132)
        self.assertEqual(h[13],144)
        self.assertEqual(h[14],156)
        self.assertEqual(h[15],h[14]+h[4])
        self.assertTrue(all(x%4==0 for x in h[12:]))
        self.assertEqual(data[68:132].rstrip(b'\0').decode(),models.SKIN)
        self.assertEqual(struct.unpack_from('<6H',data,h[13]),(0,1,2,0,1,2))
        # Top/bottom UV flip and reversed corner winding from Blender CCW.
        self.assertEqual(struct.unpack_from('<6h',data,h[12]),(0,127,0,0,127,127))
        transform=struct.unpack_from('<6f',data,h[14])
        for i,expected in enumerate(([0,0,0],[0,2,32],[8,0,0])):
            vertex=struct.unpack_from('<4B',data,h[14]+40+i*4)
            for k in range(3):
                self.assertAlmostEqual(vertex[k]*transform[k]+transform[k+3],expected[k],places=4)
            self.assertEqual(vertex[3],5) # +Z normal table index, not an arbitrary constant.
        self.assertEqual(struct.unpack_from('<i',data,h[15])[0],3)
        self.assertEqual(struct.unpack_from('<i',data,len(data)-4)[0],0)

    def test_reject_invalid_and_oversized_meshes(self):
        bad=[]
        for value in (float('nan'),float('inf'),True,'0',129,10**1000):
            m=mesh();m['triangles'][0][0]['position'][0]=value;bad.append(m)
        for key,value in (('normal',[0,0,0]),('uv',[-.01,0]),('uv',[0,1.1]),('position',[0,0])):
            m=mesh();m['triangles'][0][0][key]=value;bad.append(m)
        m=mesh();m['triangles'][0][2]=copy.deepcopy(m['triangles'][0][1]);bad.append(m)
        m=mesh();m['triangles']*=513;bad.append(m)
        m=mesh();tiny=copy.deepcopy(m['triangles'][0])
        for c,p in zip(tiny,([0,0,0],[.001,0,0],[0,.001,.001])):c['position']=p
        m['triangles'].append(tiny);bad.append(m) # Collapses only after MD2 quantization.
        bad.extend([{},[],{'schema':1,'triangles':[]}])
        for m in bad:
            with self.subTest(mesh=m),self.assertRaises(RuntimeError):
                models.encode_md2(m,128,128)
        for size in (64,512):
            with self.assertRaises(RuntimeError):models.encode_md2(mesh(),size,size)
        with self.assertRaises(RuntimeError):models.encode_md2(mesh(),128,256)

    def test_fallback_is_reproducible_and_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            game=Path(d);models.generate_fallback(game)
            before={p.relative_to(game):p.read_bytes() for p in game.rglob('*') if p.is_file()}
            models.generate_fallback(game)
            self.assertEqual(before,{p.relative_to(game):p.read_bytes() for p in game.rglob('*') if p.is_file()})
            self.assertEqual(set(map(str,before)),{models.SLOT+'/model.md2',models.SLOT+'/skin.tga'})
            self.assertEqual(struct.unpack_from('<17I',before[Path(models.SLOT+'/model.md2')])[8],48)
            self.assertIsNone(models.registered_pilot(game))

    def test_import_registration_no_overwrite_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'pilot.mesh.json';texture=root/'pilot.png';game=root/'mygame'
            source.write_text(json.dumps(mesh()));texture.write_bytes(png(128,128))
            destination=models.import_pilot(source,texture,'Test author','CC0-1.0; original test fixture',game)
            before=source.read_bytes(),texture.read_bytes()
            receipt,outputs=models.registered_pilot(game)
            self.assertEqual(receipt['author'],'Test author')
            self.assertEqual(set(outputs),{'model.md2','skin.tga'})
            self.assertEqual(outputs['skin.tga'][18:21],bytes([20,60,100]))
            with self.assertRaises(RuntimeError):models.import_pilot(source,texture,'a','b',game)
            (destination/'model.md2').write_bytes(b'bad')
            with self.assertRaises(RuntimeError):models.registered_pilot(game)
            # Updating a checksum alone cannot bypass source regeneration.
            receipt['files']['model.md2']=hashlib.sha256(b'bad').hexdigest()
            (destination/'receipt.json').write_text(json.dumps(receipt))
            with self.assertRaises(RuntimeError):models.registered_pilot(game)
            self.assertEqual(before,(source.read_bytes(),texture.read_bytes()))

    def test_failed_import_and_symlink_registry_leave_no_registration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'bad.json';texture=root/'pilot.png';game=root/'mygame'
            source.write_text('{}');texture.write_bytes(png(128,128))
            with self.assertRaises(RuntimeError):models.import_pilot(source,texture,'a','CC0',game)
            self.assertFalse((game/models.IMPORTED).exists())
            source.write_text(json.dumps(mesh()))
            with self.assertRaises(RuntimeError):models.import_pilot(source,texture,'','CC0',game)
            (game/'models/imported').mkdir(parents=True)
            (game/models.IMPORTED).symlink_to(root,target_is_directory=True)
            with self.assertRaises(RuntimeError):models.registered_pilot(game)
            with self.assertRaises(RuntimeError):models.import_pilot(source,texture,'a','CC0',game)

    def test_runtime_stage_uses_only_validated_pilot_and_manifest(self):
        from test_runtime_tools import StagingTests
        import stage_runtime
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root;game=root/'mygame'
            source=root/'sword.mesh.json';texture=root/'sword.png'
            source.write_text(json.dumps(mesh()));texture.write_bytes(png(128,128))
            models.import_pilot(source,texture,'Test author','Original test; CC0',game)
            expected=models.registered_pilot(game)
            runtime=stage_runtime.stage_runtime(root,'build-runtime-sword')
            for name,data in expected[1].items():
                self.assertEqual((runtime/'mygame'/models.SLOT/name).read_bytes(),data)
            manifest=json.loads((runtime/'manifest.json').read_text())
            self.assertEqual(manifest['sword_pilot'],expected[0])
            self.assertFalse((runtime/'mygame'/models.IMPORTED).exists())
            (game/models.IMPORTED/'skin.tga').write_bytes(b'bad')
            with self.assertRaises(RuntimeError):stage_runtime.stage_runtime(root,'build-runtime-bad-sword')
            self.assertFalse((root/'build-runtime-bad-sword').exists())
        finally:
            fixture.doCleanups()

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_generated_models_pass_actual_renderer_md2_validator(self):
        from test_camera_shoulder import extract_function
        from test_camera_aim import CameraAimTests
        source = '#include "shared/shared.h"\n#include "format/md2.h"\n#include <assert.h>\n'
        for filename,names in (('src/refresh/gl.h',('TESS_MAX_VERTICES','TESS_MAX_INDICES')),
                               ('src/refresh/images.h',('MAX_TEXTURE_SIZE',))):
            for line in (ROOT/filename).read_text().splitlines():
                if any(line.startswith('#define '+name+' ') for name in names):
                    source += line+'\n'
        source += '#define ENSURE(x, e) if (!(x)) return e\n'
        source += extract_function((ROOT/'src/refresh/models.c').read_text(),
                                   'static const char *MOD_ValidateMD2(')
        with tempfile.TemporaryDirectory() as directory:
            models.generate_fallback(directory)
            fallback=(Path(directory)/models.SLOT/'model.md2').read_bytes()
        for index,data in enumerate((models.encode_md2(mesh(),128,128),fallback)):
            source += '\nstatic const unsigned char data%d[]={%s};\n' % (index,','.join(map(str,data)))
        source += """
int main(void) {
 dmd2header_t h;
 memcpy(&h,data0,sizeof(h));assert(!MOD_ValidateMD2(&h,sizeof(data0)));
 memcpy(&h,data1,sizeof(h));assert(!MOD_ValidateMD2(&h,sizeof(data1)));
 h.ofs_frames++;assert(MOD_ValidateMD2(&h,sizeof(data1))); // Misalignment fails.
 return 0;
}
"""
        CameraAimTests().compile_run(source)
