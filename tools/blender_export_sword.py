"""Run in Blender's Scripting workspace with the four sword meshes selected.

GPL-2.0-or-later. Static pilot only, no third-party add-on. Writes a JSON exchange
file BESIDE the saved .blend; never changes the scene or exports game binaries.
Runtime conversion/validation is tools/static_model.py in normal Python.
"""
import json
from pathlib import Path


def export_sword():
    import bpy
    if not bpy.data.filepath:
        raise RuntimeError('Save sword_pilot.blend first, outside game/build folders')
    if bpy.context.mode != 'OBJECT':
        raise RuntimeError('Return to Object Mode before running the exporter')
    objects = list(bpy.context.selected_objects)
    if not objects or any(obj.type != 'MESH' for obj in objects):
        raise RuntimeError('Select only the sword mesh objects (no camera, light or armature)')
    destination = Path(bpy.data.filepath).with_suffix('.mesh.json')
    if destination.exists():
        raise RuntimeError('Exchange file already exists; move it to a backup folder before exporting again: '+str(destination))
    triangles = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if (obj.animation_data or obj.data.shape_keys
                or any(mod.type == 'ARMATURE' for mod in obj.modifiers)):
            raise RuntimeError('Static meshes only; no rig, shape keys or animation: '+obj.name)
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            layer = mesh.uv_layers.active
            if layer is None:
                raise RuntimeError('Missing active UV map: '+obj.name)
            matrix = evaluated.matrix_world
            if abs(matrix.to_3x3().determinant()) < 1e-8:
                raise RuntimeError('Zero object scale: '+obj.name)
            normal_matrix = matrix.to_3x3().inverted().transposed()
            for tri in mesh.loop_triangles:
                # Outward CCW JSON, accounting for a mirrored object transform.
                loops = list(tri.loops)
                if matrix.to_3x3().determinant() < 0:
                    loops.reverse()
                normal = (normal_matrix @ tri.normal).normalized()
                corners = []
                for loop_index in loops:
                    vertex = mesh.vertices[mesh.loops[loop_index].vertex_index]
                    position = matrix @ vertex.co
                    # Blender 4+/5.x Float2Attribute API; legacy fallback for older versions.
                    uv = layer.uv[loop_index].vector if hasattr(layer, 'uv') else layer.data[loop_index].uv
                    corners.append({'position': [float(v)*8 for v in position],
                                    'normal': [float(v) for v in normal],
                                    'uv': [float(v) for v in uv]})
                triangles.append(corners)
                if len(triangles) > 512:
                    raise RuntimeError('Pilot limit: 512 triangles after modifiers; simplify the mesh')
        finally:
            evaluated.to_mesh_clear()
    if not triangles:
        raise RuntimeError('Selected objects contain no triangles')
    data = {'schema': 1, 'triangles': triangles}
    # Serialize first: a nonfinite coordinate must not leave a partial export.
    text = json.dumps(data, allow_nan=False, separators=(',', ':'))+'\n'
    # Exclusive creation: never silently overwrite an existing art export.
    with destination.open('x', encoding='utf-8') as stream:
        stream.write(text)
    print('HEATHEN SWORD EXPORTED:', destination, 'triangles:', len(triangles))
    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(
            lambda self, context: self.layout.label(text='Saved '+destination.name),
            title='Heathen static sword exchange', icon='INFO')
    return destination


if __name__ == '__main__':
    export_sword()
