"""Read-only ground preview, ordered edge diagnostics and bounded inputs."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit_ground as ground
from import_texture import decode_png
from test_import_texture import png


class GroundAuditTests(unittest.TestCase):
    def test_preview_png_preserves_all_source_colors_exactly(self):
        rgb = bytes((x * 17 + y * 31 + c * 67) % 256
                    for y in range(128) for x in range(128) for c in range(3))
        self.assertEqual(decode_png(ground.encode_png(rgb)), (128, 128, rgb))

    def test_constant_fields_and_directional_join_order(self):
        black = bytes(128 * 128 * 3)
        white = bytes([255]) * len(black)
        self.assertEqual(ground.interior_mean(black), (0, 0))
        self.assertEqual(ground.join_statistics(black, black),
                         {'right_to_left': (0, 0), 'bottom_to_top': (0, 0)})
        self.assertEqual(ground.join_statistics(black, white),
                         {'right_to_left': (255, 255), 'bottom_to_top': (255, 255)})
        horizontal = bytes(x for y in range(128) for x in range(128) for _ in range(3))
        vertical = bytes(y for y in range(128) for x in range(128) for _ in range(3))
        self.assertEqual(ground.interior_mean(horizontal), (1, 0))
        self.assertEqual(ground.interior_mean(vertical), (0, 1))
        self.assertEqual(ground.join_statistics(horizontal, black)['right_to_left'], (127, 127))
        self.assertEqual(ground.join_statistics(black, horizontal)['right_to_left'], (0, 0))
        self.assertEqual(ground.join_statistics(vertical, black)['bottom_to_top'], (127, 127))
        self.assertEqual(ground.join_statistics(black, vertical)['bottom_to_top'], (0, 0))
        with self.assertRaises(ValueError):
            ground.edge(black, 'invalid')

    def test_report_is_offline_escaped_and_covers_all_ordered_pairs(self):
        rgb = bytes((100, 65, 35)) * (128 * 128)
        text = ground.report([('<script>&".png', rgb), ('worn.png', rgb), ('pebbles.png', rgb)])
        self.assertNotIn('<script>', text)
        self.assertIn('&lt;script&gt;&amp;&quot;.png', text)
        self.assertNotIn('https:', text)
        self.assertNotIn('http:', text)
        self.assertEqual(text.count('<div class="repeat"'), 3)
        self.assertEqual(text.count('<div class="pairs"'), 9)
        self.assertEqual(text.count('<td>'), 27)
        self.assertIn('Not a seamlessness certificate.', text)
        self.assertIn('Rotated/flipped joins are not tested', text)

    def test_readonly_inputs_report_collision_and_rgba(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'earth.png'
            source.write_bytes(png(128, 128))
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            output = root / 'audit.html'
            self.assertEqual(ground.audit([source], output), output)
            self.assertIn('earth.png', output.read_text())
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
            report = output.read_bytes()
            with self.assertRaisesRegex(RuntimeError, 'already exists'):
                ground.audit([source], output)
            self.assertEqual(output.read_bytes(), report)
            with self.assertRaisesRegex(RuntimeError, '.html'):
                ground.audit([source], source)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
            link = root / 'linked.html'
            link.symlink_to(root / 'absent')
            with self.assertRaisesRegex(RuntimeError, 'already exists'):
                ground.audit([source], link)
            self.assertFalse((root / 'absent').exists())

    def test_invalid_png_size_alpha_and_count_publish_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'bad.png'
            output = root / 'audit.html'
            cases = [b'not a png', png(64, 64), png(128, 64),
                     png(128, 128, pixels=bytes((100, 65, 35, 0)) * (128 * 128))]
            for raw in cases:
                source.write_bytes(raw)
                with self.assertRaises(RuntimeError):
                    ground.audit([source], output)
                self.assertFalse(output.exists())
                self.assertEqual(source.read_bytes(), raw)
            for paths in ([], [source] * 4):
                with self.assertRaisesRegex(RuntimeError, 'one to three'):
                    ground.audit(paths, output)
                self.assertFalse(output.exists())
            with self.assertRaises(RuntimeError):
                ground.audit([root / 'missing.png'], output)
            with self.assertRaises(RuntimeError):
                ground.report([('bad', b'')])


if __name__ == '__main__':
    unittest.main()
