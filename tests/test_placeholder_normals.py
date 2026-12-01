"""Generated MD2 hard-edge normals checked against actual engine directions."""
import math
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import generate_runtime


def engine_directions():
    source = (ROOT / 'src/common/math.c').read_text()
    table = source.split('const vec3_t bytedirs[NUMVERTEXNORMALS] = {', 1)[1].split('};', 1)[0]
    directions = [tuple(map(float, match)) for match in re.findall(
        r'\{\s*([-0-9.]+),\s*([-0-9.]+),\s*([-0-9.]+)\s*\}', table)]
    assert len(directions) == 162
    return directions


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class PlaceholderNormalTests(unittest.TestCase):
    def test_face_normals_geometry_winding_and_gl_commands_all_frames(self):
        directions = engine_directions()
        box = [(-3, -5, -7, 9, 11, 13)]
        moved = [(1, -4, -7, 13, 12, 3)]  # translated/squashed but still axis-aligned
        data = generate_runtime.block_model(box, 2, [box, moved])
        h = struct.unpack_from('<17I', data)
        self.assertEqual((h[6], h[8], h[10]), (24, 12, 2))
        self.assertEqual(h[16], len(data))
        # Independently specified outward directions, same face ordering as geometry.
        expected = [(0, 0, -1), (0, 0, 1), (-1, 0, 0),
                    (1, 0, 0), (0, -1, 0), (0, 1, 0)]
        for frame, bounds in enumerate((box[0], moved[0])):
            offset = h[14] + frame * h[4]
            transform = struct.unpack_from('<6f', data, offset)
            verts = [struct.unpack_from('<4B', data, offset + 40 + i * 4) for i in range(h[6])]
            positions = [tuple(v[i] * transform[i] + transform[i + 3] for i in range(3)) for v in verts]
            center = tuple((bounds[i] + bounds[i + 3]) / 2 for i in range(3))
            self.assertEqual(len(set(positions)), 8)  # no changed box geometry
            self.assertEqual(len(set(v[3] for v in verts)), 6)
            for face, normal in enumerate(expected):
                corners = positions[face * 4:face * 4 + 4]
                for v in verts[face * 4:face * 4 + 4]:
                    self.assertEqual(directions[v[3]], normal)
                # All corners share the appropriate extreme plane, point outwards.
                axis = next(i for i, value in enumerate(normal) if value)
                extreme = bounds[axis + (3 if normal[axis] > 0 else 0)]
                self.assertTrue(all(p[axis] == extreme for p in corners))
                for p in corners:
                    self.assertGreater(dot(tuple(p[i] - center[i] for i in range(3)), normal), 0)
            for tri in range(h[8]):
                indices = struct.unpack_from('<6H', data, h[13] + tri * 12)[:3]
                a, b, c = [positions[i] for i in indices]
                u = tuple(b[i] - a[i] for i in range(3))
                v = tuple(c[i] - a[i] for i in range(3))
                cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                normal = directions[verts[indices[0]][3]]
                self.assertTrue(all(directions[verts[i][3]] == normal for i in indices))
                self.assertLess(dot(cross, normal), 0)  # retained MD2 clockwise winding
        # Compatibility GL commands must reference the same split vertices as tris.
        offset = h[15]
        for tri in range(h[8]):
            self.assertEqual(struct.unpack_from('<i', data, offset)[0], 3)
            offset += 4
            vi = []
            for _ in range(3):
                s, t, index = struct.unpack_from('<ffi', data, offset)
                self.assertTrue(0 < s < 1 and 0 < t < 1)
                vi.append(index); offset += 12
            self.assertEqual(tuple(vi), struct.unpack_from('<3H', data, h[13] + tri * 12))
        self.assertEqual(struct.unpack_from('<i', data, offset)[0], 0)
        self.assertEqual(offset + 4, len(data))

    def test_reported_path_explains_old_uniform_white_without_fullbright(self):
        # Analytical model of this reported shader path, not measured final pixels.
        skin, intensity, sample = 144 / 255, 2, 0.859
        shade = (0, math.sqrt(0.5), math.sqrt(0.5))
        def factor(normal):
            d = dot(normal, shade)
            return 1 + (0.3 * d if d < 0 else d)
        old = skin * intensity * sample * factor((0, 0, 1))
        self.assertGreater(old, 1)
        self.assertLess(skin * intensity * 0.082 * factor((0, 0, 1)), 1)
        normals = engine_directions()
        values = [skin * intensity * sample * factor(normals[index])
                  for _, index in generate_runtime.BOX_FACES]
        self.assertTrue(any(value < 1 for value in values))
        self.assertTrue(any(value > 1 for value in values))  # no claim all clipping fixed
        self.assertGreater(max(values) - min(values), 0.5)
