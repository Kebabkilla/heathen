"""Original first-launch placeholders, GPL-2.0-or-later (stdlib only).

No assets are extracted from Quake II or from installed system fonts. This is
a block figure with standing/crouched poses, small locomotion cycles, and a
hand-specified uppercase pixel font, not production animation/art. Asset names satisfy the unchanged game protocol.
"""

from pathlib import Path
import struct

from generate_blockout import palette_pcx


# Original 5x7 raster glyphs. Lowercase console characters use uppercase forms.
ROWS = {
    'A': '01110/10001/10001/11111/10001/10001/10001',
    'B': '11110/10001/10001/11110/10001/10001/11110',
    'C': '01111/10000/10000/10000/10000/10000/01111',
    'D': '11110/10001/10001/10001/10001/10001/11110',
    'E': '11111/10000/10000/11110/10000/10000/11111',
    'F': '11111/10000/10000/11110/10000/10000/10000',
    'G': '01111/10000/10000/10111/10001/10001/01111',
    'H': '10001/10001/10001/11111/10001/10001/10001',
    'I': '11111/00100/00100/00100/00100/00100/11111',
    'J': '00111/00010/00010/00010/10010/10010/01100',
    'K': '10001/10010/10100/11000/10100/10010/10001',
    'L': '10000/10000/10000/10000/10000/10000/11111',
    'M': '10001/11011/10101/10101/10001/10001/10001',
    'N': '10001/11001/10101/10011/10001/10001/10001',
    'O': '01110/10001/10001/10001/10001/10001/01110',
    'P': '11110/10001/10001/11110/10000/10000/10000',
    'Q': '01110/10001/10001/10001/10101/10010/01101',
    'R': '11110/10001/10001/11110/10100/10010/10001',
    'S': '01111/10000/10000/01110/00001/00001/11110',
    'T': '11111/00100/00100/00100/00100/00100/00100',
    'U': '10001/10001/10001/10001/10001/10001/01110',
    'V': '10001/10001/10001/10001/10001/01010/00100',
    'W': '10001/10001/10001/10101/10101/11011/10001',
    'X': '10001/01010/00100/00100/00100/01010/10001',
    'Y': '10001/01010/00100/00100/00100/00100/00100',
    'Z': '11111/00001/00010/00100/01000/10000/11111',
    '0': '01110/10001/10011/10101/11001/10001/01110',
    '1': '00100/01100/00100/00100/00100/00100/01110',
    '2': '01110/10001/00001/00010/00100/01000/11111',
    '3': '11110/00001/00001/01110/00001/00001/11110',
    '4': '00010/00110/01010/10010/11111/00010/00010',
    '5': '11111/10000/10000/11110/00001/00001/11110',
    '6': '01110/10000/10000/11110/10001/10001/01110',
    '7': '11111/00001/00010/00100/01000/01000/01000',
    '8': '01110/10001/10001/01110/10001/10001/01110',
    '9': '01110/10001/10001/01111/00001/00001/01110',
    '?': '01110/10001/00001/00010/00100/00000/00100',
    '!': '00100/00100/00100/00100/00100/00000/00100',
    '.': '00000/00000/00000/00000/00000/00110/00110',
    ',': '00000/00000/00000/00000/00110/00100/01000',
    ':': '00000/00110/00110/00000/00110/00110/00000',
    ';': '00000/00110/00110/00000/00110/00100/01000',
    '-': '00000/00000/00000/11111/00000/00000/00000',
    '_': '00000/00000/00000/00000/00000/00000/11111',
    '+': '00000/00100/00100/11111/00100/00100/00000',
    '=': '00000/00000/11111/00000/11111/00000/00000',
    '/': '00001/00001/00010/00100/01000/10000/10000',
    '\\': '10000/10000/01000/00100/00010/00001/00001',
    '(': '00010/00100/01000/01000/01000/00100/00010',
    ')': '01000/00100/00010/00010/00010/00100/01000',
    '[': '01110/01000/01000/01000/01000/01000/01110',
    ']': '01110/00010/00010/00010/00010/00010/01110',
    '<': '00010/00100/01000/10000/01000/00100/00010',
    '>': '01000/00100/00010/00001/00010/00100/01000',
    '"': '01010/01010/01010/00000/00000/00000/00000',
    "'": '00100/00100/01000/00000/00000/00000/00000',
    '|': '00100/00100/00100/00100/00100/00100/00100',
    '#': '01010/01010/11111/01010/11111/01010/01010',
    '%': '11001/11010/00100/00100/01000/10110/00110',
    '*': '00000/10101/01110/11111/01110/10101/00000',
    '~': '00000/00000/01001/10110/00000/00000/00000',
    '^': '00100/01010/10001/00000/00000/00000/00000',
    '`': '01000/00100/00010/00000/00000/00000/00000',
    '@': '01110/10001/10111/10101/10111/10000/01110',
    '&': '01100/10010/10100/01000/10101/10010/01101',
    '$': '00100/01111/10100/01110/00101/11110/00100',
    '{': '00010/00100/00100/01000/00100/00100/00010',
    '}': '01000/00100/00100/00010/00100/00100/01000',
}


def pcx(width, height, pixels):
    """8-bit PCX, even padded scanlines, simple per-byte RLE escaping."""
    if width < 1 or height < 1 or len(pixels) != width * height:
        raise ValueError("Invalid PCX dimensions/pixel count")
    stride = (width + 1) & ~1
    header = struct.pack('<4B6H48sBB4H54s', 10, 5, 1, 8,
                         0, 0, width - 1, height - 1, width, height,
                         bytes(48), 0, 1, stride, 1, width, height, bytes(54))
    data = bytearray(header)
    for y in range(height):
        row = bytes(pixels[y * width:(y + 1) * width]) + bytes(stride - width)
        for value in row:
            if value >= 192:
                data.extend((193, value))
            else:
                data.append(value)
    return bytes(data) + b'\x0c' + palette_pcx()[-768:]


def console_font():
    pixels = bytearray([255] * (128 * 128))
    for code in range(256):
        ch = chr(code & 127).upper()
        # Control glyphs fall back to a visible marker, except empty NUL/space.
        if (code & 127) in (0, 32):
            continue
        # Engine menu actions use control glyph 13 as their selection arrow.
        if (code & 127) == 13:
            ch = '>'
        rows = ROWS.get(ch, ROWS['?']).split('/')
        x0, y0 = (code % 16) * 8 + 1, (code // 16) * 8
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == '1':
                    pixels[(y0 + y) * 128 + x0 + x] = 254
    return pcx(128, 128, pixels)


def box_vertices(boxes):
    vertices = []
    for x0, y0, z0, x1, y1, z1 in boxes:
        if x0 >= x1 or y0 >= y1 or z0 >= z1:
            raise ValueError('Model boxes must have positive dimensions')
        vertices.extend(((x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0),
                         (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)))
    return vertices


# Box corners are returned by box_vertices. Separate vertices per face retain
# hard edges in MD2 (one normal index per vertex). Axis indices are from the
# bundled engine's bytedirs table in src/common/math.c, not an external asset.
BOX_FACES = (
    ((0, 3, 2, 1), 84),   # -Z
    ((4, 5, 6, 7), 5),    # +Z
    ((0, 4, 7, 3), 143),  # -X
    ((1, 2, 6, 5), 52),   # +X
    ((0, 1, 5, 4), 104),  # -Y
    ((3, 7, 6, 2), 32),   # +Y
)


def block_model(boxes, frames, poses=None, skin_path="players/male/grunt.pcx"):
    """Build MD2 v8 with original cuboid poses and shared triangle topology.

    Without poses, repeat boxes in every frame (e.g. the weapon placeholder).
    Each supplied pose must have the same ordered boxes/vertices as the base.
    """
    if frames < 1 or not boxes:
        raise ValueError('Model requires geometry and at least one frame')
    vertices = box_vertices(boxes)
    frame_vertices = [vertices] * frames if poses is None else [box_vertices(pose) for pose in poses]
    if len(frame_vertices) != frames or any(len(pose) != len(vertices) for pose in frame_vertices):
        raise ValueError('Model poses must match frame count and vertex topology')
    # Preserve source geometry/poses; only duplicate corner storage for normals.
    corner_indices = []
    normal_indices = []
    triangles = []
    for index in range(len(boxes)):
        for face, normal in BOX_FACES:
            offset = len(corner_indices)
            corner_indices.extend(index * 8 + corner for corner in face)
            normal_indices.extend([normal] * 4)
            # MD2 front faces use clockwise winding in this renderer.
            for tri in ((0, 2, 1), (0, 3, 2)):
                triangles.append((tuple(offset + i for i in tri), tri))
    origin = tuple(min(v[i] for pose in frame_vertices for v in pose) for i in range(3))
    skin = skin_path.encode('ascii')
    if len(skin) >= 64:
        raise ValueError('MD2 skin path must fit its fixed slot')
    skin = skin.ljust(64, b'\0')
    st = ((0,0), (63,0), (63,63), (0,63))
    texcoords = b''.join(struct.pack('<2h', *uv) for uv in st)
    tris = b''.join(struct.pack('<6H', *(xyz + uv)) for xyz, uv in triangles)
    frame_size = 40 + len(corner_indices) * 4
    frame_data = bytearray()
    for index, pose in enumerate(frame_vertices):
        frame_data.extend(struct.pack('<6f16s', 1, 1, 1, *origin,
                                      ('test%03d' % index).encode('ascii')))
        for corner, normal in zip(corner_indices, normal_indices):
            vertex = pose[corner]
            frame_data.extend(struct.pack('<4B', *(vertex[i] - origin[i] for i in range(3)), normal))
    commands = bytearray()
    for xyz, uv in triangles:
        commands.extend(struct.pack('<i', 3))
        for vi, ti in zip(xyz, uv):
            commands.extend(struct.pack('<ffi', (st[ti][0] + .5) / 64,
                                        (st[ti][1] + .5) / 64, vi))
    commands.extend(struct.pack('<i', 0))
    ofs_skin = 68
    ofs_st = ofs_skin + len(skin)
    ofs_tris = ofs_st + len(texcoords)
    ofs_frames = ofs_tris + len(tris)
    ofs_commands = ofs_frames + len(frame_data)
    end = ofs_commands + len(commands)
    header = struct.pack('<17I', int.from_bytes(b'IDP2', 'little'), 8,
                         64, 64, frame_size, 1, len(corner_indices), 4, len(triangles),
                         len(commands) // 4, frames, ofs_skin, ofs_st,
                         ofs_tris, ofs_frames, ofs_commands, end)
    return header + skin + texcoords + tris + frame_data + commands


def walking_pose(boxes, phase, crouched=False):
    """Original six-box step: stable torso/head, opposed limbs, no root motion."""
    stride = (0, 2, 3, 0, -2, -3) if crouched else (0, 3, 5, 0, -3, -5)
    lift = (0, 1, 0, 0, 0, 1) if crouched else (0, 2, 0, 0, 0, 2)
    posed = list(boxes)

    def shift(box, dx, dz=0):
        x0, y0, z0, x1, y1, z1 = box
        return (x0 + dx, y0, z0 + dz, x1 + dx, y1, z1 + dz)

    for leg, arm, offset in ((2, 4, 0), (3, 5, 3)):
        step = (phase + offset) % 6
        dx = stride[step]
        posed[leg] = shift(boxes[leg], dx, lift[step])
        posed[arm] = shift(boxes[arm], -int(dx / 2))
    return posed


def directional_leg_poses(poses):
    """Four 198-slot banks: forward, backward, +Y left, -Y right.

    Only locomotion deltas change; base box sizes/normals and foot lifts stay.
    This is a prototype gait, not foot planting or a skeletal animation rig.
    """
    banks = []
    for direction in range(4):
        for frame, pose in enumerate(poses):
            first = 40 if 40 <= frame <= 45 else 154 if 154 <= frame <= 159 else None
            if first is None:
                banks.append(pose[2:4])
                continue
            neutral = poses[0 if first == 40 else 135]
            legs = []
            for index in (2, 3):
                box, base = pose[index], neutral[index]
                dx = box[0] - base[0]
                x = dx if direction == 0 else -dx if direction == 1 else 0
                # Wide block legs have only a two-unit gap. Limit the side
                # swing to one unit so opposing phases never cross/overlap.
                side = max(-1, min(1, dx))
                y = side if direction == 2 else -side if direction == 3 else 0
                legs.append((base[0] + x, base[1] + y, box[2],
                             base[3] + x, base[4] + y, box[5]))
            banks.append(legs)
    return banks


def generate_runtime_assets(game_dir):
    game_dir = Path(game_dir)
    # Q2 alias-model axes: +X forward, Y lateral, +Z up. Keep paired limbs
    # separated across Y, not X; otherwise the figure looks sideways at yaw 0.
    # Idle visual bounds: (-7,-15,-24) to (7,15,32); steps extend X to +/-11.
    # Specify boxes in the correct axes instead of reflecting packed vertices,
    # so block_model's clockwise triangle winding stays unchanged.
    figure = [(-7,-10,-10,7,10,20), (-6,-6,20,6,6,32),
              (-6,-9,-24,6,-1,-10), (-6,1,-24,6,9,-10),
              (-5,-15,-8,5,-10,18), (-5,10,-8,5,15,18)]
    # Frame indices are the existing game contract in src/game/m_player.h:
    # crouched idle/walk/attack/pain/death use 135..177. Standing locomotion
    # uses 40..45, crouched locomotion 154..159. Other slots repeat an idle
    # pose. This adds no animation data from retail art.
    # Halve height about the feet: z -24..32 becomes -24..4, matching the
    # existing crouched visual envelope without changing pmove bounds.
    crouched = [(x0, y0, -24 + (z0 + 24) // 2,
                 x1, y1, -24 + (z1 + 24) // 2)
                for x0, y0, z0, x1, y1, z1 in figure]
    poses = [crouched if 135 <= frame <= 177 else figure for frame in range(198)]
    for phase in range(6):
        poses[40 + phase] = walking_pose(figure, phase)
        poses[154 + phase] = walking_pose(crouched, phase, crouched=True)
    # Q2PRO's paletted-skin loader flood-fills the top-left color as
    # background. Uniform gray is consequently replaced by black. Index 0
    # at the corner makes that legacy cleanup return without touching the
    # gray skin. This opaque one-texel guard is not a lighting/fullbright hack.
    skin = bytes([0]) + bytes([144]) * (64 * 64 - 1)
    icon = bytes(208 if 8 <= x < 24 and 4 <= y < 28 else 48
                 for y in range(32) for x in range(32))
    sentinel_poses = [figure for _ in range(198)]
    for phase in range(6):
        sentinel_poses[40 + phase] = walking_pose(figure, phase)
    raised = list(figure)
    raised[4:6] = [(-5, -15, 4, 5, -10, 30), (-5, 10, 4, 5, 15, 30)]
    extended = list(figure)
    extended[4:6] = [(4, -15, 0, 28, -10, 8), (4, 10, 0, 28, 15, 8)]
    sentinel_poses[46], sentinel_poses[47] = raised, extended
    files = {
        'models/heathen_sentinel/tris.md2': block_model(
            figure, 198, sentinel_poses, skin_path='models/heathen_sentinel/skin.pcx'),
        'models/heathen_sentinel/skin.pcx': pcx(
            64, 64, bytes([0]) + bytes([208]) * (64 * 64 - 1)),
        'pics/conchars.pcx': console_font(),
        'pics/conback.pcx': pcx(64, 64, bytes([24]) * 4096),
        'pics/ch1.pcx': pcx(8, 8, bytes(254 if x == 3 or y == 3 else 255
                                      for y in range(8) for x in range(8))),
        'players/male/tris.md2': block_model(figure, 198, poses),
        # Optional local split preview: same player-root coordinates and frames.
        # No separate origin/pivot offset is needed for yaw around the Z axis.
        'players/heathen_preview/upper.md2': block_model(
            [figure[i] for i in (0, 1, 4, 5)], 198,
            [[pose[i] for i in (0, 1, 4, 5)] for pose in poses]),
        'players/heathen_preview/legs4.md2': block_model(
            figure[2:4], 792, directional_leg_poses(poses)),
        'players/heathen_preview/lower.md2': block_model(
            figure[2:4], 198, [pose[2:4] for pose in poses]),
        # The default linked weapon is still rendered with cl_vwep 0. Keep
        # this required, nonfunctional compatibility model inside BOTH torso
        # poses, not at z 0..8 where it protrudes above the crouched head.
        'players/male/weapon.md2': block_model([(-2,-3,-9,2,3,-5)], 1),
        'players/male/grunt.pcx': pcx(64, 64, skin),
        'players/male/grunt_i.pcx': pcx(32, 32, icon),
    }
    for relative, data in files.items():
        path = game_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return sorted(files)
