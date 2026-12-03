"""Bounded static sword-pilot JSON -> MD2/TGA. Stdlib, GPL-2.0-or-later.

One isolated slot, not a general asset loader or animation exporter. Runtime
outputs are regenerable and untracked. Source mesh/PNG/provenance stay external.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

from import_texture import decode_png

ROOT = Path(__file__).resolve().parents[1]
SLOT = 'models/heathen_sword'
IMPORTED = 'models/imported/sword_pilot'
SKIN = SLOT + '/skin.tga'
MAX_JSON = 2 * 1024 * 1024


def read_bounded(path, limit):
    with Path(path).open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError('Input too large: ' + str(path))
    return data


def number_vector(value, count, limit):
    if (not isinstance(value, list) or len(value) != count
            or any(type(x) not in (int, float) or abs(x) > limit or not math.isfinite(x) for x in value)):
        raise RuntimeError('Expected finite numeric vector within model limits')
    return value


def validate_mesh(mesh, *, repeat_uv=False):
    if not isinstance(mesh, dict) or mesh.get('schema') != 1:
        raise RuntimeError('Expected sword mesh schema 1')
    triangles = mesh.get('triangles')
    if not isinstance(triangles, list) or not 1 <= len(triangles) <= 512:
        raise RuntimeError('Static pilot requires 1-512 triangles (not an animated/rigged model)')
    for triangle_index, triangle in enumerate(triangles):
        if not isinstance(triangle, list) or len(triangle) != 3:
            raise RuntimeError('Expected triangle with three corners')
        for corner_index, corner in enumerate(triangle):
            if not isinstance(corner, dict):
                raise RuntimeError('Expected position, normal and UV at each corner')
            for key, count, limit in (('position',3,128), ('normal',3,1.001), ('uv',2,8 if repeat_uv else 1)):
                try:
                    number_vector(corner.get(key),count,limit)
                except RuntimeError as error:
                    raise RuntimeError('Triangle %d corner %d %s=%s: %s' %
                                       (triangle_index,corner_index,key,repr(corner.get(key))[:160],error)) from error
            normal = corner['normal']
            if abs(sum(x*x for x in normal) - 1) > .01:
                raise RuntimeError('Normals must be unit length')
            uv = corner['uv']
            if not repeat_uv and min(uv) < 0:
                raise RuntimeError('Triangle %d corner %d uv=%s: UVs must stay inside 0..1 atlas' % (triangle_index,corner_index,uv))
        a, b, c = [corner['position'] for corner in triangle]
        ab, ac = [[v[i]-a[i] for i in range(3)] for v in (b, c)]
        cross = [ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]]
        if sum(x*x for x in cross) < 1e-12:
            raise RuntimeError('Degenerate triangle; undo zero-distance extrusion/scale')
    points = [corner['position'] for tri in triangles for corner in tri]
    extent = [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    if max(extent) > 96 or min(extent) < .05:
        raise RuntimeError('Pilot bounds must have nonzero thickness and fit within 96 game units')
    return triangles


def normal_table():
    text = (ROOT / 'src/common/math.c').read_text()
    text = text.split('const vec3_t bytedirs[NUMVERTEXNORMALS] = {', 1)[1].split('};', 1)[0]
    table = [tuple(map(float, match)) for match in re.findall(
        r'\{\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)\s*\}', text)]
    if len(table) != 162:
        raise RuntimeError('Unexpected bundled normal table')
    return table


def encode_md2(mesh, width, height, *, skin_path=SKIN, atlas_sizes=(128, 256), repeat_uv=False):
    triangles = validate_mesh(mesh, repeat_uv=repeat_uv)
    if width != height or width not in atlas_sizes:
        raise RuntimeError('Atlas must be square; supported sizes: ' + str(atlas_sizes))
    # Corner duplication keeps hard edges and UV seams. Reverse CCW Blender
    # winding to the clockwise convention used by this renderer's MD2 path.
    corners = [triangle[i] for triangle in triangles for i in (0, 2, 1)]
    count = len(corners)
    origin = [min(c['position'][i] for c in corners) for i in range(3)]
    scale = [max((max(c['position'][i] for c in corners)-origin[i])/255, .000001) for i in range(3)]
    normals = normal_table()
    if repeat_uv:
        # Signed MD2 texcoords and GL command UVs retain tile offsets. Never
        # modulo corners independently: that collapses triangles across seams.
        st = [(math.floor(c['uv'][0]*width), math.floor((1-c['uv'][1])*height)) for c in corners]
    else:
        # Preserve exact output bytes for previously registered atlas imports.
        st = [(min(width-1, int(c['uv'][0]*width)), min(height-1, int((1-c['uv'][1])*height))) for c in corners]
    texcoords = b''.join(struct.pack('<2h', *uv) for uv in st)
    indices = b''.join(struct.pack('<6H', i, i+1, i+2, i, i+1, i+2) for i in range(0, count, 3))
    packed_positions = [[max(0, min(255, round((c['position'][i]-origin[i])/scale[i])))
                         for i in range(3)] for c in corners]
    for index in range(0, count, 3):
        a, b, c = packed_positions[index:index+3]
        ab, ac = [[v[i]-a[i] for i in range(3)] for v in (b, c)]
        if (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]) == (0,0,0):
            raise RuntimeError('Triangle collapses at MD2 precision; remove tiny geometry/details')
    frame = bytearray(struct.pack('<6f16s', *scale, *origin, b'sword_pilot'))
    for c, packed in zip(corners, packed_positions):
        normal = max(range(162), key=lambda j: sum(c['normal'][k]*normals[j][k] for k in range(3)))
        frame.extend(struct.pack('<4B', *packed, normal))
    commands = bytearray()
    for i in range(0, count, 3):
        commands.extend(struct.pack('<i', 3))
        for j in range(i, i+3):
            commands.extend(struct.pack('<ffi', (st[j][0]+.5)/width, (st[j][1]+.5)/height, j))
    commands.extend(struct.pack('<i', 0))
    skin = skin_path.encode('ascii').ljust(64, b'\0')
    offsets = [68, 132, 132+len(texcoords)]
    offsets += [offsets[-1]+len(indices)]
    offsets += [offsets[-1]+len(frame)]
    offsets += [offsets[-1]+len(commands)]
    header = struct.pack('<17I', int.from_bytes(b'IDP2', 'little'), 8, width, height,
                         len(frame), 1, count, count, len(triangles), len(commands)//4, 1, *offsets)
    return header + skin + texcoords + indices + frame + commands


def encode_tga(width, height, rgb):
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0x20)
    bgr = bytearray(rgb)
    bgr[0::3], bgr[2::3] = rgb[2::3], rgb[0::3]
    return header + bgr


def convert(mesh_data, png_data):
    mesh = json.loads(mesh_data)
    width, height, rgb = decode_png(png_data)
    return {'model.md2': encode_md2(mesh, width, height), 'skin.tga': encode_tga(width, height, rgb)}


def import_pilot(mesh_path, png_path, author, license_text, game_dir=None):
    if not all(isinstance(s, str) and 1 <= len(s.strip()) <= 2000 for s in (author, license_text)):
        raise RuntimeError('Supply author and actual license/provenance (1-2000 characters each)')
    game_dir = Path(game_dir) if game_dir is not None else ROOT / 'mygame'
    destination = game_dir / IMPORTED
    if any(p.is_symlink() for p in (game_dir, game_dir/'models', destination.parent, destination)):
        raise RuntimeError('Import directories must not be symlinks')
    if destination.exists():
        raise RuntimeError('Pilot already exists; move its entire folder to an external backup before reimporting')
    source = {'mesh.json': read_bounded(mesh_path, MAX_JSON), 'skin.png': read_bounded(png_path, 32*1024*1024)}
    outputs = convert(source['mesh.json'], source['skin.png'])
    files = {**source, **outputs}
    receipt = {'schema': 1, 'author': author, 'license': license_text,
               'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sword-import-', dir=destination.parent) as temporary:
        payload = Path(temporary)/'payload';payload.mkdir()
        for name, data in files.items():
            (payload/name).write_bytes(data)
        (payload/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
        payload.rename(destination)
    return destination


def registered_pilot(game_dir):
    game_dir = Path(game_dir)
    path = game_dir / IMPORTED
    if any(p.is_symlink() for p in (game_dir, game_dir/'models', path.parent, path)):
        raise RuntimeError('Model registry must not be a symlink')
    if not path.exists():
        return None
    names = {'mesh.json', 'skin.png', 'model.md2', 'skin.tga', 'receipt.json'}
    if {p.name for p in path.iterdir()} != names or any(not p.is_file() or p.is_symlink() for p in path.iterdir()):
        raise RuntimeError('Incomplete or unexpected sword pilot files; reimport from source')
    receipt = json.loads(read_bounded(path/'receipt.json', 32768))
    files = {name: read_bounded(path/name, 32*1024*1024 if name=='skin.png' else MAX_JSON) for name in names-{'receipt.json'}}
    if (not isinstance(receipt, dict) or receipt.get('schema') != 1
            or not isinstance(receipt.get('author'), str) or not receipt['author'].strip()
            or not isinstance(receipt.get('license'), str) or not receipt['license'].strip()
            or receipt.get('files') != {n: hashlib.sha256(d).hexdigest() for n, d in files.items()}):
        raise RuntimeError('Sword provenance/hash receipt mismatch')
    regenerated = convert(files['mesh.json'], files['skin.png'])
    if any(files[name] != data for name, data in regenerated.items()):
        raise RuntimeError('Sword outputs differ from validated sources')
    return receipt, regenerated


def generate_fallback(game_dir):
    # Original deliberately plain sword, four cuboids, same grip origin and
    # 8 game units per Blender unit as the lesson. No retail asset dependency.
    from generate_runtime import BOX_FACES, box_vertices
    normals = {84: [0,0,-1], 5: [0,0,1], 143: [-1,0,0], 52: [1,0,0], 104: [0,-1,0], 32: [0,1,0]}
    boxes = [(-.12,-.12,-.5,.12,.12,.5),(-.7,-.12,.5,.7,.12,.66),
             (-.25,-.06,.66,.25,.06,4.26),(-.18,-.18,-.74,.18,.18,-.5)]
    triangles = []
    uv = [[0,0],[1,0],[1,1],[0,1]]
    for box in boxes:
        vertices = box_vertices([box])
        for face, ni in BOX_FACES:
            for order in ((0,1,2),(0,2,3)):
                triangles.append([{'position': [v*8 for v in vertices[face[i]]], 'normal': normals[ni], 'uv': uv[i]} for i in order])
    folder = Path(game_dir)/SLOT;folder.mkdir(parents=True, exist_ok=True)
    (folder/'model.md2').write_bytes(encode_md2({'schema': 1, 'triangles': triangles},128,128))
    pixels = bytes([100,110,125])*(128*128)
    (folder/'skin.tga').write_bytes(encode_tga(128,128,pixels))


def generate_starter_axe(game_dir):
    """Original stepped iron head and wood haft; no imported/retail assets.

    Same grip origin/+Z resting axis as the sword; the asymmetric stepped head
    gives an unmistakable axe silhouette, not a recolored sword. Atlas/material
    choices belong only to this generated placeholder, not the user's sword.
    """
    from generate_runtime import BOX_FACES, box_vertices
    normals = {84: [0, 0, -1], 5: [0, 0, 1], 143: [-1, 0, 0],
               52: [1, 0, 0], 104: [0, -1, 0], 32: [0, 1, 0]}
    parts = [((-1.2, -1.2, -5, 1.2, 1.2, 26), False),
             ((-2, -2, 19, 2, 2, 27), True),
             ((2, -1.5, 18, 6, 1.5, 28), True),
             ((6, -1, 16, 11, 1, 30), True)]
    triangles = []
    for box, iron in parts:
        vertices = box_vertices([box])
        left, right = (.55, .95) if iron else (.05, .45)
        uv = [[left, .05], [right, .05], [right, .95], [left, .95]]
        for face, ni in BOX_FACES:
            for order in ((0, 1, 2), (0, 2, 3)):
                triangles.append([{'position': list(vertices[face[i]]),
                                   'normal': normals[ni], 'uv': uv[i]} for i in order])
    folder = Path(game_dir) / 'models/heathen_axe'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'model.md2').write_bytes(encode_md2(
        {'schema': 1, 'triangles': triangles}, 128, 128,
        skin_path='models/heathen_axe/skin.tga'))
    pixels = bytearray()
    for y in range(128):
        for x in range(128):
            shade = ((x // 8 + y // 8) % 2) * 10
            color = (94, 62, 36) if x < 64 else (113, 124, 132)
            pixels.extend(v + shade for v in color)
    (folder / 'skin.tga').write_bytes(encode_tga(128, 128, bytes(pixels)))


def generate_loot_bag(game_dir):
    """Original small leather sack, gathered neck and pale tie; source art only."""
    from generate_runtime import BOX_FACES, box_vertices
    normals = {84: [0, 0, -1], 5: [0, 0, 1], 143: [-1, 0, 0],
               52: [1, 0, 0], 104: [0, -1, 0], 32: [0, 1, 0]}
    parts = [((-6, -5, 0, 6, 5, 8), False),
             ((-3, -3, 8, 3, 3, 12), False),
             ((-3.5, -3.5, 8.5, 3.5, 3.5, 9.5), True)]
    triangles = []
    for box, tie in parts:
        vertices = box_vertices([box])
        left, right = (.55, .95) if tie else (.05, .45)
        uv = [[left, .05], [right, .05], [right, .95], [left, .95]]
        for face, ni in BOX_FACES:
            for order in ((0, 1, 2), (0, 2, 3)):
                triangles.append([{'position': list(vertices[face[i]]),
                                   'normal': normals[ni], 'uv': uv[i]} for i in order])
    folder = Path(game_dir) / 'models/heathen_loot'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'model.md2').write_bytes(encode_md2(
        {'schema': 1, 'triangles': triangles}, 128, 128,
        skin_path='models/heathen_loot/skin.tga'))
    pixels = bytearray()
    for y in range(128):
        for x in range(128):
            shade = ((x // 8 + y // 8) % 2) * 8
            color = (95, 62, 38) if x < 64 else (175, 151, 105)
            pixels.extend(v + shade for v in color)
    (folder / 'skin.tga').write_bytes(encode_tga(128, 128, bytes(pixels)))


def generate_starter_shield(game_dir):
    """Original slab-and-bands test shield, +X face, centered at forearm."""
    from generate_runtime import BOX_FACES, box_vertices
    normals = {84: [0, 0, -1], 5: [0, 0, 1], 143: [-1, 0, 0],
               52: [1, 0, 0], 104: [0, -1, 0], 32: [0, 1, 0]}
    parts = [((-1, -8, -10, 1, 8, 10), False),
             ((1, -9, -11, 2, 9, -8), True),
             ((1, -9, 8, 2, 9, 11), True),
             ((1, -2, -8, 3, 2, 8), True),
             ((-3, -2, -4, -1, 2, 4), True)]
    triangles = []
    for bounds, metal in parts:
        vertices = box_vertices([bounds])
        left, right = (.55, .95) if metal else (.05, .45)
        uv = [[left, .05], [right, .05], [right, .95], [left, .95]]
        for face, ni in BOX_FACES:
            for order in ((0, 1, 2), (0, 2, 3)):
                triangles.append([{'position': list(vertices[face[i]]),
                                   'normal': normals[ni], 'uv': uv[i]} for i in order])
    folder = Path(game_dir) / 'models/heathen_shield'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'model.md2').write_bytes(encode_md2(
        {'schema': 1, 'triangles': triangles}, 128, 128,
        skin_path='models/heathen_shield/skin.tga'))
    pixels = bytearray()
    for y in range(128):
        for x in range(128):
            shade = ((x // 8 + y // 16) % 2) * 8
            color = (91, 58, 32) if x < 64 else (118, 121, 119)
            pixels.extend(v + shade for v in color)
    (folder / 'skin.tga').write_bytes(encode_tga(128, 128, bytes(pixels)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mesh');parser.add_argument('texture')
    parser.add_argument('--author', required=True);parser.add_argument('--license', required=True)
    args = parser.parse_args()
    try:
        print('IMPORTED:', import_pilot(args.mesh,args.texture,args.author,args.license))
    except (RuntimeError, ValueError, OSError, KeyError, TypeError) as error:
        print('ERROR:', error, file=sys.stderr);sys.exit(1)
