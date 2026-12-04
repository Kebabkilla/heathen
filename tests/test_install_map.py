"""Targeted map install: receipts, isolation, dry run, atomic failure and links."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import build_test_map
import install_map
import prop_hulls


class InstallMapTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='heathen install maps ')
        self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)/'project with spaces';self.root.mkdir()
        self.name='tpp_encounter'
        self.source=self.root/'mygame/maps/tpp_encounter.map'
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes((ROOT/'mygame/maps/tpp_encounter.map').read_bytes())
        self.work=self.root/'build-maps/tpp_encounter';self.work.mkdir(parents=True)
        self.bsp=self.work/'tpp_encounter.bsp'
        self.bsp.write_bytes(b'IBSP'+struct.pack('<i',38)+bytes(152)+b'fixture')
        self.receipt=self.work/'build-success.json'
        self.write_receipt()
        self.runtime=self.root/'build-runtime-sky-fix-v2'
        (self.runtime/'mygame/maps').mkdir(parents=True)
        self.destination=self.runtime/'mygame/maps/tpp_encounter.bsp'
        self.destination.write_bytes(b'previous map')
        for relative in ('q2pro.exe','launch-advanced-sky.cmd','manifest.json',
                         'mygame/gamex86_64.dll','mygame/heathen-test.cfg',
                         'mygame/textures/imported/dirt_2.tga','mygame/env/sky.tga',
                         'mygame/maps/tpp_exterior.bsp','mygame/maps/tpp_sandbox.bsp'):
            path=self.runtime/relative;path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(('preserve '+relative).encode())

    def write_receipt(self):
        compiled,count=prop_hulls.bake(self.source.read_bytes())
        receipt={'schema':1,'map_sha256':hashlib.sha256(self.source.read_bytes()).hexdigest(),
                 'bsp_sha256':hashlib.sha256(self.bsp.read_bytes()).hexdigest(),
                 'prop_hulls':{'version':prop_hulls.VERSION,'count':count,
                               'compiled_map_sha256':hashlib.sha256(compiled).hexdigest()},
                 'lighting':{'preset':'daylight-v1','light_args':list(build_test_map.DAYLIGHT_ARGS)}}
        self.receipt.write_text(json.dumps(receipt))

    def snapshot(self):
        return {p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def install(self, **kwargs):
        return install_map.install_map(self.root,map_name=self.name,daylight=True,**kwargs)

    def test_install_changes_only_selected_bsp_and_is_idempotent(self):
        before=self.snapshot()
        self.assertEqual(self.install(),self.destination)
        after=self.snapshot()
        self.assertEqual(set(before),set(after))
        self.assertEqual({k for k in before if before[k]!=after[k]},
                         {self.destination.relative_to(self.root)})
        self.assertEqual(self.destination.read_bytes(),self.bsp.read_bytes())
        modified=self.destination.stat().st_mtime_ns
        with patch.object(install_map.os,'replace') as replace:
            self.install();replace.assert_not_called()
        self.assertEqual(self.destination.stat().st_mtime_ns,modified)
        self.destination.unlink()
        self.install();self.assertEqual(self.destination.read_bytes(),self.bsp.read_bytes())

    def test_check_writes_nothing_even_when_destination_absent(self):
        for exists in (True,False):
            if not exists:self.destination.unlink()
            before=self.snapshot()
            with patch.object(install_map.tempfile,'NamedTemporaryFile') as temporary:
                self.assertEqual(self.install(check=True),self.destination)
                temporary.assert_not_called()
            self.assertEqual(self.snapshot(),before)

    def test_missing_stale_tampered_or_wrong_hull_and_lighting_receipts_refuse_all_writes(self):
        source=self.source.read_bytes();bsp=self.bsp.read_bytes();receipt=self.receipt.read_bytes()
        for reason in range(12):
            with self.subTest(reason=reason):
                self.source.write_bytes(source);self.bsp.write_bytes(bsp);self.receipt.write_bytes(receipt)
                if reason==0:self.receipt.unlink()
                if reason==1:self.receipt.write_bytes(b'not json')
                if reason==2:self.receipt.write_text('[]')
                if reason==3:self.source.write_bytes(source+b'\n// modified')
                if reason==4:self.bsp.write_bytes(bsp+b'tampered')
                if reason==5:self.bsp.write_bytes(b'bad header');self.write_receipt()
                if reason>=6:
                    data=json.loads(receipt)
                    if reason==6:data['prop_hulls']['version']-=1
                    if reason==7:data['prop_hulls']['count']-=1
                    if reason==8:data.pop('prop_hulls')
                    if reason==9:data.pop('lighting')
                    if reason==10:data['lighting']['light_args']=['-minlight','999']
                    if reason==11:data['schema']=2
                    self.receipt.write_text(json.dumps(data))
                before=self.snapshot()
                with self.assertRaises(RuntimeError):self.install()
                self.assertEqual(self.snapshot(),before)

    def test_invalid_names_absent_runtime_and_missing_markers_never_create_files(self):
        for name in ('../escape','C:\\outside','nul','CON','tpp_encounter.bsp','map;quit',''):
            before=self.snapshot()
            with self.assertRaises(RuntimeError):
                install_map.install_map(self.root,map_name=name)
            self.assertEqual(self.snapshot(),before)
        for name in ('../build-runtime-x','/tmp/build-runtime','other','build-runtime-new'):
            before=self.snapshot()
            with self.assertRaises(RuntimeError):
                install_map.install_map(self.root,runtime_name=name,map_name=self.name)
            self.assertEqual(self.snapshot(),before)
        (self.runtime/'mygame/gamex86_64.dll').unlink()
        before=self.snapshot()
        with self.assertRaises(RuntimeError):self.install()
        self.assertEqual(self.snapshot(),before)

    def test_atomic_replace_failure_preserves_old_map_and_cleans_temporary(self):
        before=self.snapshot()
        with patch.object(install_map.os,'replace',side_effect=PermissionError('game still running')):
            with self.assertRaises(PermissionError):self.install()
        self.assertEqual(self.snapshot(),before)
        with patch.object(install_map.os,'fsync',side_effect=OSError('disk write failed')):
            with self.assertRaises(OSError):self.install()
        self.assertEqual(self.snapshot(),before)

    @unittest.skipUnless(hasattr(os,'symlink'),'Requires symlinks')
    def test_linked_source_receipt_build_runtime_parent_and_destination_rejected(self):
        for path in (self.source,self.receipt,self.bsp,self.work,
                     self.runtime/'mygame/maps',self.destination,self.runtime):
            with self.subTest(path=path):
                held=path.with_name(path.name+'.held');path.rename(held)
                try:
                    path.symlink_to(held,target_is_directory=held.is_dir())
                except OSError:
                    held.rename(path);self.skipTest('Symlink privilege unavailable')
                try:
                    with self.assertRaisesRegex(RuntimeError,'linked'):self.install()
                finally:
                    path.unlink();held.rename(path)
        self.destination.unlink();self.destination.symlink_to(self.destination.with_suffix('.missing'))
        with self.assertRaisesRegex(RuntimeError,'linked'):self.install()
        self.assertTrue(self.destination.is_symlink())


if __name__=='__main__':
    unittest.main()
