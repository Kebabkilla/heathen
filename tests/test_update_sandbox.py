"""In-place sandbox updates using compiled BSP materials; no user art/saves touched."""
import hashlib
import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_ground
import build_test_map
import import_texture
import prop_hulls
import update_sandbox


def fake_bsp(names):
    lump = b''.join(struct.pack('<8fii32si', *([0.0]*8), 0, 0,
                                n.encode('ascii').ljust(32, b'\0'), -1) for n in names)
    header = bytearray(b'IBSP' + struct.pack('<i', 38) + bytes(19*8))
    struct.pack_into('<ii', header, 8 + 5*8, len(header), len(lump))
    return bytes(header) + lump


class SandboxUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='heathen sandbox update ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'project with spaces'
        self.source = self.root / 'mygame/maps/tpp_sandbox.map'
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes((ROOT / 'mygame/maps/tpp_camp.map').read_bytes())
        self.runtime = self.root / update_sandbox.RUNTIME
        for name in ('q2pro.exe', 'mygame/gamex86_64.dll', 'launch-advanced-sky.cmd',
                     'mygame/maps/tpp_sandbox.bsp', 'mygame/save/slot/state.sav',
                     'mygame/heathen-test.cfg', 'mygame/env/sky.tga',
                     'mygame/textures/imported/unrelated.tga'):
            p = self.runtime/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'KEEP '+name.encode())
        self.out = self.runtime/'mygame/textures/imported'
        self.image = self.root/'original.png'
        self.image.write_bytes(audit_ground.encode_png(bytes((80, 90, 100))*128*128))
        import_texture.import_texture(self.image,'timber_plaster_v1',128,'fixture',root=self.root)
        self.names = ['imported/timber_plaster_v1', 'heathen/stone']

    def fake_build(self, tools, *, root, map_name, daylight):
        work = root/'build-maps'/map_name; work.mkdir(parents=True, exist_ok=True)
        bsp = fake_bsp(self.names)
        (work/(map_name+'.bsp')).write_bytes(bsp)
        compiled, count = prop_hulls.bake(self.source.read_bytes())
        receipt = {'schema': 1, 'map_sha256': hashlib.sha256(self.source.read_bytes()).hexdigest(),
                   'bsp_sha256': hashlib.sha256(bsp).hexdigest(),
                   'prop_hulls': {'version': prop_hulls.VERSION, 'count': count,
                                  'compiled_map_sha256': hashlib.sha256(compiled).hexdigest()} if count else None}
        if daylight:
            receipt['lighting'] = {'preset':'daylight-v1', 'light_args':list(build_test_map.DAYLIGHT_ARGS)}
        (work/'build-success.json').write_text(json.dumps(receipt))

    def run_update(self, **kwargs):
        with patch.object(update_sandbox, 'build_map', side_effect=self.fake_build):
            return update_sandbox.update(self.root, self.root/'ericw', daylight=True, **kwargs)

    def snapshot_runtime(self):
        return {p.relative_to(self.runtime):p.read_bytes() for p in self.runtime.rglob('*') if p.is_file()}

    def test_in_place_only_referenced_texture_and_map_idempotent(self):
        before = self.snapshot_runtime(); source = self.source.read_bytes(); png = self.image.read_bytes()
        self.assertEqual(self.run_update(), ['timber_plaster_v1'])
        after = self.snapshot_runtime()
        self.assertEqual(set(after)-set(before), {Path('mygame/textures/imported/timber_plaster_v1.wal'),
                                                 Path('mygame/textures/imported/timber_plaster_v1.tga')})
        self.assertEqual({p for p in before if before[p] != after[p]}, {Path('mygame/maps/tpp_sandbox.bsp')})
        self.assertEqual(source, self.source.read_bytes()); self.assertEqual(png,self.image.read_bytes())
        with patch.object(update_sandbox, 'atomic_write') as writer:
            self.run_update(); writer.assert_not_called()
        self.assertEqual(after,self.snapshot_runtime())

    def test_changed_runtime_material_requires_explicit_permission(self):
        target = self.out/'timber_plaster_v1.tga'; target.write_bytes(b'user runtime copy')
        before = self.snapshot_runtime()
        with self.assertRaisesRegex(RuntimeError, 'differs'):
            self.run_update()
        self.assertEqual(before,self.snapshot_runtime())
        self.run_update(update_materials=True)
        self.assertEqual(target.read_bytes(), (self.root/'mygame/textures/imported/timber_plaster_v1.tga').read_bytes())
        self.assertEqual((self.out/'unrelated.tga').read_bytes(), before[Path('mygame/textures/imported/unrelated.tga')])

    def test_bad_or_missing_import_and_build_failure_do_not_publish_runtime(self):
        before=self.snapshot_runtime()
        receipt=self.root/'mygame/textures/imported/timber_plaster_v1.texture.json'
        receipt.unlink()
        with self.assertRaises((OSError,RuntimeError)): self.run_update()
        self.assertEqual(before,self.snapshot_runtime())
        with patch.object(update_sandbox,'build_map',side_effect=RuntimeError('compiler failed')):
            with self.assertRaisesRegex(RuntimeError,'compiler failed'):
                update_sandbox.update(self.root,self.root/'ericw',daylight=True)
        self.assertEqual(before,self.snapshot_runtime())

    def test_stale_source_fails_before_material_or_bsp_publication(self):
        before=self.snapshot_runtime()
        def stale(*args,**kwargs):
            self.fake_build(*args,**kwargs)
            self.source.write_bytes(self.source.read_bytes()+b'\n// changed')
        with patch.object(update_sandbox,'build_map',side_effect=stale):
            with self.assertRaisesRegex(RuntimeError,'differs'):
                update_sandbox.update(self.root,self.root/'ericw',daylight=True)
        self.assertEqual(before,self.snapshot_runtime())

    def test_preserve_modified_builtin_and_absent_runtime(self):
        p=self.root/'mygame/textures/heathen/stone.wal';p.parent.mkdir(parents=True);p.write_bytes(b'custom')
        before=self.snapshot_runtime()
        with patch.object(update_sandbox,'build_map') as build:
            with self.assertRaisesRegex(RuntimeError,'changed local asset'): self.run_update()
            build.assert_not_called()
        self.assertEqual(before,self.snapshot_runtime());self.assertEqual(p.read_bytes(),b'custom')
        p.unlink();(self.runtime/'q2pro.exe').unlink()
        with self.assertRaisesRegex(RuntimeError,'missing'): self.run_update()


    def test_map_lighting_mode_and_refusal_of_daylight_receipt(self):
        with patch.object(update_sandbox, 'build_map', side_effect=self.fake_build):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                update_sandbox.update(self.root, self.root/'ericw', daylight=False)
            self.assertNotIn('In the game console:', output.getvalue())
        receipt = self.root/'build-maps/tpp_sandbox/build-success.json'
        self.assertNotIn('lighting', json.loads(receipt.read_text()))
        obj = json.loads(receipt.read_text()); obj['lighting'] = {'preset':'daylight-v1'}
        receipt.write_text(json.dumps(obj))
        with self.assertRaisesRegex(RuntimeError, 'Expected map lighting'):
            update_sandbox.verified_bsp(self.root, False)

    def test_texture_write_failure_does_not_install_bsp(self):
        previous=(self.runtime/'mygame/maps/tpp_sandbox.bsp').read_bytes()
        with patch.object(update_sandbox,'atomic_write',side_effect=OSError('disk')):
            with self.assertRaisesRegex(OSError,'disk'): self.run_update()
        self.assertEqual(previous,(self.runtime/'mygame/maps/tpp_sandbox.bsp').read_bytes())

    def test_bsp_import_parsing_and_malformed_data(self):
        self.assertEqual(update_sandbox.bsp_imports(fake_bsp(['imported/timber_plaster_v1','imported/timber_plaster_v1','other'])), ['timber_plaster_v1'])
        for invalid in (b'', b'IBSP'+bytes(152), fake_bsp(['imported/../bad']), fake_bsp(['Imported/timber'])):
            with self.assertRaises(RuntimeError): update_sandbox.bsp_imports(invalid)
        for offset,length in ((-1,76),(160,75),(99999,76)):
            bsp=bytearray(fake_bsp(['imported/timber']))
            struct.pack_into('<ii',bsp,8+5*8,offset,length)
            with self.assertRaises(RuntimeError):update_sandbox.bsp_imports(bsp)

    @unittest.skipUnless(hasattr(Path, 'symlink_to'), 'Requires symlinks')
    def test_linked_compiler_scratch_is_rejected_before_build(self):
        work = self.root/'build-maps/tpp_sandbox'; work.mkdir(parents=True)
        link = work/'tpp_sandbox.map'
        try: link.symlink_to(self.image)
        except OSError: self.skipTest('symlink privilege unavailable')
        before = self.image.read_bytes()
        with patch.object(update_sandbox, 'build_map') as build:
            with self.assertRaisesRegex(RuntimeError, 'linked'):
                update_sandbox.update(self.root, self.root/'ericw', daylight=True)
            build.assert_not_called()
        self.assertEqual(before, self.image.read_bytes())

    @unittest.skipUnless(hasattr(Path, 'symlink_to'), 'Requires symlinks')
    def test_linked_destination_is_rejected(self):
        p=self.out/'timber_plaster_v1.wal'
        try: p.symlink_to(self.image)
        except OSError: self.skipTest('symlink privilege unavailable')
        before=self.snapshot_runtime()
        with self.assertRaisesRegex(RuntimeError, 'linked'):
            self.run_update(update_materials=True)
        self.assertEqual(before,self.snapshot_runtime())
        self.assertTrue(p.is_symlink())


if __name__ == '__main__':
    unittest.main()
