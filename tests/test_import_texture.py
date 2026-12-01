"""PNG decoding, color-preserving exports and receipt validation; no image deps."""

import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import import_texture as textures


def chunk(kind, payload):
    return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', zlib.crc32(kind + payload))


def png(width=64, height=64, channels=4, pixels=None, filters=(0,), depth=8,
        color=None, interlace=0, raw_override=None, extra=b''):
    if pixels is None:
        pixels = bytes((100, 60, 20, 255)[:channels]) * (width * height)
    raw = bytearray()
    stride = width * channels
    previous = bytes(stride)
    for y in range(height):
        row = pixels[y * stride:(y + 1) * stride]
        method = filters[y % len(filters)]
        raw.append(method)
        for x, value in enumerate(row):
            left = row[x - channels] if x >= channels else 0
            above = previous[x]
            corner = previous[x - channels] if x >= channels else 0
            predictor = (0 if method == 0 else left if method == 1 else above if method == 2
                         else (left + above) // 2 if method == 3 else textures.paeth(left, above, corner))
            raw.append((value - predictor) & 255)
        previous = row
    header = struct.pack('>IIBBBBB', width, height, depth,
                         color if color is not None else (2 if channels == 3 else 6), 0, 0, interlace)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + extra +
            chunk(b'IDAT', zlib.compress(raw if raw_override is None else raw_override)) + chunk(b'IEND', b''))


class PngTests(unittest.TestCase):
    def test_rgb_rgba_all_filters_and_split_idat(self):
        for channels in (3, 4):
            rgb = bytes((x * 11 + y * 37 + c * 67) % 256
                        for y in range(7) for x in range(9) for c in range(3))
            pixels = (rgb if channels == 3 else b''.join(rgb[i:i + 3] + b'\xff'
                                                       for i in range(0, len(rgb), 3)))
            for filters in ((0,), (1,), (2,), (3,), (4,), (0, 1, 2, 3, 4)):
                data = png(9, 7, channels, pixels, filters)
                self.assertEqual(textures.decode_png(data), (9, 7, rgb))
            # Multiple consecutive IDATs are legal, even split mid-zlib-stream.
            size = struct.unpack_from('>I', data, 33)[0]
            compressed = data[41:41 + size]
            split = data[:33] + chunk(b'IDAT', compressed[:3]) + chunk(b'IDAT', compressed[3:]) + chunk(b'IEND', b'')
            self.assertEqual(textures.decode_png(split), (9, 7, rgb))

    def test_malformed_unsupported_and_transparent_pngs_fail(self):
        good = png()
        corrupt = bytearray(good)
        corrupt[30] ^= 1
        cases = [b'not png', good[:-1], bytes(corrupt), good + b'trailing',
                 png(depth=16), png(color=3), png(interlace=1),
                 png(pixels=bytes((100, 60, 20, 0)) * 4096),
                 png(extra=chunk(b'tRNS', b'\0' * 6)),
                 png(extra=chunk(b'acTL', bytes(8))),
                 png(extra=chunk(b'ABCD', b'unsupported critical chunk')),
                 png(raw_override=bytes((1 + 64 * 4) * 64 - 1)),
                 png(raw_override=bytes((1 + 64 * 4) * 64 + 1)),
                 png(raw_override=b'\x05' + bytes((1 + 64 * 4) * 64 - 1)),
                 # Bounded inflater rejects a large decompressed stream.
                 png(raw_override=bytes(2 * 1024 * 1024))]
        for number, data in enumerate(cases):
            with self.subTest(number=number), self.assertRaises(RuntimeError):
                textures.decode_png(data)
        huge = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 4097, 64, 8, 6, 0, 0, 0))
        with self.assertRaisesRegex(RuntimeError, 'dimensions'):
            textures.decode_png(huge)

    def test_area_average_not_nearest_and_no_upscaling(self):
        # Every 2x2 source block: red, green, blue, white -> neutral 127 gray.
        rgb = bytes(channel for y in range(128) for x in range(128)
                    for channel in (((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255))
                                    [(y % 2) * 2 + x % 2]))
        self.assertEqual(textures.downsample(128, 128, rgb, 64), bytes([127]) * 64 * 64 * 3)
        for width, height, size in ((32, 32, 64), (100, 100, 64), (128, 96, 64), (64, 64, 32)):
            with self.assertRaises(RuntimeError):
                textures.downsample(width, height, bytes(width * height * 3), size)


class RectangleTests(unittest.TestCase):
    def test_legacy_square_export_bytes_are_unchanged(self):
        # Golden hashes from the already Windows-verified square importer.
        rgb = bytes((100, 60, 20)) * 4096
        self.assertEqual(textures.digest(textures.encode_wal('test_brick', 64, rgb)),
                         '90e3901a2b57f91d8175eaaba1889c81516fb05fcfa7585f84ec2d9eda92e99a')
        self.assertEqual(textures.digest(textures.encode_tga(64, rgb)),
                         '3255ca28f8d9f463c050752507fcd6d2f7dc08924cc386d7826b56c1ffd6b07d')

    def test_explicit_packed_art_aspect_is_opt_in_and_never_upscales(self):
        self.assertEqual(textures.target_dimensions(1024, 1024, 128), (128, 128))
        self.assertEqual(textures.target_dimensions(1024, 1024, 128, '1:4'), (128, 512))
        self.assertEqual(textures.target_dimensions(1024, 1024, 128, '4:1'), (512, 128))
        for aspect in ('bad', '1:8', [], None):
            with self.assertRaises(RuntimeError):
                textures.target_dimensions(1024, 1024, 128, aspect)
        for width, height in ((128, 128), (1024, 1000)):
            with self.assertRaises(RuntimeError):
                textures.target_dimensions(width, height, 128, '1:4')

    def test_explicit_aspect_averages_both_axes_without_crop_or_flip(self):
        rgb = bytes(c for y in range(512) for x in range(512)
                    for c in (x % 256, y % 256, (x + y) % 256))
        for aspect, ow, oh in (('1:4', 128, 512), ('4:1', 512, 128)):
            result = textures.downsample(512, 512, rgb, 128, aspect)
            self.assertEqual(len(result), ow * oh * 3)
            sx, sy = 512 // ow, 512 // oh
            for x, y in ((0, 0), (ow - 1, 0), (0, oh - 1), (ow - 1, oh - 1)):
                expected = bytes(sum(rgb[((y * sy + dy) * 512 + x * sx + dx) * 3 + c]
                                     for dy in range(sy) for dx in range(sx)) // (sx * sy)
                                 for c in range(3))
                self.assertEqual(result[(y * ow + x) * 3:(y * ow + x) * 3 + 3], expected)

    def test_1024_by_4096_png_decodes_within_existing_pixel_budget(self):
        row = b'\0' + bytes((5, 9, 17)) * 1024
        data = (b'\x89PNG\r\n\x1a\n' +
                chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 4096, 8, 2, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(row * 4096)) + chunk(b'IEND', b''))
        width, height, rgb = textures.decode_png(data)
        self.assertEqual((width, height), (1024, 4096))
        self.assertEqual(len(rgb), width * height * 3)
        self.assertEqual(rgb[:3], bytes((5, 9, 17)))
        self.assertEqual(rgb[-3:], bytes((5, 9, 17)))

    def test_short_edge_targets_preserve_supported_aspects(self):
        for short in (64, 128):
            for ratio in (1, 2, 4):
                for width, height in ((short, short * ratio), (short * ratio, short)):
                    self.assertEqual(textures.target_dimensions(width * 3, height * 3, short),
                                     (width, height))
        self.assertEqual(textures.target_dimensions(1024, 4096, 64), (64, 256))
        self.assertEqual(textures.target_dimensions(1024, 4096, 128), (128, 512))
        for width, height in ((64, 192), (64, 512), (65, 256), (128, 513)):
            with self.subTest(width=width, height=height), self.assertRaises(RuntimeError):
                textures.target_dimensions(width, height, 64)
        for dimensions in (None, [64], [64, 256, 1], [64.0, 256], [True, 256], [256, 256], [64, 1024]):
            with self.assertRaises(RuntimeError):
                textures.export_dimensions(dimensions)

    def test_rectangle_downsampling_orientation_and_all_mips(self):
        for width, height in ((128, 512), (512, 128)):
            # Distinct corners/gradients show row stride/orientation mistakes.
            rgb = bytes(c for y in range(height) for x in range(width)
                        for c in (x % 256, y % 256, (x + y) % 256))
            ow, oh = textures.target_dimensions(width, height, 64)
            result = textures.downsample(width, height, rgb, 64)
            self.assertEqual(len(result), ow * oh * 3)
            for x, y in ((0, 0), (ow - 1, 0), (0, oh - 1), (ow - 1, oh - 1)):
                expected = bytes(sum(rgb[((y * 2 + dy) * width + x * 2 + dx) * 3 + c]
                                     for dy in range(2) for dx in range(2)) // 4 for c in range(3))
                self.assertEqual(result[(y * ow + x) * 3:(y * ow + x) * 3 + 3], expected)
            tga = textures.encode_tga((ow, oh), result)
            self.assertEqual(struct.unpack_from('<HH', tga, 12), (ow, oh))
            self.assertEqual(tga[18:21], result[:3][::-1])
            self.assertEqual(tga[-3:], result[-3:][::-1])
            wal = textures.encode_wal('cliff', (ow, oh), result)
            header = struct.unpack_from('<32s6I32s3I', wal)
            self.assertEqual(header[1:3], (ow, oh))
            self.assertEqual(header[7:], (bytes(32), 0, 1, 0))
            offset = 100
            previous = None
            for level in range(4):
                w, h = ow >> level, oh >> level
                self.assertEqual(header[3 + level], offset)
                mip = wal[offset:offset + w * h]
                if previous is not None:
                    pw = w * 2
                    expected = bytes(sum(previous[(y * 2 + dy) * pw + x * 2 + dx]
                                         for dy in range(2) for dx in range(2)) // 4
                                     for y in range(h) for x in range(w))
                    self.assertEqual(mip, expected)
                self.assertNotIn(255, mip)
                previous = mip
                offset += w * h
            self.assertEqual(len(wal), offset)

    def test_source_pixel_limit_before_decompression(self):
        for width, height in ((4096, 4096), (2048, 4096)):
            data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
            with self.assertRaisesRegex(RuntimeError, 'total pixels'):
                textures.decode_png(data)


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='heathen texture import ')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'test-brick.png'
        self.source.write_bytes(png())
        self.directory = self.root / 'mygame/textures/imported'

    def export(self, **kwargs):
        return textures.import_texture(self.source, 'test_brick', source_note='Own generated art; test fixture',
                                       root=self.root, **kwargs)

    def test_export_preserves_color_source_and_palette_and_all_mips(self):
        palette = self.root / 'mygame/pics/colormap.pcx'
        palette.parent.mkdir(parents=True)
        palette.write_bytes(b'existing palette must not change')
        original = self.source.read_bytes()
        paths = self.export()
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(palette.read_bytes(), b'existing palette must not change')
        receipt, files = textures.read_import(self.directory, 'test_brick')
        self.assertEqual(set(files), {'test_brick.wal', 'test_brick.tga', 'test_brick.texture.json'})
        self.assertEqual(receipt['material'], 'imported/test_brick')
        self.assertEqual(receipt['source_sha256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(receipt['source_dimensions'], [64, 64])
        tga = paths[1].read_bytes()
        self.assertEqual(struct.unpack_from('<HHBB', tga, 12), (64, 64, 24, 32))
        self.assertEqual(tga[18:], bytes((20, 60, 100)) * 4096) # True color, BGR.
        wal = paths[0].read_bytes()
        header = struct.unpack_from('<32s6I32s3I', wal)
        self.assertEqual(header[0].rstrip(b'\0'), b'imported/test_brick')
        self.assertEqual(header[1:7], (64, 64, 100, 4196, 5220, 5476))
        self.assertEqual(header[7:], (bytes(32), 0, 1, 0))
        luminance = (77 * 100 + 150 * 60 + 29 * 20 + 128) >> 8
        self.assertEqual(set(wal[100:]), {luminance})
        self.assertEqual(len(wal), 5540)
        self.assertEqual(textures.registered_imports(self.root / 'mygame'), [(receipt, files)])

    def test_native_128_export_preserves_every_rgb_pixel(self):
        rgb = bytes(c for y in range(128) for x in range(128)
                    for c in ((x * 11 + y * 7) % 256, (x * 3 + y * 17) % 256,
                              (x * 19 + y * 5) % 256))
        rgba = b''.join(rgb[i:i + 3] + b'\xff' for i in range(0, len(rgb), 3))
        original = png(128, 128, 4, rgba, filters=(0, 1, 2, 3, 4))
        self.source.write_bytes(original)
        paths = self.export(size=128)
        tga = paths[1].read_bytes()
        self.assertEqual(struct.unpack_from('<HHBB', tga, 12), (128, 128, 24, 32))
        bgr = tga[18:]
        restored = bytearray(bgr)
        restored[0::3], restored[2::3] = bgr[2::3], bgr[0::3]
        self.assertEqual(bytes(restored), rgb)  # No averaging/quantization of color export.
        self.assertEqual(self.source.read_bytes(), original)
        receipt, files = textures.read_import(self.directory, 'test_brick')
        self.assertEqual(receipt['source_dimensions'], [128, 128])
        self.assertEqual(receipt['size'], 128)
        self.assertEqual(receipt['tga_sha256'], textures.digest(tga))

    def test_explicit_aspect_receipt_roundtrip_and_tampering(self):
        self.source.write_bytes(png(512, 512, 3))
        self.export(size=128, aspect='1:4')
        receipt, files = textures.read_import(self.directory, 'test_brick')
        self.assertEqual(receipt['dimensions'], [128, 512])
        self.assertEqual(receipt['source_dimensions'], [512, 512])
        self.assertEqual(receipt['aspect_override'], '1:4')
        path = self.directory / 'test_brick.texture.json'
        for patch in ({'aspect_override': '4:1'}, {'aspect_override': []},
                      {'source_dimensions': [128, 128]}, {'source_dimensions': 'bad'}):
            path.write_text(json.dumps(dict(receipt, **patch)))
            with self.assertRaises(RuntimeError):
                textures.read_import(self.directory, 'test_brick')
        path.write_text(json.dumps(receipt))
        self.assertEqual(textures.registered_imports(self.root / 'mygame')[0][0], receipt)

    def test_rectangle_receipt_roundtrip_replace_and_legacy_coexistence(self):
        self.export()  # Existing v1 square remains unchanged while adding cliff.
        legacy = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        cliff = self.root / 'tall-cliff.png'
        cliff.write_bytes(png(128, 512, 3))
        original = cliff.read_bytes()
        paths = textures.import_texture(cliff, 'cliff', source_note='Own cliff fixture', root=self.root)
        receipt, files = textures.read_import(self.directory, 'cliff')
        self.assertEqual(receipt['schema'], 2)
        self.assertEqual(receipt['dimensions'], [64, 256])
        self.assertNotIn('size', receipt)
        self.assertEqual(cliff.read_bytes(), original)
        for name, data in legacy.items():
            self.assertEqual((self.directory / name).read_bytes(), data)
        self.assertEqual(len(textures.registered_imports(self.root / 'mygame')), 2)
        # An explicit reimport can change aspect/dimensions, not the source.
        textures.import_texture(cliff, 'cliff', size=128, source_note='Own cliff fixture',
                                replace=True, root=self.root)
        receipt, files = textures.read_import(self.directory, 'cliff')
        self.assertEqual(receipt['dimensions'], [128, 512])
        self.assertEqual(struct.unpack_from('<HH', paths[1].read_bytes(), 12), (128, 512))
        receipt_path = paths[2]
        for invalid in ([64, 1024], [64], [64.0, 256], None, '../../cliff'):
            broken = dict(receipt, dimensions=invalid)
            receipt_path.write_text(json.dumps(broken))
            with self.assertRaises(RuntimeError):
                textures.read_import(self.directory, 'cliff')
        # Valid dimensions with wrong file sizes cannot be accepted either.
        receipt_path.write_text(json.dumps(dict(receipt, dimensions=[64, 256])))
        with self.assertRaises(RuntimeError):
            textures.read_import(self.directory, 'cliff')
        receipt_path.write_text(json.dumps(dict(receipt, size=64)))
        with self.assertRaises(RuntimeError):
            textures.read_import(self.directory, 'cliff')

    def test_white_fallback_never_uses_transparent_index(self):
        wal = textures.encode_wal('white', 64, bytes([255]) * 64 * 64 * 3)
        self.assertEqual(set(wal[100:]), {254})

    def test_renderer_has_default_tga_override_support(self):
        root = Path(__file__).resolve().parents[1]
        options = (root / 'meson_options.txt').read_text()
        self.assertIn("option('tga',\n  type: 'boolean',\n  value: true,", options)
        images = (root / 'src/refresh/images.c').read_text()
        self.assertIn('{ "tga", IMG_LoadTGA }', images)
        self.assertIn('Cvar_Get("r_override_textures", "1", CVAR_FILES)', images)
        self.assertIn('Cvar_Get("r_texture_overrides", "-1", CVAR_FILES)', images)
        self.assertIn('else if (need_override_image(image->type, fmt))', images)

    def test_1024_source_to_128_and_orientation(self):
        # Same dimensions/type as the user's screenshot, not their actual image.
        # Top half red, bottom half blue verifies origin is not vertically flipped.
        self.source.write_bytes(png(1024, 1024, 3,
                                   bytes((255, 0, 0)) * 1024 * 512 + bytes((0, 0, 255)) * 1024 * 512))
        paths = self.export(size=128)
        tga = paths[1].read_bytes()
        self.assertEqual(tga[18:21], bytes((0, 0, 255)))
        self.assertEqual(tga[-3:], bytes((255, 0, 0)))
        self.assertEqual(len(tga), 18 + 128 * 128 * 3)
        textures.read_import(self.directory, 'test_brick')

    def test_explicit_replace_and_stale_exports_rejected(self):
        self.export()
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        with self.assertRaisesRegex(RuntimeError, 'Export exists'):
            self.export()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.directory.iterdir()})
        self.source.write_bytes(png(pixels=bytes((30, 60, 90, 255)) * 4096))
        self.export(replace=True)
        receipt, files = textures.read_import(self.directory, 'test_brick')
        self.assertEqual(receipt['source_sha256'], textures.digest(self.source.read_bytes()))
        (self.directory / 'test_brick.tga').write_bytes(b'manually edited')
        with self.assertRaises(RuntimeError):
            self.export(replace=True)
        with self.assertRaises(RuntimeError):
            textures.registered_imports(self.root / 'mygame')
        self.assertEqual((self.directory / 'test_brick.tga').read_bytes(), b'manually edited')

    def test_unregistered_outputs_not_overwritten_and_unsupported_png_no_outputs(self):
        self.directory.mkdir(parents=True)
        sentinel = self.directory / 'test_brick.wal'
        sentinel.write_bytes(b'user material')
        for replace in (False, True):
            with self.assertRaises((RuntimeError, OSError)):
                self.export(replace=replace)
        self.assertEqual(sentinel.read_bytes(), b'user material')
        self.assertEqual(list(self.directory.iterdir()), [sentinel])
        self.source.write_bytes(png(interlace=1))
        with self.assertRaises(RuntimeError):
            textures.import_texture(self.source, 'other', source_note='own art', root=self.root)
        self.assertFalse((self.directory / 'other.wal').exists())

    def test_unsafe_names_notes_and_receipt_paths_rejected(self):
        for name in ('../bad', 'custom/brick', 'Brick', 'test-brick', 'brick.wal', '', 'a' * 23, 'nul', 'com1'):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                textures.import_texture(self.source, name, source_note='own art', root=self.root)
        with self.assertRaises(RuntimeError):
            textures.import_texture(self.source, 'valid', source_note='', root=self.root)
        self.assertFalse(self.directory.exists())
        self.export()
        receipt_path = self.directory / 'test_brick.texture.json'
        receipt = json.loads(receipt_path.read_text())
        receipt['material'] = '../../somewhere'
        receipt_path.write_text(json.dumps(receipt))
        with self.assertRaises(RuntimeError):
            textures.registered_imports(self.root / 'mygame')

    def test_tga_and_wal_hash_and_content_validation(self):
        self.export()
        receipt_path = self.directory / 'test_brick.texture.json'
        original_receipt = receipt_path.read_bytes()
        for suffix in ('tga', 'wal'):
            path = self.directory / ('test_brick.' + suffix)
            original = path.read_bytes()
            changed = bytearray(original)
            changed[0] ^= 1
            path.write_bytes(changed)
            with self.assertRaisesRegex(RuntimeError, 'differs from receipt'):
                textures.read_import(self.directory, 'test_brick')
            receipt = json.loads(original_receipt)
            receipt[suffix + '_sha256'] = textures.digest(changed)
            receipt_path.write_text(json.dumps(receipt))
            with self.assertRaises(RuntimeError):
                textures.read_import(self.directory, 'test_brick')
            path.write_bytes(original)
            receipt_path.write_bytes(original_receipt)

    @unittest.skipUnless(hasattr(Path, 'symlink_to'), 'Requires symlink support')
    def test_export_directory_and_files_cannot_be_symlinks(self):
        outside = self.root / 'outside'
        outside.mkdir()
        self.directory.parent.mkdir(parents=True)
        try:
            self.directory.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest('Symlinks not permitted')
        with self.assertRaises(RuntimeError):
            self.export()
        self.assertEqual(list(outside.iterdir()), [])
        self.directory.unlink()
        self.export()
        path = self.directory / 'test_brick.tga'
        data = path.read_bytes()
        path.unlink()
        target = outside / 'material.tga'
        target.write_bytes(data)
        path.symlink_to(target)
        with self.assertRaises(RuntimeError):
            textures.read_import(self.directory, 'test_brick')


if __name__ == '__main__':
    unittest.main()
