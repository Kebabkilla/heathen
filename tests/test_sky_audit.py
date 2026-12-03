"""Read-only local sky audit: distinguish source-label errors from staged files."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import audit_sky_variants as audit
import import_sky_dome as dome
from test_import_texture import png


class SkyAuditTests(unittest.TestCase):
    def setup_files(self,root,swapped=False):
        (root/'tools').mkdir()
        shutil.copyfile(ROOT/'tools/import_texture.py',root/'tools/import_texture.py')
        pixels={'sunny':bytes((90,140,180))*(128*128),'stormy':bytes((30,35,45))*(128*128)}
        sources={name:png(128,128,channels=3,pixels=data) for name,data in pixels.items()}
        known={hashlib.sha256(data).hexdigest():name for name,data in sources.items()}
        for name in sources:
            source=root/(name+'.png')
            source.write_bytes(sources[('stormy' if name=='sunny' else 'sunny') if swapped else name])
            dome.import_dome(source,'heathen_'+name+'_v2','Original fixture',128,root,smooth=True)
        runtime=root/'build-runtime-sky-fix-v2'
        (runtime/'mygame').mkdir(parents=True)
        shutil.copytree(root/'mygame/env',runtime/'mygame/env')
        for name in sources:
            shutil.copyfile(ROOT/('mygame/heathen-sky-'+name+'-v2.cfg'),runtime/('mygame/heathen-sky-'+name+'-v2.cfg'))
        (root/'build').mkdir()
        (root/'build/q2pro.exe').write_bytes(b'synthetic fixture executable')
        shutil.copyfile(root/'build/q2pro.exe',runtime/'q2pro.exe')
        return runtime,known

    def test_correct_files_do_not_claim_live_renderer_correctness_or_write_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runtime,known=self.setup_files(root)
            before={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            with patch.dict(audit.KNOWN_SOURCES,known,clear=True):result=audit.audit(root,runtime.name)
            self.assertEqual([r['actual_art'] for r in result['variants']],['sunny','stormy'])
            self.assertEqual([r['issues'] for r in result['variants']],[[],[]])
            self.assertEqual(result['runtime_executable'],'matches current build')
            self.assertIn('does not prove',result['note'])
            after={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            self.assertEqual(before,after)

    def test_swapped_known_art_is_detected_even_if_receipts_and_runtime_match(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runtime,known=self.setup_files(root,swapped=True)
            with patch.dict(audit.KNOWN_SOURCES,known,clear=True):result=audit.audit(root,runtime)
            self.assertEqual([r['actual_art'] for r in result['variants']],['stormy','sunny'])
            for row in result['variants']:
                self.assertTrue(any('SOURCE LABEL REVERSED' in i for i in row['issues']))

    def test_stale_runtime_wrong_command_and_unknown_source_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runtime,known=self.setup_files(root)
            (runtime/'q2pro.exe').write_bytes(b'old synthetic executable')
            (runtime/'mygame/env/heathen_sunny_v2rt.tga').write_bytes(b'old face')
            (runtime/'mygame/heathen-sky-sunny-v2.cfg').write_text('sky heathen_stormy_v2 0\n')
            with patch.dict(audit.KNOWN_SOURCES,{},clear=True):result=audit.audit(root,runtime)
            self.assertIn('DIFFERS',result['runtime_executable'])
            row=result['variants'][0]
            self.assertTrue(any('unrecognized source' in i for i in row['issues']))
            self.assertTrue(any('runtime face differs' in i for i in row['issues']))
            self.assertTrue(any('unexpected sky' in i for i in row['issues']))

    def test_bad_receipt_missing_files_and_unsafe_input_fail_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);runtime,known=self.setup_files(root)
            (root/'mygame/env/heathen_sunny_v2.sky-dome.json').write_text('[]')
            source=root/'mygame/env/heathen_stormy_v2.sky-source.png';source.unlink()
            source.symlink_to(root/'stormy.png')
            result=audit.audit(root,runtime)
            self.assertTrue(all(r['issues'] for r in result['variants']))
            with self.assertRaises(RuntimeError):audit.audit(root,'missing-runtime')


if __name__=='__main__':unittest.main()
