"""Run in Blender's Scripting workspace with the crate mesh selected.

GPL-2.0-or-later. Static 32-unit cube only, no third-party add-on. Writes a JSON exchange
file BESIDE the saved .blend; never changes the scene or exports game binaries.
Runtime conversion/validation is tools/import_crate.py in normal Python.
"""
import json
from pathlib import Path


def normalize_crate(triangles):
    # Fit the complete evaluated cube to a fixed game collider without
    # applying transforms, moving its origin, or changing the Blender scene.
    points = [c['position'] for tri in triangles for c in tri]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    spans = [hi[i]-lo[i] for i in range(3)]
    if min(spans) <= 1e-8 or max(spans)/min(spans) > 1.02:
        raise RuntimeError('Crate must have approximately equal XYZ dimensions; use a cube without object rotation')
    for triangle in triangles:
        for corner in triangle:
            corner['position'] = [(corner['position'][i]-(lo[i]+hi[i])*.5)*32/spans[i]
                                  for i in range(3)]
            corner['position'][2] += 16
            n = [corner['normal'][i]*spans[i] for i in range(3)]
            length = sum(v*v for v in n)**.5
            corner['normal'] = [v/length for v in n]


def export_crate():
    import bpy
    if not bpy.data.filepath:
        raise RuntimeError('Save crate1.blend first, outside game/build folders')
    if bpy.context.mode != 'OBJECT':
        raise RuntimeError('Return to Object Mode before running the exporter')
    objects = list(bpy.context.selected_objects)
    if len(objects) != 1 or any(obj.type != 'MESH' for obj in objects):
        raise RuntimeError('Select exactly one crate mesh (no camera, light or armature)')
    destination = Path(bpy.data.filepath).with_suffix('.mesh.json')
    if destination.exists():
        raise RuntimeError('Exchange file already exists; move it to a backup folder before exporting again: '+str(destination))
    triangles = []
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if len(obj.material_slots) != 1 or obj.material_slots[0].material is None:
            raise RuntimeError('Crate needs exactly one material and one exported opaque PNG atlas')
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
                    corners.append({'position': [float(v) for v in position],
                                    'normal': [float(v) for v in normal],
                                    'uv': [float(v) for v in uv]})
                triangles.append(corners)
                if len(triangles) > 512:
                    raise RuntimeError('Pilot limit: 512 triangles after modifiers; simplify the mesh')
        finally:
            evaluated.to_mesh_clear()
    if not triangles:
        raise RuntimeError('Selected objects contain no triangles')
    normalize_crate(triangles)
    data = {'schema': 1, 'purpose': 'heathen-static-crate', 'triangles': triangles}
    # Serialize first: a nonfinite coordinate must not leave a partial export.
    text = json.dumps(data, allow_nan=False, separators=(',', ':'))+'\n'
    # Exclusive creation: never silently overwrite an existing art export.
    with destination.open('x', encoding='utf-8') as stream:
        stream.write(text)
    print('HEATHEN CRATE EXPORTED:', destination, 'triangles:', len(triangles))
    if not bpy.app.background:
        bpy.context.window_manager.popup_menu(
            lambda self, context: self.layout.label(text='Saved '+destination.name),
            title='Heathen static crate exchange', icon='INFO')
    return destination


if __name__ == '__main__':
    export_crate()
