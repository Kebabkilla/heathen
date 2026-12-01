"""Validate repeated study sky generation and explicit staging (not sky rendering)."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import import_sky_study as sky
import generate_blockout
from test_import_texture import png
import test_runtime_tools


class SkyTests(unittest.TestCase):
    def test_marker_flags_and_fgd(self):
        data = generate_blockout.sky_marker_wal()
        header = struct.unpack_from('<32s6I32s3I', data)
        self.assertEqual(header[0].rstrip(b'\0'), b'heathen/sky')
        self.assertEqual(header[7:], (bytes(32), 4, 1, 0))
        self.assertEqual(data[100:], generate_blockout.blockout_wal()[100:])
        root = Path(__file__).resolve().parents[1]
        self.assertIn('sky(string)', (root / 'game.fgd').read_text())

    def test_roundtrip_no_overwrite_and_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'cloud.png'
            original = png(128, 128)
            source.write_bytes(original)
            sky.import_sky(source, source_note='Own study fixture', root=root)
            self.assertEqual(source.read_bytes(), original)
            imports = sky.registered_skies(root / 'mygame')
            receipt, files = imports[0]
            self.assertEqual(len(files), 7)
            self.assertEqual(receipt['mode'], 'repeated-study')
            images = [data for name, data in files.items() if name.endswith('.tga')]
            self.assertEqual(len(images), 6)
            self.assertTrue(all(data == images[0] for data in images))
            with self.assertRaisesRegex(RuntimeError, 'exists'):
                sky.import_sky(source, source_note='Own study fixture', root=root)
            face = root / 'mygame/env/heathen_cloud_studyrt.tga'
            modified = bytearray(face.read_bytes()); modified[-1] ^= 1
            face.write_bytes(modified)
            with self.assertRaisesRegex(RuntimeError, 'differs'):
                sky.registered_skies(root / 'mygame')

    def test_unsafe_and_wrong_size_fail_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'cloud.png'; source.write_bytes(png())
            with self.assertRaisesRegex(RuntimeError, '128x128'):
                sky.import_sky(source, source_note='own', root=root)
            for name in ('../escape', 'some/path', 'nul'):
                with self.assertRaises(RuntimeError):
                    sky.import_sky(source, name=name, source_note='own', root=root)
            self.assertFalse((root / 'mygame').exists())


class SkyStageTest(unittest.TestCase):
    setUp = test_runtime_tools.StagingTests.setUp

    def test_exact_sky_files_staged_and_manifest_hashed(self):
        import stage_runtime
        import hashlib
        source = self.root / 'cloud.png'; source.write_bytes(png(128, 128))
        sky.import_sky(source, source_note='Own test art', root=self.root)
        (self.root / 'mygame/env/unregistered.tga').write_bytes(b'not copied')
        output = stage_runtime.stage_runtime(self.root)
        environment = output / 'mygame/env'
        self.assertEqual(len(list(environment.iterdir())), 7)
        self.assertFalse((environment / 'unregistered.tga').exists())
        manifest = json.loads((output / 'manifest.json').read_text())
        self.assertEqual(manifest['sky_studies'][0]['name'], 'heathen_cloud_study')
        for path in environment.iterdir():
            self.assertEqual(manifest['files'][path.relative_to(output).as_posix()],
                             hashlib.sha256(path.read_bytes()).hexdigest())
        (self.root / 'mygame/env/heathen_cloud_studyrt.tga').unlink()
        with self.assertRaises((OSError, RuntimeError)):
            stage_runtime.stage_runtime(self.root, 'build-runtime-broken-sky')
        self.assertFalse((self.root / 'build-runtime-broken-sky').exists())
