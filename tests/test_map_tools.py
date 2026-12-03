"""Stdlib-only checks; real compiler/TrenchBroom checks are separate."""

import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_test_map
import generate_blockout


class AssetTests(unittest.TestCase):
    def test_pcx_header_rle_and_palette(self):
        data = generate_blockout.palette_pcx()
        self.assertEqual(data[:4], bytes((10, 5, 1, 8)))
        self.assertEqual(struct.unpack_from("<6H", data, 4), (0, 0, 15, 15, 16, 16))
        self.assertEqual(data[65], 1)
        self.assertEqual(struct.unpack_from("<H", data, 66)[0], 16)
        self.assertEqual(data[-769], 12)
        expected_palette = bytes(c for i in range(256) for c in (i, i, i))
        self.assertEqual(data[-768:], expected_palette)
        decoded = bytearray()
        position = 128
        while position < len(data) - 769:
            value = data[position]
            position += 1
            if value & 0xC0 == 0xC0:
                count = value & 0x3F
                decoded.extend([data[position]] * count)
                position += 1
            else:
                decoded.append(value)
        self.assertEqual(decoded, bytes(range(256)))

    def test_wal_header_mips_and_transparency(self):
        data = generate_blockout.blockout_wal()
        header = struct.unpack_from("<32s6I32s3I", data)
        self.assertEqual(header[0].rstrip(b"\0"), b"heathen/blockout")
        self.assertEqual(header[1:3], (64, 64))
        offset = 100
        for level, actual in enumerate(header[3:7]):
            self.assertEqual(actual, offset)
            offset += (64 >> level) ** 2
        self.assertEqual(len(data), offset)
        self.assertEqual(header[7:], (bytes(32), 0, 1, 0))
        self.assertNotIn(255, data[100:])
        self.assertEqual(set(data[100:]), {48, 64, 112})

    def test_generation_is_deterministic_and_preserves_other_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sentinel = root / "keep.txt"
            sentinel.write_text("untouched")
            custom = root / 'textures/heathen/custom.wal'
            custom.parent.mkdir(parents=True)
            custom.write_bytes(b'user-authored material, never overwritten')
            paths = generate_blockout.generate_assets(root)
            first = [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths]
            self.assertEqual(generate_blockout.generate_assets(root), paths)
            self.assertEqual(first, [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths])
            self.assertEqual(sentinel.read_text(), "untouched")
            self.assertEqual(custom.read_bytes(), b'user-authored material, never overwritten')
            self.assertEqual(set(p.relative_to(root).as_posix() for p in paths),
                             {"pics/colormap.pcx", "textures/heathen/blockout.wal", "textures/heathen/sky.wal"} |
                             {'textures/heathen/' + name + '.wal'
                              for name in generate_blockout.MATERIALS})

    def test_original_material_headers_mips_and_periodic_sampling(self):
        self.assertEqual(len(generate_blockout.MATERIALS), 8)
        outputs = set()
        for name in generate_blockout.MATERIALS:
            with self.subTest(name=name):
                data = generate_blockout.material_wal(name)
                self.assertEqual(data, generate_blockout.material_wal(name))
                outputs.add(data[100:])
                header = struct.unpack_from('<32s6I32s3I', data)
                self.assertEqual(header[0].rstrip(b'\0'), ('heathen/' + name).encode('ascii'))
                self.assertEqual(header[1:3], (64, 64))
                self.assertEqual(header[3:7], (100, 4196, 5220, 5476))
                self.assertEqual(header[7:], (bytes(32), 0, 1, 0))
                self.assertEqual(len(data), 5540)
                self.assertNotIn(255, data[100:])
                self.assertGreater(len(set(data[100:4196])), 8)
                for level in range(3):
                    width = 64 >> level
                    mip = data[header[3 + level]:header[4 + level]]
                    half = width // 2
                    expected = bytes(sum(mip[(y * 2 + dy) * width + x * 2 + dx]
                                         for dy in range(2) for dx in range(2)) // 4
                                     for y in range(half) for x in range(half))
                    start = header[4 + level]
                    self.assertEqual(data[start:start + half * half], expected)
                for x, y in ((0, 0), (63, 63), (16, 32), (-1, -1)):
                    sample = generate_blockout.material_pixel(name, x, y)
                    self.assertEqual(sample, generate_blockout.material_pixel(name, x + 64, y - 64))
        self.assertEqual(len(outputs), len(generate_blockout.MATERIALS))
        with self.assertRaises(ValueError):
            generate_blockout.material_wal('../unknown')


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="heathen map tests ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "project with spaces"
        self.source = self.root / "mygame/maps/tpp_test.map"
        self.source.parent.mkdir(parents=True)
        self.source.write_text('// Local editor settings must be preserved.\n')
        self.tools = Path(self.temporary.name) / "tools with spaces"
        self.tools.mkdir()
        suffix = ".exe" if os.name == "nt" else ""
        for name in ("qbsp", "vis", "light"):
            (self.tools / (name + suffix)).touch()
        self.bsp = self.root / "build-maps/tpp_test/tpp_test.bsp"

    def compiler_success(self, command, **kwargs):
        self.assertIsInstance(command, list)
        self.assertNotIn("shell", kwargs)
        self.assertEqual(kwargs["cwd"], self.bsp.parent)
        self.assertEqual(kwargs["stderr"], subprocess.STDOUT)
        self.assertFalse(kwargs["check"])
        kwargs["stdout"].write(b"mock compiler output\n")
        self.bsp.write_bytes(struct.pack("<4si", b"IBSP", 38) + bytes(152))
        return subprocess.CompletedProcess(command, 0)

    def test_success_stages_paths_source_and_logs(self):
        before = self.source.read_bytes()
        # A previous result must be removed before invoking qbsp.
        self.bsp.parent.mkdir(parents=True)
        self.bsp.write_bytes(b"stale")
        def run(command, **kwargs):
            if Path(command[0]).stem == "qbsp":
                self.assertFalse(self.bsp.exists())
            return self.compiler_success(command, **kwargs)
        with patch.object(build_test_map.subprocess, "run", side_effect=run) as mocked:
            self.assertEqual(build_test_map.build_map(self.tools, self.root), self.bsp)
        self.assertEqual(mocked.call_count, 3)
        commands = [call.args[0] for call in mocked.call_args_list]
        self.assertEqual([Path(c[0]).stem for c in commands], ["qbsp", "vis", "light"])
        self.assertNotIn("-sunlight", commands[2])
        self.assertIn("-q2bsp", commands[0])
        self.assertIn("-leaktest", commands[0])
        for command in (commands[0], commands[2]):
            self.assertIn("-nodefaultpaths", command)
            self.assertEqual(command[command.index("-path") + 1], str(self.root / "mygame"))
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(self.bsp.with_suffix(".map").read_bytes(), before)
        receipt = json.loads((self.bsp.parent / "build-success.json").read_text())
        self.assertEqual(receipt, {"schema": 1,
            "map_sha256": hashlib.sha256(before).hexdigest(),
            "bsp_sha256": hashlib.sha256(self.bsp.read_bytes()).hexdigest()})
        for name in ("qbsp", "vis", "light"):
            self.assertEqual((self.bsp.parent / (name + ".log")).read_bytes(),
                             b"mock compiler output\n")

    def test_opt_in_daylight_only_changes_light_command_and_records_preset(self):
        before = self.source.read_bytes()
        with patch.object(build_test_map.subprocess, 'run', side_effect=self.compiler_success) as run:
            build_test_map.build_map(self.tools, self.root, daylight=True)
        commands = [call.args[0] for call in run.call_args_list]
        for command in commands[:2]:
            self.assertNotIn('-sunlight',command)
        light = commands[2]
        start = light.index('-sunlight')
        self.assertEqual(light[start:-1],list(build_test_map.DAYLIGHT_ARGS))
        self.assertEqual(light[-1],str(self.bsp))
        self.assertEqual(light[light.index('-sun_mangle')+1:light.index('-sun_mangle')+4], ['135','-50','0'])
        self.assertNotIn('-minlight',light)
        self.assertEqual(self.source.read_bytes(),before)
        receipt = json.loads((self.bsp.parent/'build-success.json').read_text())
        self.assertEqual(receipt['lighting'],{'preset':'daylight-v1','light_args':list(build_test_map.DAYLIGHT_ARGS)})
        with patch.object(build_test_map.subprocess, 'run', side_effect=self.compiler_success) as run:
            build_test_map.build_map(self.tools,self.root)
        self.assertNotIn('-sunlight',run.call_args_list[-1].args[0])
        self.assertNotIn('lighting',json.loads((self.bsp.parent/'build-success.json').read_text()))

    def test_daylight_editor_keys_are_compiler_only_and_default_to_no_light(self):
        fgd = (Path(__file__).resolve().parents[1]/'game.fgd').read_text()
        for key in ('_sunlight','_sunlight_color','_sun_mangle','_sunlight_penumbra','_sunlight2','_sunlight2_color'):
            self.assertIn(key+'(',fgd)
        self.assertIn('_sunlight(integer) : "Baked directional sunlight brightness" : 0',fgd)
        self.assertIn('_sunlight2(integer) : "Baked upper-hemisphere skylight brightness" : 0',fgd)

    def test_selected_map_build_preserves_original_source_and_receipt(self):
        baseline = self.source.read_bytes()
        default_bsp = self.bsp
        default_bsp.parent.mkdir(parents=True)
        default_bsp.write_bytes(b'keep default bsp')
        default_receipt = default_bsp.parent / 'build-success.json'
        default_receipt.write_bytes(b'keep default receipt')
        source = self.source.with_name('tpp_sandbox.map')
        source.write_text('// original user sandbox, never rewritten\n')
        before = source.read_bytes()
        self.bsp = self.root / 'build-maps/tpp_sandbox/tpp_sandbox.bsp'
        with patch.object(build_test_map.subprocess, 'run', side_effect=self.compiler_success) as run:
            output = build_test_map.build_map(self.tools, self.root, 'tpp_sandbox')
        self.assertEqual(output, self.bsp)
        self.assertEqual(run.call_count, 3)
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(self.source.read_bytes(), baseline)
        self.assertEqual(default_bsp.read_bytes(), b'keep default bsp')
        self.assertEqual(default_receipt.read_bytes(), b'keep default receipt')
        receipt = json.loads((self.bsp.parent / 'build-success.json').read_text())
        self.assertEqual(receipt['map_sha256'], hashlib.sha256(before).hexdigest())
        self.assertEqual(self.bsp.with_suffix('.map').read_bytes(), before)
        with patch.object(build_test_map.subprocess, 'run',
                          return_value=subprocess.CompletedProcess([], 7)):
            with self.assertRaisesRegex(RuntimeError, 'exit 7'):
                build_test_map.build_map(self.tools, self.root, 'tpp_sandbox')
        self.assertFalse((self.bsp.parent / 'build-success.json').exists())
        self.assertEqual(default_receipt.read_bytes(), b'keep default receipt')
        self.assertEqual(default_bsp.read_bytes(), b'keep default bsp')
        self.assertEqual(source.read_bytes(), before)

    def test_map_names_are_portable_basenames_not_paths_or_commands(self):
        for name in ('tpp_test', 'tpp_sandbox', 'start_01', 'a' * 32):
            self.assertEqual(build_test_map.validate_map_name(name), name)
        for name in ('', '../other', 'maps/test', 'test.map', 'Test', 'two words',
                     'map;quit', 'map\nquit', 'a' * 33, '1map', 'con', 'nul', 'com1',
                     'lpt9', 'C:\\maps', '-map', 'é'):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                build_test_map.build_map(self.tools, self.root, name)
        self.assertFalse((self.root / 'build-maps').exists())
        self.assertFalse((self.root / 'mygame/pics').exists())

    def test_missing_selected_source_fails_without_outputs(self):
        with self.assertRaisesRegex(RuntimeError, 'Map source not found'):
            build_test_map.build_map(self.tools, self.root, 'tpp_sandbox')
        self.assertFalse((self.root / 'build-maps').exists())
        self.assertFalse((self.root / 'mygame/pics').exists())

    def test_failure_at_each_stage_stops_the_pipeline(self):
        for stage in range(3):
            with self.subTest(stage=stage):
                self.bsp.parent.mkdir(parents=True, exist_ok=True)
                receipt = self.bsp.parent / "build-success.json"
                receipt.write_text('{"stale": true}')
                calls = []
                def run(command, **kwargs):
                    calls.append(command)
                    if len(calls) == stage + 1:
                        kwargs["stdout"].write(b"compile failure\n")
                        return subprocess.CompletedProcess(command, 7)
                    return self.compiler_success(command, **kwargs)
                with patch.object(build_test_map.subprocess, "run", side_effect=run):
                    with self.assertRaisesRegex(RuntimeError, "exit 7"):
                        build_test_map.build_map(self.tools, self.root)
                self.assertEqual(len(calls), stage + 1)
                self.assertFalse(receipt.exists())

    def test_success_exit_without_output_is_rejected(self):
        with patch.object(build_test_map.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 0)) as mocked:
            with self.assertRaisesRegex(RuntimeError, "complete BSP header"):
                build_test_map.build_map(self.tools, self.root)
        self.assertEqual(mocked.call_count, 1)

    def test_non_q2_output_is_rejected(self):
        self.bsp.parent.mkdir(parents=True)
        self.bsp.write_bytes(bytes(160))
        with self.assertRaisesRegex(RuntimeError, "IBSP version 38"):
            build_test_map.check_bsp(self.bsp)

    def test_missing_tools_fail_before_generating_assets(self):
        with self.assertRaisesRegex(RuntimeError, "Required compiler not found"):
            build_test_map.build_map(self.tools / "missing", self.root)
        self.assertFalse((self.root / "mygame/pics").exists())


if __name__ == "__main__":
    unittest.main()
