"""Optional real Blender API smoke test; Blender is not a game dependency."""
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))


@unittest.skipUnless(importlib.util.find_spec('bpy'), 'Optional Blender Python API not installed')
class BlenderSwordExportTests(unittest.TestCase):
    def test_real_mesh_uv_export_and_static_conversion(self):
        try:
            import bpy
        except ImportError as error:
            self.skipTest('Blender runtime libraries unavailable: '+str(error))
        from blender_export_sword import export_sword
        from static_model import convert
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for name,location,scale in (
                ('Grip',(0,0,0),(.12,.12,.5)),
                ('Guard',(0,0,.58),(.7,.12,.08)),
                ('Blade',(0,0,2.46),(.25,.06,1.8)),
                ('Pommel',(0,0,-.62),(.18,.18,.12))):
            bpy.ops.mesh.primitive_cube_add(location=location)
            bpy.context.object.name=name;bpy.context.object.scale=scale
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        bpy.ops.object.join()
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.04)
        bpy.ops.object.mode_set(mode='OBJECT')
        with tempfile.TemporaryDirectory() as directory:
            blend=Path(directory)/'sword_pilot_game.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(blend))
            destination=export_sword()
            data=json.loads(destination.read_text())
            self.assertEqual(len(data['triangles']),48)
            self.assertAlmostEqual(max(c['position'][2] for tri in data['triangles'] for c in tri),34.08,places=4)
            image=bpy.data.images.new('Sword_Atlas',width=128,height=128,alpha=False)
            image.generated_color=(.5,.3,.1,1)
            image.filepath_raw=str(Path(directory)/'sword_atlas.png');image.file_format='PNG';image.save()
            outputs=convert(destination.read_bytes(),Path(image.filepath_raw).read_bytes())
            self.assertEqual(set(outputs),{'model.md2','skin.tga'})
            with self.assertRaises(RuntimeError):export_sword() # No silent overwrite.
