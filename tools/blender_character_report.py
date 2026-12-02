"""Run inside Blender: inspect the active scene without changing the character.

GPL-2.0-or-later. No add-ons, rig edits, transform application or runtime exports.
Writes one small JSON report beside the saved .blend, refusing to overwrite it.
"""
import json
from pathlib import Path


def character_report(bpy):
    objects = list(bpy.context.scene.objects)
    if len(objects) > 512:
        raise RuntimeError('Scene has over 512 objects; use a separate character copy')
    meshes, rigs = [], []
    for obj in objects:
        if obj.type == 'MESH':
            mesh = obj.data
            meshes.append({
                'name': obj.name, 'vertices': len(mesh.vertices),
                'base_triangles': sum(max(0, len(p.vertices) - 2) for p in mesh.polygons),
                'dimensions': [round(float(v), 6) for v in obj.dimensions],
                'scale': [round(float(v), 6) for v in obj.scale],
                'uv_maps': [uv.name for uv in mesh.uv_layers],
                'materials': [slot.material.name if slot.material else None for slot in obj.material_slots],
                'armature_modifiers': [m.object.name if m.object else None for m in obj.modifiers if m.type == 'ARMATURE'],
                'shape_keys': [key.name for key in mesh.shape_keys.key_blocks] if mesh.shape_keys else [],
            })
        elif obj.type == 'ARMATURE':
            if len(obj.data.bones) > 512:
                raise RuntimeError('Armature has over 512 bones')
            rigs.append({'name': obj.name, 'bones': [
                {'name': bone.name, 'parent': bone.parent.name if bone.parent else None,
                 'deform': bool(bone.use_deform)} for bone in obj.data.bones],
                'active_action': obj.animation_data.action.name
                if obj.animation_data and obj.animation_data.action else None,
                'nla_tracks': [track.name for track in obj.animation_data.nla_tracks]
                if obj.animation_data else []})
    images = [{'name': image.name, 'file': image.filepath,
               'packed': bool(image.packed_file), 'size': list(image.size), 'source': image.source}
              for image in bpy.data.images if image.source in ('FILE', 'GENERATED', 'TILED')]
    actions = [{'name': action.name, 'frame_range': [float(v) for v in action.frame_range]}
               for action in bpy.data.actions]
    return {'schema': 1, 'purpose': 'Heathen character inspection, NOT a game-ready export',
            'blender_version': bpy.app.version_string, 'blend_file': Path(bpy.data.filepath).name,
            'units': bpy.context.scene.unit_settings.system,
            'unit_scale': bpy.context.scene.unit_settings.scale_length,
            'fps': bpy.context.scene.render.fps, 'meshes': meshes, 'armatures': rigs,
            'actions': actions, 'images': images,
            'license_verified': False,
            'notes': ['Triangle counts are before modifiers. No geometry/texture/animation was exported.',
                      'Paths and object/bone names may reveal local filenames; review before sharing.',
                      'Rig presence does not prove animation compatibility or redistribution permission.']}


def export_report():
    import bpy
    if not bpy.data.filepath:
        raise RuntimeError('Save a COPY of the character .blend outside the game/build folders first')
    path = Path(bpy.data.filepath).with_suffix('.character-report.json')
    text = json.dumps(character_report(bpy), indent=2, allow_nan=False) + '\n'
    if len(text.encode('utf-8')) > 1024 * 1024:
        raise RuntimeError('Report exceeds 1 MiB; use a smaller character scene')
    with path.open('x', encoding='utf-8') as stream:
        stream.write(text)
    print('HEATHEN CHARACTER REPORT:', path)
    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(
            lambda self, context: self.layout.label(text='Saved ' + path.name),
            title='Heathen character inspection', icon='INFO')
    return path


if __name__ == '__main__':
    export_report()
