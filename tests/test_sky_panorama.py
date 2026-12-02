"""Direction-aware panorama projection, edge continuity and isolated staging."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import import_sky_panorama as sky
import stage_runtime
from test_import_texture import png
import test_runtime_tools


def panorama():
    width, height = 256, 128
    # Constant poles, duplicated horizontal wrap, distinct directional colors.
    rgb = bytearray()
    for y in range(height):
        for x in range(width):
            rgb.extend((x % (width-1) if y not in (0, height-1) else 0, y, 77))
    return width, height, bytes(rgb)


class PanoramaTests(unittest.TestCase):
    def test_shared_cube_edges_corners_are_identical_and_all_source_colors_retained(self):
        width, height, rgb = panorama()
        faces = sky.project(width, height, rgb, 128)
        source_colors = {rgb[i:i+3] for i in range(0, len(rgb), 3)}
        samples = {}
        for face, suffix in enumerate(sky.SUFFIXES):
            data = faces[suffix][18:]
            for y in range(128):
                for x in range(128):
                    color = data[(y*128+x)*3:(y*128+x+1)*3][::-1]
                    self.assertIn(color, source_colors)
                    if x in (0, 127) or y in (0, 127):
                        direction = sky.direction(face, x, y, 128)
                        if direction in samples:
                            self.assertEqual(samples[direction], color)
                        samples[direction] = color
        self.assertEqual(len(samples), 12*126 + 8)  # 12 shared edges, 8 corners.
        self.assertEqual(sky.direction(0, 0, 0, 3), (1, 1, 1))
        self.assertEqual(sky.sample(rgb, width, height, (0, 0, 1)), bytes((0, 0, 77)))
        # Keep the table tied to the actual legacy engine, including up/down orientation.
        root = Path(__file__).resolve().parents[1]
        table = (root / 'src/refresh/sky.c').read_text().split('st_to_vec[6][3] = {')[1].split('};')[0]
        import re
        triples = [tuple(map(int, row)) for row in re.findall(r'\{\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\}', table)]
        self.assertEqual(tuple(triples), sky.ST_TO_VEC)

    def test_bad_wrap_poles_dimensions_and_existing_exports_are_rejected(self):
        w, h, rgb = panorama()
        for offset in (0, w*3):
            bad = bytearray(rgb); bad[offset] ^= 1
            with self.assertRaisesRegex(RuntimeError, 'edge'):
                sky.project(w, h, bad, 128)
        bad = bytearray(rgb); bad[3] ^= 1
        with self.assertRaisesRegex(RuntimeError, 'pole'):
            sky.project(w, h, bad, 128)
        with self.assertRaises(RuntimeError):
            sky.project(128, 128, rgb, 128)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root / 'sky.png'
            original = png(w, h, channels=3, pixels=rgb); source.write_bytes(original)
            sky.import_panorama(source, 'own_sky', 'Own test art', 128, root)
            self.assertEqual(source.read_bytes(), original)
            receipt, files = sky.registered_panorama_skies(root / 'mygame')[0]
            self.assertEqual(receipt['mode'], 'panorama-nearest')
            self.assertEqual(len(files), 7)
            with self.assertRaisesRegex(RuntimeError, 'exists'):
                sky.import_panorama(source, 'own_sky', 'own', 128, root)
            face = root / 'mygame/env/own_skyrt.tga'
            data = bytearray(face.read_bytes()); data[-1] ^= 1; face.write_bytes(data)
            with self.assertRaisesRegex(RuntimeError, 'differs'):
                sky.registered_panorama_skies(root / 'mygame')

    def test_unsafe_names_and_symlink_exports_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); w, h, rgb = panorama()
            source = root / 'sky.png'; source.write_bytes(png(w, h, channels=3, pixels=rgb))
            for name in ('../escape', 'nul', 'bad/name'):
                with self.assertRaises(RuntimeError):
                    sky.import_panorama(source, name, 'own', 128, root)
            self.assertFalse((root / 'mygame').exists())
            (root / 'mygame').mkdir(); (root / 'outside').mkdir()
            (root / 'mygame/env').symlink_to(root / 'outside', target_is_directory=True)
            with self.assertRaisesRegex(RuntimeError, 'symlink'):
                sky.import_panorama(source, 'own_sky', 'own', 128, root)
            self.assertEqual(list((root / 'outside').iterdir()), [])


class PanoramaStageTests(unittest.TestCase):
    setUp = test_runtime_tools.StagingTests.setUp

    def test_validated_panorama_files_only_staged_and_hashed(self):
        w, h, rgb = panorama(); source = self.root / 'own.png'
        source.write_bytes(png(w, h, channels=3, pixels=rgb))
        sky.import_panorama(source, 'own_sky', 'Own art fixture', 128, self.root)
        (self.root / 'mygame/env/unregistered.tga').write_bytes(b'not copied')
        output = stage_runtime.stage_runtime(self.root)
        manifest = json.loads((output / 'manifest.json').read_text())
        self.assertEqual(manifest['panorama_skies'][0]['name'], 'own_sky')
        self.assertFalse((output / 'mygame/env/unregistered.tga').exists())
        for path in (output / 'mygame/env').iterdir():
            self.assertEqual(manifest['files'][path.relative_to(output).as_posix()], hashlib.sha256(path.read_bytes()).hexdigest())
        (self.root / 'mygame/env/own_skyup.tga').unlink()
        with self.assertRaises(OSError):
            stage_runtime.stage_runtime(self.root, 'build-runtime-invalid-sky')
        self.assertFalse((self.root / 'build-runtime-invalid-sky').exists())


if __name__ == '__main__':
    unittest.main()
