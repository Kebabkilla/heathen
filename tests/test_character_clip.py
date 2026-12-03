"""Bounded multi-frame MD3 pilot: original synthetic geometry only."""
import copy
import json
import math
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from types import SimpleNamespace as N
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import blender_export_character as exporter
import blender_export_character_clip as launcher
import character_preview as preview
import test_character_preview as static_tests
import test_blender_character_export as blender_tests
from test_camera_shoulder import extract_function
from test_import_texture import png


def clip():
    first=static_tests.pose()['triangles']
    second=copy.deepcopy(first)
    # Move the whole pose up without changing its shape: this must NOT be
    # normalized back down to the first frame's feet on conversion.
    for triangle in second:
        for c in triangle:c['position']=[*c['position'][:2],c['position'][2]+4]
    return {'schema':2,'purpose':'local-character-clip-preview','test_only':True,
            'fps':24,'frames':[first,second,copy.deepcopy(first)]}


def blender_clip(path, fail=None):
    bpy,mesh,rig,image,cleared=blender_tests.fixture(path)
    rig.animation_data=N(action=N(name='Heathen_Arm_Test'),nla_tracks=[])
    scene=bpy.context.scene
    scene.render=N(fps=24,fps_base=1)
    scene.frame_start=1;scene.frame_end=3;scene.frame_subframe=.375
    original=[list(v.co) for v in mesh.vertices]
    calls=[]
    def frame_set(frame,subframe=0):
        calls.append((frame,subframe))
        scene.frame_current=frame;scene.frame_subframe=subframe
        for vertex,p in zip(mesh.vertices,original):
            vertex.co=blender_tests.Vec((p[0],p[1]+(frame-1)*10,p[2]))
        if fail=='topology':mesh.loops[0].vertex_index=1 if frame==2 else 0
        if fail=='evaluation' and frame==2:raise RuntimeError('synthetic frame evaluation failure')
    scene.frame_set=frame_set
    frame_set(7,subframe=.375)
    return bpy,mesh,rig,image,cleared,calls


class CharacterClipTests(unittest.TestCase):
    def test_multiframe_layout_bounds_fixed_scale_and_source_corner_correspondence(self):
        data=preview.encode_md3_clip(clip())
        h=struct.unpack_from('<4sI64s9I',data)
        self.assertEqual(h[4],3)
        self.assertEqual(h[-1],len(data))
        self.assertEqual(h[-2],108+56*3)
        s=struct.unpack_from('<4s64s10I',data,h[-2])
        self.assertEqual(s[3],3)
        verts=s[5];start=h[-2]+s[10]
        self.assertEqual(len(data)-start,3*verts*8)
        for i in range(verts):
            p0=struct.unpack_from('<3h2B',data,start+i*8)
            p1=struct.unpack_from('<3h2B',data,start+(verts+i)*8)
            p2=struct.unpack_from('<3h2B',data,start+(2*verts+i)*8)
            self.assertEqual(p1[:2],p0[:2]);self.assertEqual(p1[2],p0[2]+256)
            self.assertEqual(p2,p0)
        self.assertEqual(struct.unpack_from('<3f',data,108)[2],-24)
        self.assertEqual(struct.unpack_from('<3f',data,164)[2],-20)
        self.assertEqual(struct.unpack_from('<3f',data,164+12)[2],36)
        # A corner that shares a first-frame vertex but diverges later must
        # not be welded to its neighbour during subsequent frame encoding.
        c=clip();c['frames']=[copy.deepcopy(c['frames'][0]) for _ in range(2)]
        c['frames'][0].append(copy.deepcopy(c['frames'][0][0]))
        c['frames'][1].append(copy.deepcopy(c['frames'][1][0]))
        c['frames'][1][-1][0]['position'][0]-=1
        d=preview.encode_md3_clip(c);off=struct.unpack_from('<4sI64s9I',d)[-2]
        v=struct.unpack_from('<4s64s10I',d,off)[5]
        first_count=struct.unpack_from('<4s64s10I',preview.encode_md3(static_tests.pose()),164)[5]
        self.assertEqual(v,first_count+1)

    def test_reject_bad_frame_counts_fps_uvs_geometry_flags_and_reference(self):
        cases=[]
        for value in ([],clip()['frames'][:1],clip()['frames']*17):
            c=clip();c['frames']=value;cases.append(c)
        for field,value in (('fps',30),('fps',True),('schema',True),('test_only',False)):
            c=clip();c[field]=value;cases.append(c)
        c=clip();c['frames'][1][0][0]['uv']=[.1,.2];cases.append(c)
        c=clip();c['frames'][1].pop();cases.append(c)
        c=clip();c['frames'][2][0][0]['position'][0]=float('inf');cases.append(c)
        c=clip();c['frames'][2][0][0]['position'][0]=129;cases.append(c)
        c=clip();c['frames'][0]=copy.deepcopy(c['frames'][1]);cases.append(c)
        c=clip();c['frames']=[copy.deepcopy(c['frames'][0])]*2;cases.append(c)
        for c in cases:
            with self.subTest(clip=c),self.assertRaises(RuntimeError):preview.encode_md3_clip(c)

    def test_collect_clip_restores_time_and_uses_one_fixed_reference(self):
        bpy,mesh,rig,image,cleared,calls=blender_clip(Path('source/hero_arm_test.blend'))
        before=([list(v.co) for v in mesh.vertices],repr((rig,image)))
        data,pixels=exporter.collect_clip(bpy)
        self.assertEqual((bpy.context.scene.frame_current,bpy.context.scene.frame_subframe),(7,.375))
        self.assertEqual(before,([list(v.co) for v in mesh.vertices],repr((rig,image))))
        self.assertEqual(calls[-4:],[(1,0),(2,0),(3,0),(7,.375)])
        self.assertEqual(cleared,[True]*3)
        self.assertEqual(data['fps'],24)
        self.assertAlmostEqual(min(c['position'][2] for t in data['frames'][1] for c in t),-21.2)
        self.assertTrue(preview.convert(json.dumps(data),pixels)['model.md3'].startswith(b'IDP3'))

    def test_sampling_keeps_reference_triangulation_without_editing_mesh(self):
        bpy,mesh,rig,image,cleared,calls=blender_clip(Path('source/hero_arm_test.blend'))
        original_set=bpy.context.scene.frame_set
        original_loops=[tri.loops for tri in mesh.loop_triangles]
        def frame_set(frame,subframe=0):
            original_set(frame,subframe=subframe)
            # Mimic Blender choosing another diagonal/order on later poses.
            # Underlying loop/vertex topology stays fixed.
            for tri,loops in zip(mesh.loop_triangles,original_loops):
                tri.loops=loops[::-1] if frame==2 else loops
        bpy.context.scene.frame_set=frame_set
        data,pixels=exporter.collect_clip(bpy)
        self.assertTrue(preview.convert(json.dumps(data),pixels)['model.md3'])
        self.assertEqual([tri.loops for tri in mesh.loop_triangles],original_loops)

    def test_clip_bundle_stages_with_explicit_opt_in(self):
        from test_runtime_tools import StagingTests
        import stage_runtime
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root
            (root/'clip.json').write_text(json.dumps(clip()))
            (root/'atlas.png').write_bytes(png(256,256))
            bundle=preview.create_bundle(root/'clip.json',root/'atlas.png',root/'clip-bundle',
                                         'Fixture author','Original fixture','local fixture')
            staged=stage_runtime.stage_runtime(root,'build-runtime-clip',character_preview=bundle)
            model=(staged/'mygame'/preview.SLOT/'model.md3').read_bytes()
            self.assertEqual(struct.unpack_from('<4sI64s9I',model)[4],3)
            self.assertEqual({p.name for p in (staged/'mygame'/preview.SLOT).iterdir()},{'model.md3','skin.tga'})
            self.assertTrue(json.loads((staged/'manifest.json').read_text())['character_preview']['test_only'])
            self.assertFalse(list(staged.rglob('clip.json')))
        finally:fixture.doCleanups()

    def test_collect_clip_failure_restores_original_frame_and_writes_nothing(self):
        for failure in ('topology','evaluation','fps','nla','noaction','range','size'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'source/hero_arm_test.blend';path.parent.mkdir()
                path.write_bytes(b'original fixture')
                bpy,mesh,rig,image,cleared,calls=blender_clip(path,failure)
                if failure=='fps':bpy.context.scene.render.fps=30
                if failure=='range':bpy.context.scene.frame_end=49
                if failure=='nla':rig.animation_data.nla_tracks=[N(name='unused')]
                if failure=='noaction':rig.animation_data.action=None
                with patch.dict(sys.modules,{'bpy':bpy}),patch.object(exporter,'MAX_CLIP_JSON',65537 if failure=='size' else 32*1024*1024):
                    with self.assertRaises(RuntimeError):exporter.export_character_clip()
                self.assertEqual((bpy.context.scene.frame_current,bpy.context.scene.frame_subframe),(7,.375))
                self.assertFalse((Path(directory)/'exports/hero-clip-v1').exists())
                self.assertEqual(path.read_bytes(),b'original fixture')

    def test_external_clip_export_launcher_and_legacy_bundle_compatibility(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source/hero_arm_test.blend';source.parent.mkdir()
            source.write_bytes(b'original fixture')
            bpy,*_=blender_clip(source)
            bpy.context.space_data=N(text=N(filepath=str(ROOT/'tools/blender_export_character_clip.py')))
            bpy.path=N(abspath=lambda p:p)
            with patch.dict(sys.modules,{'bpy':bpy}):
                folder=launcher.export_clip()
                self.assertEqual(folder,root/'exports/hero-clip-v1')
                with self.assertRaises(RuntimeError):launcher.export_clip()
            bundle=preview.create_bundle(folder/'clip.json',folder/'skin.png',root/'clip-runtime',
                                         'Fixture author','Original fixture','local fixture')
            receipt,outputs=preview.load_preview(bundle)
            self.assertTrue(receipt['test_only'])
            self.assertEqual(struct.unpack_from('<4sI64s9I',outputs['model.md3'])[4],3)
            self.assertEqual(source.read_bytes(),b'original fixture')
            old=static_tests.CharacterPreviewTests().bundle(root)
            self.assertEqual(struct.unpack_from('<4sI64s9I',preview.load_preview(old)[1]['model.md3'])[4],1)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_multiframe_renderer_validators_and_alias_frame_query(self):
        code='#include "shared/shared.h"\n#include "format/md3.h"\n#include <assert.h>\n'
        for line in (ROOT/'src/refresh/gl.h').read_text().splitlines():
            if line.startswith(('#define TESS_MAX_VERTICES ', '#define TESS_MAX_INDICES ')):code+=line+'\n'
        code+='''enum { MOD_FREE, MOD_ALIAS, MOD_SPRITE };
typedef struct { int numframes,type; } model_t;
static model_t r_models[]={{3,MOD_ALIAS},{1,MOD_SPRITE},{0,MOD_FREE}};
static int r_numModels=3;
#define ENSURE(x,e) if (!(x)) return e
'''
        text=(ROOT/'src/refresh/models.c').read_text()
        for sig in ('static const char *MOD_ValidateMD3Mesh(', 'static const char *MOD_ValidateMD3(', 'int R_ModelFrameCount('):
            code+=extract_function(text,sig)+'\n'
        data=preview.encode_md3_clip(clip())
        code+='static const unsigned char data[]={'+','.join(map(str,data))+'};\n'
        code+='''int main(void) {
 dmd3header_t h; dmd3mesh_t s; model_t model={3,MOD_ALIAS};
 memcpy(&h,data,sizeof(h)); assert(!MOD_ValidateMD3(&h,sizeof(data)));
 memcpy(&s,data+h.ofs_meshes,sizeof(s));
 assert(!MOD_ValidateMD3Mesh(&model,&s,sizeof(data)-h.ofs_meshes));
 s.ofs_verts+=8; assert(MOD_ValidateMD3Mesh(&model,&s,sizeof(data)-h.ofs_meshes));
 assert(R_ModelFrameCount(1)==3); assert(!R_ModelFrameCount(0));
 assert(!R_ModelFrameCount(-1)); assert(!R_ModelFrameCount(2));
 assert(!R_ModelFrameCount(3)); assert(!R_ModelFrameCount(4));
 return 0;
}'''
        static_tests.CharacterPreviewTests().compile_run(code)


if __name__=='__main__':unittest.main()
