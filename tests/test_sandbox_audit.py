"""Read-only audit: real map parser, material registry and runtime comparisons."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_ground
import audit_sandbox
import import_texture


class SandboxAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'project with spaces'
        self.game = self.root / 'mygame'
        self.maps = self.game / 'maps'
        self.maps.mkdir(parents=True)
        original = (ROOT / 'mygame/maps/tpp_camp.map').read_bytes()
        original = original.replace(b'heathen/rock 0 0 0 1 1', b'imported/cobble1 0 0 0 1 1', 1)
        self.map = self.maps / 'tpp_sandbox.map'
        self.map.write_bytes(original)
        self.runtime = self.root / 'build-runtime-sky-fix-v2'
        (self.runtime / 'mygame/textures/imported').mkdir(parents=True)
        (self.runtime / 'mygame/maps').mkdir(parents=True)
        (self.runtime / 'mygame/save/valuable').mkdir(parents=True)
        (self.runtime / 'mygame/save/valuable/keep.sav').write_bytes(b'unchanged save')
        (self.runtime / 'launch-advanced-sky.cmd').write_text('launcher')
        image = self.root / 'cobble.png'
        image.write_bytes(audit_ground.encode_png(bytes((80, 90, 100)) * (128*128)))
        import_texture.import_texture(image, 'cobble1', 128, 'fixture', root=self.root)
        source = self.game / 'textures/imported'
        for ext in ('.wal', '.tga'):
            (self.runtime / 'mygame/textures/imported' / ('cobble1'+ext)).write_bytes(
                (source / ('cobble1'+ext)).read_bytes())
        self.build = self.root / 'build-maps/tpp_sandbox'
        self.build.mkdir(parents=True)
        self.receipt = self.build / 'build-success.json'
        self.write_receipt()

    def write_receipt(self):
        self.receipt.write_text(json.dumps({'schema': 1,
            'map_sha256': hashlib.sha256(self.map.read_bytes()).hexdigest(),
            'lighting': {'preset': 'daylight-v1'}}))

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def run_audit(self):
        return audit_sandbox.audit(self.root, 'build-runtime-sky-fix-v2')

    def test_map_links_lighting_and_import_comparisons_are_read_only(self):
        before = self.snapshot()
        report = self.run_audit()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(report['worldspawn_sky'], 'heathen_sunny_v2')
        self.assertEqual(report['sentinels'], 1)
        self.assertEqual(report['named_dormant_sentinels'], 1)
        self.assertEqual(report['trigger_multiple'], 1)
        self.assertEqual(report['linked_sentinel_targets'], 1)
        self.assertEqual(report['storage'], 1)
        self.assertEqual(report['compiled_crate_hulls'], 5)
        self.assertTrue(report['lighting_receipt']['source_matches_receipt'])
        self.assertIn('daylight-v1', report['lighting_receipt']['preset'])
        self.assertEqual(report['material_status']['imported/cobble1']['runtime'],
                         {'wal': 'match', 'tga': 'match'})
        self.assertEqual(report['material_status']['imported/cobble1']['source'], 'valid registered import')
        self.assertEqual(report['launcher'], 'present')
        self.assertEqual(report['runtime_comparisons']['engine'], 'missing file; not comparable')

    def test_stale_receipt_mismatch_and_missing_materials_are_diagnostics(self):
        self.map.write_bytes(self.map.read_bytes() + b'\n// edited\n')
        (self.runtime/'mygame/textures/imported/cobble1.tga').write_bytes(b'other')
        result = self.run_audit()
        self.assertFalse(result['lighting_receipt']['source_matches_receipt'])
        self.assertEqual(result['material_status']['imported/cobble1']['runtime']['tga'], 'different')
        (self.game/'textures/imported/cobble1.texture.json').unlink()
        result = self.run_audit()
        self.assertIn('not verified', result['material_status']['imported/cobble1']['source'])
        self.receipt.write_text('not json')
        self.assertIn('invalid receipt', self.run_audit()['lighting_receipt']['status'])
        self.receipt.write_text(json.dumps({'schema': 1, 'map_sha256': 5}))
        self.assertIn('invalid receipt', self.run_audit()['lighting_receipt']['status'])

    def test_missing_explicit_wait_and_dormant_flag_are_reported(self):
        data = self.map.read_bytes().replace(b'"wait" "1"', b'')
        self.map.write_bytes(data)
        self.assertTrue(any('runtime default is 0.2' in w for w in self.run_audit()['warnings']))
        self.map.write_bytes(data.replace(b'"spawnflags" "1"\n"origin" "0 896 152"',
                                          b'"spawnflags" "0"\n"origin" "0 896 152"'))
        self.assertEqual(self.run_audit()['named_dormant_sentinels'], 0)

    def test_note_and_action_inventory_and_warnings_remain_read_only(self):
        self.map.write_bytes(self.map.read_bytes() + b'''
{
"classname" "misc_heathen_note"
"message" "PRIVATE TEXT"
"origin" "10 20 30"
}
{
"classname" "misc_heathen_note"
"message" "bad\\nline"
}
{
"classname" "misc_heathen_action"
"target" "missing_target"
}
{
"classname" "misc_heathen_action"
"target" "upper_clearing_guard"
"message" "unsupported"
"count" "1"
}
{
"classname" "misc_heathen_action"
}
''')
        before = self.snapshot()
        report = self.run_audit()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(report['readable_notes'], 2)
        self.assertEqual(report['one_shot_interactions'], 3)
        for part in ('invalid message text', 'no matching targetname', 'unsupported message',
                     'one-shot dispatch cannot retry', 'no target', 'nonzero or invalid delay/count'):
            self.assertTrue(any(part in warning for warning in report['warnings']), part)
        self.assertNotIn('PRIVATE TEXT', json.dumps(report))

    def test_interaction_target_matching_is_case_insensitive_but_not_proof_of_use(self):
        self.map.write_bytes(self.map.read_bytes() + b'''
{ "classname" "misc_heathen_action" "target" "TEST_TARGET" }
{ "classname" "not_a_usable_entity" "targetname" "test_target" }
''')
        report = self.run_audit()
        self.assertFalse(any('no matching targetname' in w for w in report['warnings']))
        self.assertIn('do not prove target behavior', report['note'])

    def test_invalid_runtime_and_malformed_map_refused(self):
        for name in ('../escape', '/tmp/build-runtime', 'other', ''):
            with self.assertRaisesRegex(RuntimeError, 'Invalid runtime'):
                audit_sandbox.audit(self.root, name)
        self.map.write_bytes(b'{ "classname" "worldspawn"')
        with self.assertRaisesRegex(RuntimeError, 'Unclosed'):
            self.run_audit()

    def test_default_lighting_does_not_assume_worldspawn_light(self):
        self.receipt.write_text(json.dumps({'schema': 1,
            'map_sha256': hashlib.sha256(self.map.read_bytes()).hexdigest()}))
        self.assertIn('map light keys may still apply', self.run_audit()['lighting_receipt']['preset'])


if __name__ == '__main__':
    unittest.main()
