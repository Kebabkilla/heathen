"""File-format and staging checks; not a substitute for Windows gameplay tests."""

import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import generate_blockout
import generate_runtime
import stage_runtime
import import_texture
from test_import_texture import png


def decode_pcx(data):
    width = struct.unpack_from('<H', data, 8)[0] + 1
    height = struct.unpack_from('<H', data, 10)[0] + 1
    stride = struct.unpack_from('<H', data, 66)[0]
    pixels = bytearray()
    pos = 128
    for _ in range(height):
        row = bytearray()
        while len(row) < stride:
            value = data[pos]
            pos += 1
            if value & 192 == 192:
                row.extend([data[pos]] * (value & 63))
                pos += 1
            else:
                row.append(value)
        if len(row) != stride:
            raise AssertionError('RLE crosses scanline')
        pixels.extend(row[:width])
    assert pos == len(data) - 769
    assert data[-769] == 12
    return width, height, pixels


def fake_pe(dll=False):
    data = bytearray(90)
    data[:2] = b'MZ'
    struct.pack_into('<I', data, 60, 64)
    data[64:68] = b'PE\0\0'
    struct.pack_into('<H', data, 68, 0x8664)
    struct.pack_into('<H', data, 84, 2)
    struct.pack_into('<H', data, 86, 0x2000 if dll else 0)
    struct.pack_into('<H', data, 88, 0x20B)
    return data


class RuntimeAssetTests(unittest.TestCase):
    def test_placeholder_skin_is_plain_opaque_midgray_not_checkerboard(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            data = (Path(directory) / 'players/male/grunt.pcx').read_bytes()
        width, height, pixels = decode_pcx(data)
        self.assertEqual((width, height), (64, 64))
        self.assertEqual(pixels[0], 0)  # Disable paletted-skin background flood fill.
        self.assertEqual(set(pixels[1:]), {144})
        self.assertNotIn(255, pixels)  # Guard is opaque, not a hole.
        self.assertEqual(data[-768:], generate_runtime.palette_pcx()[-768:])

    def test_glyph_definitions_cover_printable_ascii(self):
        for code in range(33, 127):
            rows = generate_runtime.ROWS[chr(code).upper()].split('/')
            self.assertEqual(len(rows), 7)
            self.assertTrue(all(len(row) == 5 and set(row) <= {'0', '1'} for row in rows))

    def test_font_layout_and_transparency(self):
        width, height, pixels = decode_pcx(generate_runtime.console_font())
        self.assertEqual((width, height), (128, 128))
        self.assertEqual(set(pixels), {254, 255})
        for code in range(33, 127):
            x, y = (code % 16) * 8, (code // 16) * 8
            glyph = [pixels[(y + row) * 128 + x + col] for row in range(8) for col in range(8)]
            alternate = [pixels[(y + 64 + row) * 128 + x + col] for row in range(8) for col in range(8)]
            self.assertIn(254, glyph)
            self.assertEqual(glyph, alternate)

    def test_menu_selection_arrow_is_original_printable_glyph(self):
        width, _, pixels = decode_pcx(generate_runtime.console_font())
        def glyph(code):
            x, y = (code % 16) * 8, (code // 16) * 8
            return [pixels[(y + row) * width + x + col]
                    for row in range(8) for col in range(8)]
        self.assertEqual(glyph(13), glyph(ord('>')))
        self.assertEqual(glyph(141), glyph(ord('>')))

    def test_pcx_odd_scanline_padding_and_dimension_validation(self):
        self.assertEqual(decode_pcx(generate_runtime.pcx(3, 2, bytes([255, 192, 0, 1, 2, 3]))),
                         (3, 2, bytes([255, 192, 0, 1, 2, 3])))
        with self.assertRaises(ValueError):
            generate_runtime.pcx(3, 2, bytes(5))

    def test_player_model_width_and_limb_pairs_follow_q2_axes(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            data = (Path(directory) / 'players/male/tris.md2').read_bytes()
        header = struct.unpack_from('<17I', data)
        self.assertEqual(header[6], 144)  # torso, head, two legs, two arms
        for frame in range(header[10]):
            offset = header[14] + frame * header[4]
            transform = struct.unpack_from('<6f', data, offset)
            vertices = []
            for index in range(header[6]):
                packed = struct.unpack_from('<4B', data, offset + 40 + index * 4)
                vertices.append(tuple(packed[axis] * transform[axis] + transform[axis + 3]
                                      for axis in range(3)))
            boxes = [(tuple(min(v[axis] for v in vertices[start:start + 24]) for axis in range(3)),
                      tuple(max(v[axis] for v in vertices[start:start + 24]) for axis in range(3)))
                     for start in range(0, len(vertices), 24)]
            expected = [
                ((-7, -10, -10), (7, 10, 20)),
                ((-6, -6, 20), (6, 6, 32)),
                ((-6, -9, -24), (6, -1, -10)),
                ((-6, 1, -24), (6, 9, -10)),
                ((-5, -15, -8), (5, -10, 18)),
                ((-5, 10, -8), (5, 15, 18)),
            ]
            if 135 <= frame <= 177:
                expected = [tuple((x, y, -24 + (z + 24) // 2) for x, y, z in box)
                            for box in expected]
            walk_phase = (frame - 40 if 40 <= frame <= 45 else
                          frame - 154 if 154 <= frame <= 159 else None)
            if walk_phase is not None:
                compact = 154 <= frame <= 159
                strides = (0, 2, 3, 0, -2, -3) if compact else (0, 3, 5, 0, -3, -5)
                lifts = (0, 1, 0, 0, 0, 1) if compact else (0, 2, 0, 0, 0, 2)
                for leg, arm, phase in ((2, 4, walk_phase), (3, 5, (walk_phase + 3) % 6)):
                    dx, dz = strides[phase], lifts[phase]
                    expected[leg] = tuple((x + dx, y, z + dz) for x, y, z in expected[leg])
                    expected[arm] = tuple((x - int(dx / 2), y, z) for x, y, z in expected[arm])
            self.assertEqual(boxes, expected)
            self.assertEqual(min(vertex[2] for vertex in vertices), -24)
            self.assertEqual(max(vertex[2] for vertex in vertices),
                             4 if 135 <= frame <= 177 else 32)
            # Width remains along Y even while gait swings limbs along X.
            # Paired limbs stay on opposite sides of the centerline.
            for left, right in ((boxes[2], boxes[3]), (boxes[4], boxes[5])):
                separation = tuple((right[0][axis] + right[1][axis]
                                    - left[0][axis] - left[1][axis]) / 2
                                   for axis in range(3))
                self.assertGreater(separation[1], 0)
                self.assertLess(left[1][1], 0)
                self.assertGreater(right[0][1], 0)
                self.assertEqual(left[0][0] + left[1][0] + right[0][0] + right[1][0], 0)

    def test_crouch_frame_contract_matches_existing_game_indices(self):
        header = (Path(__file__).resolve().parents[1] / 'src/game/m_player.h').read_text()
        frames = {name: int(value) for name, value in re.findall(
            r'^#define (FRAME_\w+)\s+(\d+)$', header, re.MULTILINE)}
        self.assertEqual((frames['FRAME_run1'], frames['FRAME_run6']), (40, 45))
        self.assertEqual((frames['FRAME_crstnd01'], frames['FRAME_crstnd19']), (135, 153))
        self.assertEqual((frames['FRAME_crwalk1'], frames['FRAME_crwalk6']), (154, 159))
        self.assertEqual((frames['FRAME_crattak1'], frames['FRAME_crattak9']), (160, 168))
        self.assertEqual((frames['FRAME_crpain1'], frames['FRAME_crpain4']), (169, 172))
        self.assertEqual((frames['FRAME_crdeath1'], frames['FRAME_crdeath5']), (173, 177))
        self.assertEqual(frames['FRAME_death308'], 197)

    def test_walk_cycles_have_opposed_steps_and_stable_body_without_root_motion(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            data = (Path(directory) / 'players/male/tris.md2').read_bytes()
        header = struct.unpack_from('<17I', data)
        def vertices(frame):
            offset = header[14] + frame * header[4]
            scale = struct.unpack_from('<6f', data, offset)
            return tuple(tuple(data[offset + 40 + index * 4 + axis] * scale[axis]
                               + scale[axis + 3] for axis in range(3))
                         for index in range(header[6]))
        for first, idle, max_lift in ((40, 0, 2), (154, 135, 1)):
            base = vertices(idle)
            poses = [vertices(first + phase) for phase in range(6)]
            self.assertEqual(len(set(poses)), 5)  # neutral repeats half a cycle later
            self.assertEqual(poses[0], base)
            self.assertEqual(poses[3], base)
            self.assertEqual(vertices(first - 1), base)
            self.assertEqual(vertices(first + 6), base)
            for pose in poses:
                self.assertEqual(pose[:48], base[:48])  # torso and head never bob/translate
                self.assertEqual([v[1] for v in pose], [v[1] for v in base])
                feet = [min(v[2] for v in pose[48:72]), min(v[2] for v in pose[72:96])]
                self.assertEqual(min(feet), -24)  # at least one planted foot
                self.assertTrue(all(-24 <= z <= -24 + max_lift for z in feet))
            self.assertGreater(poses[2][48][0], base[48][0])
            self.assertLess(poses[2][72][0], base[72][0])
            self.assertLess(poses[2][96][0], base[96][0])  # same-side arm opposes leg
            self.assertGreater(poses[2][120][0], base[120][0])
            self.assertLess(poses[5][48][0], base[48][0])

    def test_compatibility_weapon_stays_inside_every_player_torso_pose(self):
        with tempfile.TemporaryDirectory() as directory:
            generate_runtime.generate_runtime_assets(directory)
            player = (Path(directory) / 'players/male/tris.md2').read_bytes()
            weapon = (Path(directory) / 'players/male/weapon.md2').read_bytes()
        def vertices(data, frame, count):
            header = struct.unpack_from('<17I', data)
            offset = header[14] + frame * header[4]
            transform = struct.unpack_from('<6f', data, offset)
            return [tuple(data[offset + 40 + index * 4 + axis] * transform[axis]
                          + transform[axis + 3] for axis in range(3))
                    for index in range(count)]
        weapon_header = struct.unpack_from('<17I', weapon)
        self.assertEqual((weapon_header[6], weapon_header[10]), (24, 1))
        attachment = vertices(weapon, 0, weapon_header[6])
        player_header = struct.unpack_from('<17I', player)
        for frame in range(player_header[10]):
            torso = vertices(player, frame, 24)  # first box is always the torso
            for axis in range(3):
                self.assertGreater(min(v[axis] for v in attachment),
                                   min(v[axis] for v in torso))
                self.assertLess(max(v[axis] for v in attachment),
                                max(v[axis] for v in torso))

    def test_md2_rejects_mismatched_pose_topology(self):
        box = [(-1, -1, -1, 1, 1, 1)]
        for count, poses in ((0, None), (2, [box]), (1, [box + box]), (1, [[]])):
            with self.assertRaises(ValueError):
                generate_runtime.block_model(box, count, poses)
        with self.assertRaises(ValueError):
            generate_runtime.block_model([], 1)
        with self.assertRaises(ValueError):
            generate_runtime.block_model([(1, 0, 0, 1, 1, 1)], 1)

    def test_md2_all_offsets_indices_frames_and_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            files = generate_runtime.generate_runtime_assets(directory)
            self.assertEqual(len(files), 12)
            for filename, frames in [('tris.md2', 198), ('weapon.md2', 1)]:
                data = (Path(directory) / 'players/male' / filename).read_bytes()
                h = struct.unpack_from('<17I', data)
                self.assertEqual((data[:4], h[1], h[2], h[3], h[5], h[10]),
                                 (b'IDP2', 8, 64, 64, 1, frames))
                self.assertEqual(h[4], 40 + h[6] * 4)
                self.assertEqual(h[11], 68)
                self.assertEqual(h[12], h[11] + 64)
                self.assertEqual(h[13], h[12] + h[7] * 4)
                self.assertEqual(h[14], h[13] + h[8] * 12)
                self.assertEqual(h[15], h[14] + h[4] * frames)
                self.assertEqual(h[16], h[15] + h[9] * 4)
                self.assertEqual(len(data), h[16])
                self.assertEqual(h[14] % 4, 0)
                skin = data[h[11]:h[11] + 64].split(b'\0')[0].decode('ascii')
                self.assertTrue((Path(directory) / skin).is_file())
                for offset in range(h[13], h[14], 12):
                    tri = struct.unpack_from('<6H', data, offset)
                    self.assertTrue(all(i < h[6] for i in tri[:3]))
                    self.assertTrue(all(i < h[7] for i in tri[3:]))
                first_vertices = data[h[14] + 40:h[14] + h[4]]
                crouch_offset = h[14] + 135 * h[4]
                crouch_vertices = data[crouch_offset + 40:crouch_offset + h[4]]
                if filename == 'tris.md2':
                    self.assertNotEqual(first_vertices, crouch_vertices)
                for frame in range(frames):
                    offset = h[14] + frame * h[4]
                    scale_translate = struct.unpack_from('<6f', data, offset)
                    self.assertEqual(scale_translate[:3], (1, 1, 1))
                    expected = (crouch_vertices if filename == 'tris.md2' and 135 <= frame <= 177
                                else first_vertices)
                    animated = filename == 'tris.md2' and (40 <= frame <= 45 or 154 <= frame <= 159)
                    if not animated:
                        self.assertEqual(data[offset + 40:offset + h[4]], expected)
                    for vi in range(h[6]):
                        vertex = struct.unpack_from('<4B', data, offset + 40 + vi * 4)
                        self.assertLess(vertex[3], 162)
                        if filename == 'tris.md2':
                            pos = [vertex[i] + scale_translate[i + 3] for i in range(3)]
                            self.assertTrue(-11 <= pos[0] <= 11 and -15 <= pos[1] <= 15 and -24 <= pos[2] <= 32)
                offset = h[15]
                for _ in range(h[8]):
                    self.assertEqual(struct.unpack_from('<i', data, offset)[0], 3)
                    offset += 4
                    for _ in range(3):
                        s, t, vi = struct.unpack_from('<ffi', data, offset)
                        self.assertTrue(0 <= s <= 1 and 0 <= t <= 1 and 0 <= vi < h[6])
                        offset += 12
                self.assertEqual(struct.unpack_from('<i', data, offset)[0], 0)
                self.assertEqual(offset + 4, len(data))
            # All generated PCXs use the same original palette.
            palette = generate_runtime.palette_pcx()[-768:]
            for path in Path(directory).rglob('*.pcx'):
                decode_pcx(path.read_bytes())
                self.assertEqual(path.read_bytes()[-768:], palette)


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='heathen runtime tests ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'build').mkdir()
        for name, dll in [('q2pro.exe', False), ('gamex86_64.dll', True),
                          ('q2proded.exe', False), ('dependency.dll', True)]:
            (self.root / 'build' / name).write_bytes(fake_pe(dll))
        (self.root / 'build' / 'do-not-copy.pak').write_bytes(b'unrelated')
        game = self.root / 'mygame'
        (game / 'maps').mkdir(parents=True)
        (game / 'maps/tpp_test.map').write_text('// saved local editor settings\n')
        source_game = Path(__file__).resolve().parents[1] / 'mygame'
        for filename in stage_runtime.RUNTIME_CONFIGS:
            shutil.copyfile(source_game / filename, game / filename)
        self.bsp = self.root / 'build-maps/tpp_test/tpp_test.bsp'
        self.bsp.parent.mkdir(parents=True)
        self.bsp.write_bytes(b'IBSP' + struct.pack('<i', 38) + bytes(152))
        self.receipt = self.bsp.parent / 'build-success.json'
        self.receipt.write_text(json.dumps({
            'schema': 1,
            'bsp_sha256': hashlib.sha256(self.bsp.read_bytes()).hexdigest(),
            'map_sha256': hashlib.sha256((game / 'maps/tpp_test.map').read_bytes()).hexdigest(),
        }))

    def test_registered_color_imports_are_copied_without_source_or_arbitrary_assets(self):
        source = self.root / 'mygame/textures/custom/test-brick.png'
        source.parent.mkdir(parents=True)
        source.write_bytes(png())
        import_texture.import_texture(source, 'test_brick', source_note='User-generated test texture', root=self.root)
        cliff = source.with_name('cliff.png')
        cliff.write_bytes(png(128, 512, 3))
        import_texture.import_texture(cliff, 'cliff', source_note='Own tall cliff fixture', root=self.root)
        collection = self.root / 'mygame/textures/imported'
        (collection / 'unregistered.wal').write_bytes(b'do not copy')
        (collection / 'source.png').write_bytes(b'do not copy')
        (collection / 'unrelated.pak').write_bytes(b'do not copy')
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        output = stage_runtime.stage_runtime(self.root)
        for relative, data in before.items():
            self.assertEqual((self.root / relative).read_bytes(), data)
        staged = output / 'mygame/textures/imported'
        self.assertEqual({p.name for p in staged.iterdir()},
                         {name + suffix for name in ('test_brick', 'cliff')
                          for suffix in ('.wal', '.tga', '.texture.json')})
        for path in staged.iterdir():
            self.assertEqual(path.read_bytes(), (collection / path.name).read_bytes())
        self.assertFalse(list(output.rglob('*.png')))
        self.assertFalse(list(output.rglob('*.pak')))
        manifest = json.loads((output / 'manifest.json').read_text())
        imported = {receipt['material']: receipt for receipt in manifest['imported_textures']}
        self.assertEqual(imported['imported/test_brick']['source_note'], 'User-generated test texture')
        self.assertEqual(imported['imported/test_brick']['schema'], 1)
        self.assertEqual(imported['imported/cliff']['dimensions'], [64, 256])
        self.assertEqual(imported['imported/cliff']['schema'], 2)
        self.assertEqual(struct.unpack_from('<HH', (staged / 'cliff.tga').read_bytes(), 12), (64, 256))
        for filename, digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((output / filename).read_bytes()).hexdigest(), digest)
        # Don't silently fall back to grayscale when a registered TGA goes missing.
        (collection / 'test_brick.tga').unlink()
        with self.assertRaises((OSError, RuntimeError)):
            stage_runtime.stage_runtime(self.root, 'build-runtime-broken-import')
        self.assertFalse((self.root / 'build-runtime-broken-import').exists())
        self.assertFalse(list(self.root.glob('build-runtime-stage-*')))

    def test_staging_manifest_isolation_and_original_inputs(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        output = stage_runtime.stage_runtime(self.root)
        for relative, content in before.items():
            self.assertEqual((self.root / relative).read_bytes(), content)
        self.assertFalse((self.root / 'mygame/pics').exists())
        self.assertTrue((output / 'mygame/gamex86_64.dll').is_file())
        self.assertFalse((output / 'gamex86_64.dll').exists())
        self.assertTrue((output / 'dependency.dll').is_file())
        self.assertTrue((output / 'q2proded.exe').is_file())
        self.assertFalse(list(output.rglob('*.pak')))
        self.assertFalse(list(output.rglob('*.map')))
        manifest = json.loads((output / 'manifest.json').read_text())
        paths = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
        self.assertEqual(set(manifest['files']), paths - {'manifest.json'})
        for slot in ('heathen_axe', 'heathen_loot', 'heathen_shield'):
            for name in ('model.md2', 'skin.tga'):
                self.assertIn('mygame/models/' + slot + '/' + name, manifest['files'])
                self.assertTrue((output / 'mygame/models' / slot / name).is_file())
        for path, digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((output / path).read_bytes()).hexdigest(), digest)
        command = (output / 'launch-test.cmd').read_bytes()
        self.assertIn(b'+set libdir "."', command)
        self.assertIn(b'+set homedir ""', command)
        self.assertIn(b'+set net_ip "127.0.0.1"', command)
        self.assertIn(b'+set net_enable_ipv6 0', command)
        self.assertIn(b'\r\n', command)
        self.assertEqual((output / 'baseq2/q2pro.menu').read_bytes(),
                         (self.root / 'mygame/q2pro.menu').read_bytes())
        self.assertEqual((output / 'mygame/q2pro.menu').read_bytes(),
                         (self.root / 'mygame/q2pro.menu').read_bytes())
        self.assertFalse(list(self.root.glob('build-runtime-stage-*')))

    def test_existing_runtime_is_never_overwritten(self):
        output = stage_runtime.stage_runtime(self.root)
        (output / 'keep.txt').write_text('user data')
        with self.assertRaisesRegex(RuntimeError, 'already exists'):
            stage_runtime.stage_runtime(self.root)
        self.assertEqual((output / 'keep.txt').read_text(), 'user data')
        other = stage_runtime.stage_runtime(self.root, 'build-runtime-02')
        self.assertNotEqual(output, other)

    def test_bad_names_missing_inputs_and_wrong_architecture(self):
        for name in ('../build-runtime', 'build', '/tmp/build-runtime', 'build-runtime/subdir'):
            with self.assertRaises(RuntimeError):
                stage_runtime.stage_runtime(self.root, name)
        executable = self.root / 'build/q2pro.exe'
        data = fake_pe()
        struct.pack_into('<H', data, 68, 0x14C)
        executable.write_bytes(data)
        with self.assertRaisesRegex(RuntimeError, 'Windows x64'):
            stage_runtime.stage_runtime(self.root)
        executable.unlink()
        with self.assertRaisesRegex(RuntimeError, 'Required input'):
            stage_runtime.stage_runtime(self.root)
        self.assertFalse((self.root / 'build-runtime').exists())

    def test_missing_or_changed_receipt_map_or_bsp_is_rejected(self):
        original = self.receipt.read_bytes()
        self.receipt.unlink()
        with self.assertRaisesRegex(RuntimeError, 'receipt'):
            stage_runtime.stage_runtime(self.root)
        self.receipt.write_bytes(original)
        for path in (self.bsp, self.root / 'mygame/maps/tpp_test.map'):
            old = path.read_bytes()
            path.write_bytes(old + b'changed')
            with self.assertRaisesRegex(RuntimeError, 'receipt'):
                stage_runtime.stage_runtime(self.root)
            path.write_bytes(old)
        self.assertFalse((self.root / 'build-runtime').exists())

    def test_join_launcher_is_loopback_only_and_selects_join_config(self):
        output = stage_runtime.stage_runtime(self.root)
        command = (output / 'launch-join.cmd').read_bytes()
        self.assertIn(b'cd /d "%~dp0"\r\n', command)
        self.assertIn(b'+set net_ip "127.0.0.1"', command)
        self.assertIn(b'+set net_enable_ipv6 0', command)
        self.assertIn(b'+set net_port 27910 +set net_clientport -1', command)
        self.assertTrue(command.endswith(b'+exec heathen-join-test.cfg\r\n'))
        self.assertNotIn(b'+map ', command)
        self.assertNotIn(b'+exec heathen-test.cfg', command)
        self.assertIn('heathen-perf-on.cfg', stage_runtime.RUNTIME_CONFIGS)
        self.assertIn('heathen-perf-off.cfg', stage_runtime.RUNTIME_CONFIGS)
        for name in stage_runtime.RUNTIME_CONFIGS:
            self.assertEqual((output / 'mygame' / name).read_bytes(),
                             (self.root / 'mygame' / name).read_bytes())

    def test_separate_profiles_do_not_import_or_share_saved_config(self):
        host = stage_runtime.stage_runtime(self.root, 'build-runtime-coop-host')
        (host / 'mygame/config.cfg').write_text('seta cl_thirdperson_side "12"\n')
        guest = stage_runtime.stage_runtime(self.root, 'build-runtime-coop-guest')
        self.assertFalse((guest / 'mygame/config.cfg').exists())
        (guest / 'mygame/config.cfg').write_text('seta cl_thirdperson_side "-20"\n')
        self.assertEqual((host / 'mygame/config.cfg').read_text(),
                         'seta cl_thirdperson_side "12"\n')
        self.assertNotEqual(host, guest)

    def test_missing_join_config_fails_before_creating_runtime(self):
        (self.root / 'mygame/heathen-join-test.cfg').unlink()
        with self.assertRaisesRegex(RuntimeError, 'Required input'):
            stage_runtime.stage_runtime(self.root)
        self.assertFalse((self.root / 'build-runtime').exists())

    def test_selected_map_staging_uses_its_receipt_and_only_changes_staged_host(self):
        source = self.root / 'mygame/maps/tpp_sandbox.map'
        source.write_bytes(b'// local authored sandbox\n')
        bsp = self.root / 'build-maps/tpp_sandbox/tpp_sandbox.bsp'
        bsp.parent.mkdir(parents=True)
        bsp.write_bytes(self.bsp.read_bytes() + b'sandbox')
        receipt = bsp.parent / 'build-success.json'
        receipt.write_text(json.dumps({
            'schema': 1,
            'map_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'bsp_sha256': hashlib.sha256(bsp.read_bytes()).hexdigest(),
        }))
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        output = stage_runtime.stage_runtime(self.root, 'build-runtime-sandbox', 'tpp_sandbox')
        for path, data in before.items():
            self.assertEqual((self.root / path).read_bytes(), data)
        self.assertEqual((output / 'mygame/maps/tpp_sandbox.bsp').read_bytes(), bsp.read_bytes())
        self.assertFalse((output / 'mygame/maps/tpp_test.bsp').exists())
        host = (output / 'mygame/heathen-test.cfg').read_bytes()
        self.assertIn(b'map tpp_sandbox\n', host)
        self.assertLess(host.index(b'set g_protocol_extensions 1'),
                        host.index(b'map tpp_sandbox\n'))
        self.assertNotIn(b'map tpp_test', host)
        self.assertEqual((output / 'mygame/heathen-join-test.cfg').read_bytes(),
                         (self.root / 'mygame/heathen-join-test.cfg').read_bytes())
        for name in generate_blockout.MATERIALS:
            path = output / 'mygame/textures/heathen' / (name + '.wal')
            self.assertTrue(path.is_file())
            self.assertEqual(path.read_bytes(), generate_blockout.material_wal(name))
        manifest = json.loads((output / 'manifest.json').read_text())
        self.assertEqual(manifest['map'], 'tpp_sandbox')
        for path, digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((output / path).read_bytes()).hexdigest(), digest)
        source.write_bytes(b'// a newer unsaved-to-build revision\n')
        with self.assertRaisesRegex(RuntimeError, 'differs from successful build receipt'):
            stage_runtime.stage_runtime(self.root, 'build-runtime-stale-sandbox', 'tpp_sandbox')
        self.assertFalse((self.root / 'build-runtime-stale-sandbox').exists())
        receipt.unlink()
        with self.assertRaisesRegex(RuntimeError, 'Missing successful map-build receipt'):
            stage_runtime.stage_runtime(self.root, 'build-runtime-no-sandbox-receipt', 'tpp_sandbox')
        self.assertFalse((self.root / 'build-runtime-no-sandbox-receipt').exists())

    def test_map_selection_cannot_escape_or_fall_back_to_default(self):
        for name in ('../tpp_test', 'tpp_test.map', 'test;quit', 'C:/maps', 'con'):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                stage_runtime.stage_runtime(self.root, map_name=name)
        with self.assertRaisesRegex(RuntimeError, 'Required input'):
            stage_runtime.stage_runtime(self.root, map_name='tpp_sandbox')
        self.assertFalse((self.root / 'build-runtime').exists())
        self.assertFalse(list(self.root.glob('build-runtime-stage-*')))

    def test_selected_host_config_rewrite_is_exact_and_preserves_crlf(self):
        for newline in (b'\n', b'\r\n'):
            config = newline.join((b'// map tpp_test', b'exec common.cfg', b'map tpp_test', b''))
            expected = newline.join((b'// map tpp_test', b'exec common.cfg', b'map tpp_sandbox', b''))
            self.assertEqual(stage_runtime.host_config_for_map(config, 'tpp_sandbox'), expected)
            self.assertEqual(stage_runtime.host_config_for_map(config, 'tpp_test'), config)
        for config in (b'// no startup\n', b'map tpp_test\nmap tpp_test\n',
                       b'map tpp_test; quit\n'):
            with self.assertRaisesRegex(RuntimeError, 'exactly one'):
                stage_runtime.host_config_for_map(config, 'tpp_sandbox')

    def test_invalid_host_startup_fails_before_staging(self):
        (self.root / 'mygame/heathen-test.cfg').write_text('// missing startup command\n')
        with self.assertRaisesRegex(RuntimeError, 'exactly one'):
            stage_runtime.stage_runtime(self.root)
        self.assertFalse((self.root / 'build-runtime').exists())
        self.assertFalse(list(self.root.glob('build-runtime-stage-*')))

    def test_generation_failure_cleans_partial_stage_only(self):
        with patch.object(stage_runtime, 'generate_runtime_assets', side_effect=OSError('test failure')):
            with self.assertRaises(OSError):
                stage_runtime.stage_runtime(self.root)
        self.assertFalse((self.root / 'build-runtime').exists())
        self.assertFalse(list(self.root.glob('build-runtime-stage-*')))
        self.assertTrue((self.root / 'mygame/maps/tpp_test.map').exists())


if __name__ == '__main__':
    unittest.main()
