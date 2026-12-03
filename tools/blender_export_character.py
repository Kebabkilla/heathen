"""Local single-pose humanoid inspection export. GPL-2.0-or-later.

Run in Blender on the saved hero copy, with its mesh selected in Object Mode.
Does not alter the scene, rig, images or .blend. No animation exporter/add-on.
Writes external JSON + original packed PNG only; never upload NoAI art to AI.
"""
import json
import math
from pathlib import Path
import tempfile

MAX_TRIANGLES = 2048
MAX_JSON = 4 * 1024 * 1024
MAX_PNG = 32 * 1024 * 1024


def base_color_image(obj):
    """Deliberately narrow: one opaque material, direct image -> BSDF -> output."""
    if len(obj.material_slots) != 1 or any(p.material_index != 0 for p in obj.data.polygons):
        raise RuntimeError('Pilot requires exactly one assigned material')
    material = obj.material_slots[0].material
    if material is None or not material.use_nodes:
        raise RuntimeError('Pilot requires a node material')
    outputs = [n for n in material.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    if len(outputs) != 1:
        raise RuntimeError('Expected one active material output')
    links = list(outputs[0].inputs['Surface'].links)
    if len(links) != 1 or links[0].from_node.type != 'BSDF_PRINCIPLED':
        raise RuntimeError('Expected Principled BSDF connected directly to Surface')
    shader = links[0].from_node
    alpha = shader.inputs['Alpha']
    if alpha.is_linked or abs(alpha.default_value - 1) > 1e-6:
        raise RuntimeError('Opaque pilot only: shader Alpha must be unlinked and 1')
    links = list(shader.inputs['Base Color'].links)
    if (len(links) != 1 or links[0].from_node.type != 'TEX_IMAGE'
            or links[0].from_socket.name != 'Color'):
        raise RuntimeError('Expected Image Texture Color directly connected to Base Color')
    node = links[0].from_node
    if node.inputs['Vector'].is_linked or node.projection != 'FLAT':
        raise RuntimeError('Pilot requires the active UV map, without texture-vector nodes')
    image = node.image
    if image is None or image.source != 'FILE' or tuple(image.size) not in ((128, 128), (256, 256)):
        raise RuntimeError('Expected a loaded 128x128 or 256x256 FILE image')
    if image.is_dirty:
        raise RuntimeError('Image has unsaved painting; save a separate texture copy first')
    if not image.packed_file:
        raise RuntimeError('Pack the used Base Color image first (Image Editor: Image > Pack)')
    if image.packed_file.size > MAX_PNG:
        raise RuntimeError('Packed image exceeds 32 MiB')
    data = bytes(image.packed_file.data)
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('Packed source must be PNG; do not rename another image format')
    return image.name, data



def resolve_armature(obj):
    """Use explicit enabled modifier targets; do not guess from scene names.

    Blender's find_armature() convenience lookup can return None for a modifier
    stack with multiple Armature modifiers, even when only one has a target.
    Empty/disabled modifiers must stay untouched; evaluated_get still evaluates
    the original stack when collecting geometry.
    """
    targets = []
    for modifier in obj.modifiers:
        if modifier.type != 'ARMATURE' or not modifier.show_viewport:
            continue
        target = modifier.object
        if target is None:
            continue
        if target.type != 'ARMATURE':
            raise RuntimeError('Enabled Armature modifier targets a non-armature object')
        if not any(target is previous for previous in targets):
            targets.append(target)
    if not targets:
        raise RuntimeError('No enabled Armature modifier has a rig target; report this error without editing the rig')
    if len(targets) != 1:
        raise RuntimeError('Multiple enabled rig targets; pilot cannot choose a skeleton safely')
    return targets[0]


def collect_pose(bpy):
    if bpy.context.mode != 'OBJECT':
        raise RuntimeError('Return to Object Mode before exporting')
    selected = list(bpy.context.selected_objects)
    if len(selected) != 1 or selected[0].type != 'MESH':
        raise RuntimeError('Select only the character mesh, not the rig')
    obj = selected[0]
    rig = resolve_armature(obj)
    if rig.animation_data and (rig.animation_data.action or len(rig.animation_data.nla_tracks)):
        raise RuntimeError('Single-pose pilot excludes actions/NLA; use the no-animation copy')
    image_name, png = base_color_image(obj)
    # A rigid anatomical basis resolves Y-up imports and unapplied FBX transforms
    # without editing object/armature transforms. +X forward, +Y left, +Z up.
    bones = rig.data.bones
    required = ('pelvis', 'head', 'upper_arm_left', 'upper_arm_right')
    if any(name not in bones for name in required):
        raise RuntimeError('Pilot expects pelvis/head/upper_arm_left/upper_arm_right landmarks')
    def landmark(name):
        return rig.matrix_world @ bones[name].head_local
    up = landmark('head') - landmark('pelvis')
    left = landmark('upper_arm_left') - landmark('upper_arm_right')
    if up.length < 1e-6 or left.length < 1e-6:
        raise RuntimeError('Coincident rig landmarks')
    up.normalize()
    left -= up * left.dot(up)
    if left.length < 1e-6:
        raise RuntimeError('Collinear rig landmarks')
    left.normalize()
    forward = left.cross(up).normalized()
    axes = (forward, left, up)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        if len(mesh.vertices) > 8192:
            raise RuntimeError('Pilot exceeds 8192 evaluated source vertices')
        if not 1 <= len(mesh.loop_triangles) <= MAX_TRIANGLES:
            raise RuntimeError('Pilot requires 1-2048 evaluated triangles')
        uv = mesh.uv_layers.active
        if uv is None:
            raise RuntimeError('Character needs an active UV map')
        matrix = evaluated.matrix_world
        determinant = matrix.to_3x3().determinant()
        if abs(determinant) < 1e-12:
            raise RuntimeError('Singular mesh transform')
        normal_matrix = matrix.to_3x3().inverted().transposed()
        points = [[(matrix @ vertex.co).dot(axis) for axis in axes] for vertex in mesh.vertices]
        lo = [min(p[i] for p in points) for i in range(3)]
        hi = [max(p[i] for p in points) for i in range(3)]
        height = hi[2] - lo[2]
        if not math.isfinite(height) or height < 1e-6:
            raise RuntimeError('Invalid anatomical height')
        factor = 56.0 / height
        center = [(lo[i] + hi[i]) * .5 for i in range(2)]
        triangles = []
        for tri in mesh.loop_triangles:
            loops = list(tri.loops)
            if determinant < 0:
                loops.reverse()
            corners = []
            # Flat normals preserve the low-poly facets for this appearance pilot.
            normal = (normal_matrix @ tri.normal).normalized()
            n = [normal.dot(axis) for axis in axes]
            for index in loops:
                p = points[mesh.loops[index].vertex_index]
                st = uv.uv[index].vector if hasattr(uv, 'uv') else uv.data[index].uv
                corners.append({'position': [(p[0]-center[0])*factor, (p[1]-center[1])*factor,
                                               (p[2]-lo[2])*factor-24],
                                'normal': n, 'uv': [float(v) for v in st]})
            triangles.append(corners)
    finally:
        evaluated.to_mesh_clear()
    return {'schema': 1, 'purpose': 'local-character-pose-preview', 'test_only': True,
            'image': image_name, 'triangles': triangles,
            'conversion': {'height': 56, 'feet_z': -24, 'forward': '+X', 'left': '+Y',
                           'up': '+Z', 'basis': [[float(v) for v in a] for a in axes],
                           'scale': factor, 'frame': bpy.context.scene.frame_current,
                           'note': 'Evaluated current pose, flat normals, no clips/bones exported'}}, png


def export_character():
    import bpy
    if not bpy.data.filepath:
        raise RuntimeError('Save the external hero_import.blend copy first')
    destination = Path(bpy.data.filepath).parent.parent / 'exports' / 'hero-pose-v1'
    if any(p.is_symlink() for p in (destination, *destination.parents)):
        raise RuntimeError('Export paths must not contain symlinks')
    if destination.exists():
        raise RuntimeError('Export exists; back up the entire hero-pose-v1 folder externally before retrying')
    data, png = collect_pose(bpy)
    text = json.dumps(data, allow_nan=False, separators=(',', ':')) + '\n'
    if len(text.encode('utf-8')) > MAX_JSON:
        raise RuntimeError('Pose JSON exceeds 4 MiB')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='hero-export-', dir=destination.parent) as directory:
        payload = Path(directory) / 'payload'
        payload.mkdir()
        (payload / 'pose.json').write_text(text, encoding='utf-8')
        (payload / 'skin.png').write_bytes(png)
        if destination.exists() or destination.is_symlink():
            raise RuntimeError('Export appeared while preparing files; nothing overwritten')
        payload.rename(destination)
    print('HEATHEN LOCAL CHARACTER POSE:', destination)
    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(
            lambda self, context: self.layout.label(text='Saved exports/hero-pose-v1'),
            title='Heathen local pose export', icon='INFO')
    return destination


if __name__ == '__main__':
    export_character()
