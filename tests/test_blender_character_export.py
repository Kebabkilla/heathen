"""Read-only Blender exporter contract with synthetic API/math, not Blender acceptance."""
import json
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as N
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import blender_export_character as exporter
import character_preview
from test_import_texture import png


class Vec:
    def __init__(self, values):self.values=list(values)
    def __iter__(self):return iter(self.values)
    def __add__(self,b):return Vec(x+y for x,y in zip(self,b))
    def __sub__(self,b):return Vec(x-y for x,y in zip(self,b))
    def __mul__(self,n):return Vec(x*n for x in self)
    def dot(self,b):return sum(x*y for x,y in zip(self,b))
    @property
    def length(self):return math.sqrt(self.dot(self))
    def normalize(self):self.values=[x/self.length for x in self]
    def normalized(self):v=Vec(self);v.normalize();return v
    def cross(self,b):
        a=list(self);b=list(b)
        return Vec((a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]))


class Matrix:
    def __init__(self,mirror=False):self.mirror=mirror
    def __matmul__(self,v):
        x,y,z=v
        # Imported Y-up basis with reflection option, scale and rotation.
        return Vec(((-1 if self.mirror else 1)*x*.01,z*.01,-y*.01))
    def to_3x3(self):return self
    def determinant(self):return (-1 if self.mirror else 1)*.000001
    def inverted(self):return NormalMatrix(self.mirror)


class NormalMatrix(Matrix):
    def transposed(self):return self
    def __matmul__(self,v):return super().__matmul__(v)*10000


def fixture(path,mirror=False):
    pixels=png(256,256)
    image=N(name='local_atlas.png',source='FILE',size=(256,256),is_dirty=False,
            packed_file=N(size=len(pixels),data=pixels))
    texture=N(type='TEX_IMAGE',image=image,inputs={'Vector':N(is_linked=False)},projection='FLAT')
    shader=N(type='BSDF_PRINCIPLED',inputs={
        'Alpha':N(is_linked=False,default_value=1),
        'Base Color':N(links=[N(from_node=texture,from_socket=N(name='Color'))])})
    output=N(type='OUTPUT_MATERIAL',is_active_output=True,inputs={'Surface':N(links=[N(from_node=shader)])})
    material=N(use_nodes=True,node_tree=N(nodes=[texture,shader,output]))
    # Rig rest landmarks: Y up, left along +Z, forward along -X.
    bones={name:N(head_local=Vec(point)) for name,point in
           [('pelvis',(0,90,0)),('head',(0,180,0)),
            ('upper_arm_left',(0,150,30)),('upper_arm_right',(0,150,-30))]}
    rig=N(type='ARMATURE',name='FixtureRig',data=N(bones=bones),matrix_world=Matrix(),animation_data=None)
    points=[(-10,0,-20),(10,0,-20),(0,0,20),(0,200,0)]
    faces=[(0,1,2),(0,3,1),(1,3,2),(2,3,0)]
    loops=[N(vertex_index=i) for face in faces for i in face]
    layer=N(uv=[N(vector=uv) for _ in faces for uv in ((0,0),(1,0),(.5,1))])
    mesh=N(vertices=[N(co=Vec(v)) for v in points],
           loop_triangles=[N(loops=(i,i+1,i+2),normal=Vec((0,0,1))) for i in range(0,12,3)],
           loops=loops,uv_layers=N(active=layer),calc_loop_triangles=lambda:None)
    cleared=[]
    evaluated=N(matrix_world=Matrix(mirror),to_mesh=lambda:mesh,to_mesh_clear=lambda:cleared.append(True))
    obj=N(type='MESH',material_slots=[N(material=material)],data=N(polygons=[N(material_index=0)]),
          modifiers=[N(type='ARMATURE',show_viewport=True,object=rig)],
          evaluated_get=lambda graph:evaluated)
    bpy=N(context=N(mode='OBJECT',selected_objects=[obj],evaluated_depsgraph_get=lambda:None,
                    scene=N(frame_current=1)),data=N(filepath=str(path)),app=N(background=True))
    return bpy,mesh,rig,image,cleared


class BlenderCharacterExportTests(unittest.TestCase):
    def test_anatomical_basis_evaluated_transform_bounds_uv_and_cleanup(self):
        for mirror in (False,True):
            bpy,mesh,rig,image,cleared=fixture(Path('source/hero.blend'),mirror)
            before=repr((mesh,rig,image))
            pose,pixels=exporter.collect_pose(bpy)
            self.assertEqual(before,repr((mesh,rig,image)))
            self.assertEqual(cleared,[True])
            self.assertEqual(pixels,png(256,256))
            self.assertEqual(pose['conversion']['basis'],[[-1.,0.,0.],[0.,1.,0.],[0.,0.,-1.]])
            self.assertTrue(character_preview.convert(json.dumps(pose),pixels)['model.md3'].startswith(b'IDP3'))
            self.assertEqual(min(c['position'][2] for t in pose['triangles'] for c in t),-24)
            self.assertEqual(max(c['position'][2] for t in pose['triangles'] for c in t),32)
            # Mirroring reverses loop order once, retaining the UV associations.
            self.assertEqual(pose['triangles'][0][0]['uv'],[.5,1.] if mirror else [0.,0.])

    def test_fail_closed_missing_landmarks_image_clips_selection_and_cleanup(self):
        for kind in ('selection','mode','landmark','unpacked','animation','alpha','uv'):
            bpy,mesh,rig,image,cleared=fixture(Path('source/hero.blend'))
            if kind=='selection':bpy.context.selected_objects=[]
            elif kind=='mode':bpy.context.mode='POSE'
            elif kind=='landmark':del rig.data.bones['head']
            elif kind=='unpacked':image.packed_file=None
            elif kind=='animation':rig.animation_data=N(action=object(),nla_tracks=[])
            elif kind=='alpha':bpy.context.selected_objects[0].material_slots[0].material.node_tree.nodes[1].inputs['Alpha'].default_value=.5
            elif kind=='uv':mesh.uv_layers.active=None
            with self.subTest(kind=kind),self.assertRaises(RuntimeError):exporter.collect_pose(bpy)
            self.assertEqual(cleared,[True] if kind=='uv' else [])

    def test_targeted_plus_empty_modifier_exports_even_if_blender_lookup_fails(self):
        for empty_first in (False,True):
            bpy,mesh,rig,image,cleared=fixture(Path('source/hero.blend'))
            obj=bpy.context.selected_objects[0]
            empty=N(type='ARMATURE',show_viewport=True,object=None)
            if empty_first:obj.modifiers.insert(0,empty)
            else:obj.modifiers.append(empty)
            # Reproduce the reported Blender convenience-lookup failure.
            obj.find_armature=lambda:None
            before=repr((obj.modifiers,mesh,rig,image))
            self.assertIs(exporter.resolve_armature(obj),rig)
            pose,pixels=exporter.collect_pose(bpy)
            self.assertTrue(character_preview.convert(json.dumps(pose),pixels)['model.md3'].startswith(b'IDP3'))
            self.assertEqual(before,repr((obj.modifiers,mesh,rig,image)))
            self.assertEqual(cleared,[True])

    def test_resolver_ignores_disabled_and_empty_targets_but_rejects_ambiguity(self):
        bpy,*_=fixture(Path('source/hero.blend'))
        obj=bpy.context.selected_objects[0];rig=obj.modifiers[0].object
        other=N(type='ARMATURE',name='OtherRig')
        obj.modifiers.extend([N(type='ARMATURE',show_viewport=False,object=other),
                              N(type='SUBSURF',show_viewport=True),
                              N(type='ARMATURE',show_viewport=True,object=rig)])
        self.assertIs(exporter.resolve_armature(obj),rig)
        obj.modifiers.append(N(type='ARMATURE',show_viewport=True,object=other))
        with self.assertRaisesRegex(RuntimeError,'Multiple enabled rig targets'):
            exporter.resolve_armature(obj)
        obj.modifiers=[N(type='ARMATURE',show_viewport=True,object=None)]
        with self.assertRaisesRegex(RuntimeError,'No enabled Armature modifier'):
            exporter.resolve_armature(obj)
        obj.modifiers=[N(type='ARMATURE',show_viewport=False,object=rig)]
        with self.assertRaisesRegex(RuntimeError,'No enabled Armature modifier'):
            exporter.resolve_armature(obj)
        obj.modifiers=[N(type='ARMATURE',show_viewport=True,object=N(type='MESH'))]
        with self.assertRaisesRegex(RuntimeError,'non-armature'):
            exporter.resolve_armature(obj)

    def test_atomic_external_export_no_blend_change_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/'source';source.mkdir()
            blend=source/'hero_import.blend';blend.write_bytes(b'original fixture')
            bpy,*_=fixture(blend)
            with patch.dict(sys.modules,{'bpy':bpy}):
                path=exporter.export_character()
                self.assertEqual(path,Path(directory)/'exports/hero-pose-v1')
                self.assertEqual({p.name for p in path.iterdir()},{'pose.json','skin.png'})
                self.assertTrue(character_preview.convert((path/'pose.json').read_bytes(),(path/'skin.png').read_bytes()))
                with self.assertRaises(RuntimeError):exporter.export_character()
            self.assertEqual(blend.read_bytes(),b'original fixture')


if __name__=='__main__':unittest.main()
