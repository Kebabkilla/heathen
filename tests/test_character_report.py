"""Blender report contract using a small mock; not a real-asset/Blender acceptance."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as N
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import blender_character_report as report


def fixture(path):
    bone = N(name='pelvis', parent=None, use_deform=True)
    rig = N(type='ARMATURE', name='HeroRig', data=N(bones=[bone]), animation_data=N(action=N(name='Idle'), nla_tracks=[]))
    mesh = N(type='MESH', name='Hero', dimensions=(1, 1, 2), scale=(1, 1, 1),
             material_slots=[N(material=N(name='Shirt'))], modifiers=[N(type='ARMATURE', object=rig)],
             data=N(vertices=[0]*8, polygons=[N(vertices=[0, 1, 2, 3])], uv_layers=[N(name='UVMap')], shape_keys=None))
    return N(context=N(scene=N(objects=[mesh, rig], unit_settings=N(system='METRIC', scale_length=1), render=N(fps=24))),
             data=N(filepath=str(path), images=[N(name='HeroAtlas', filepath='//hero.png', packed_file=None, size=(256, 256), source='FILE')],
                    actions=[N(name='Idle', frame_range=(1, 24))]), app=N(version_string='mock', background=True))


class CharacterReportTests(unittest.TestCase):
    def test_reports_rig_material_animation_and_textures_without_scene_operations(self):
        bpy = fixture(Path('hero.blend'))
        before = repr(bpy)
        data = report.character_report(bpy)
        self.assertEqual(repr(bpy), before)
        self.assertEqual(data['meshes'][0]['base_triangles'], 2)
        self.assertEqual(data['meshes'][0]['materials'], ['Shirt'])
        self.assertEqual(data['meshes'][0]['armature_modifiers'], ['HeroRig'])
        self.assertEqual(data['armatures'][0]['bones'][0]['name'], 'pelvis')
        self.assertEqual(data['actions'][0]['frame_range'], [1., 24.])
        self.assertEqual(data['images'][0]['file'], '//hero.png')
        self.assertFalse(data['license_verified'])

    def test_saved_copy_report_is_exclusive_and_does_not_touch_blend(self):
        with tempfile.TemporaryDirectory() as directory:
            blend = Path(directory) / 'hero_import.blend'; blend.write_bytes(b'original fixture')
            bpy = fixture(blend)
            with patch.dict(sys.modules, {'bpy': bpy}):
                path = report.export_report()
                self.assertEqual(path.name, 'hero_import.character-report.json')
                self.assertEqual(json.loads(path.read_text())['blend_file'], blend.name)
                with self.assertRaises(FileExistsError):
                    report.export_report()
                bpy.data.filepath = ''
                with self.assertRaisesRegex(RuntimeError, 'Save a COPY'):
                    report.export_report()
            self.assertEqual(blend.read_bytes(), b'original fixture')


if __name__ == '__main__':
    unittest.main()
