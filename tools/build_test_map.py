"""Compile a Heathen map with ericw-tools 2.0.0-alpha11 (default: tpp_test).

Select --map <basename> from mygame/maps. Run from any directory. Tool paths are passed as arguments, never through a
shell. The editable source and its TrenchBroom settings are never modified.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

from generate_blockout import generate_assets
from prop_hulls import bake as bake_prop_hulls, VERSION as PROP_HULL_VERSION


ROOT = Path(__file__).resolve().parents[1]

# ericw-tools 2.0.0-alpha11 light worldspawn options also work on its CLI.
# Vector components are separate argv entries, not a single quoted string.
DAYLIGHT_ARGS = (
    '-sunlight', '160', '-sunlight_color', '1', '0.95', '0.85',
    '-sun_mangle', '135', '-50', '0', '-sunlight_penumbra', '4',
    '-sunlight2', '45', '-sunlight2_color', '0.8', '0.9', '1', '-extra',
)


def check_bsp(path):
    """Reject missing, truncated or non-Quake-II BSP output."""
    if not path.is_file() or path.stat().st_size < 160:
        raise RuntimeError("Compiler did not produce a complete BSP header: " + str(path))
    with path.open("rb") as stream:
        magic, version = struct.unpack("<4si", stream.read(8))
    if magic != b"IBSP" or version != 38:
        raise RuntimeError("Expected vanilla Quake II IBSP version 38: " + str(path))


def validate_map_name(name):
    """Portable engine map basename, never a path or command fragment."""
    reserved = {'con', 'prn', 'aux', 'nul'} | {
        prefix + str(number) for prefix in ('com', 'lpt') for number in range(1, 10)}
    if (not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,31}', name)
            or name in reserved):
        raise RuntimeError('Map name must start with a lowercase letter and contain only '
                           'lowercase letters, digits or underscores (max 32; no extension/path)')
    return name



def verify_map_build(root=ROOT, map_name='tpp_test', daylight=False):
    """Return only bytes matching the current source, hull policy and receipt.

    This is a local consistency check, not a signature or compiler provenance
    guarantee. Both fresh staging and targeted map installation use this codec.
    """
    map_name = validate_map_name(map_name)
    root = Path(root).resolve()
    source = root / 'mygame/maps' / (map_name + '.map')
    bsp = root / 'build-maps' / map_name / (map_name + '.bsp')
    receipt_path = bsp.parent / 'build-success.json'
    if not receipt_path.is_file() or not source.is_file():
        raise RuntimeError('Missing successful map-build receipt/source. Re-run build_test_map.py.')
    try:
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    except (ValueError, UnicodeError) as error:
        raise RuntimeError('Invalid map-build receipt. Re-run build_test_map.py.') from error
    check_bsp(bsp)
    data = bsp.read_bytes()
    source_bytes = source.read_bytes()
    if (not isinstance(receipt, dict) or receipt.get('schema') != 1
            or receipt.get('bsp_sha256') != hashlib.sha256(data).hexdigest()
            or receipt.get('map_sha256') != hashlib.sha256(source_bytes).hexdigest()):
        raise RuntimeError('Map/BSP differs from successful build receipt. Re-run build_test_map.py.')
    compiled, count = bake_prop_hulls(source_bytes)
    expected = ({'version': PROP_HULL_VERSION, 'count': count,
                 'compiled_map_sha256': hashlib.sha256(compiled).hexdigest()} if count else None)
    if receipt.get('prop_hulls') != expected:
        raise RuntimeError('Compiled prop hull receipt mismatch. Re-run build_test_map.py.')
    if daylight and receipt.get('lighting') != {'preset': 'daylight-v1', 'light_args': list(DAYLIGHT_ARGS)}:
        raise RuntimeError('Expected daylight-v1 build receipt. Re-run build_test_map.py with --daylight.')
    return data


def build_map(tools_dir, root=ROOT, map_name='tpp_test', daylight=False):
    map_name = validate_map_name(map_name)
    tools_dir = Path(tools_dir).resolve()
    root = Path(root).resolve()
    suffix = ".exe" if os.name == "nt" else ""
    tools = [tools_dir / (name + suffix) for name in ("qbsp", "vis", "light")]
    for tool in tools:
        if not tool.is_file():
            raise RuntimeError("Required compiler not found: " + str(tool))

    source = root / "mygame" / "maps" / (map_name + ".map")
    if not source.is_file():
        raise RuntimeError("Map source not found: " + str(source))

    game_dir = root / "mygame"
    generate_assets(game_dir)
    work_dir = root / "build-maps" / map_name
    work_dir.mkdir(parents=True, exist_ok=True)
    receipt = work_dir / "build-success.json"
    receipt.unlink(missing_ok=True)
    work_map = work_dir / source.name
    source_bytes = source.read_bytes()
    compiled_bytes, hull_count = bake_prop_hulls(source_bytes)
    work_map.write_bytes(compiled_bytes)
    if hull_count:
        print('Compiled static crate hulls:', hull_count, '(source unchanged)', flush=True)
    bsp = work_map.with_suffix(".bsp")
    # Do not accept output or portal/leak data from a previous compile.
    for extension in (".bsp", ".prt", ".pts", ".lin"):
        work_map.with_suffix(extension).unlink(missing_ok=True)

    search_args = ["-nodefaultpaths", "-path", str(game_dir)]
    light_args = list(DAYLIGHT_ARGS) if daylight else []
    if daylight:
        print('Lighting preset: daylight-v1 (overrides sun keys; source unchanged)', flush=True)
    commands = (
        [str(tools[0]), "-q2bsp", "-leaktest", *search_args, str(work_map)],
        [str(tools[1]), str(bsp)],
        [str(tools[2]), *search_args, *light_args, str(bsp)],
    )
    for name, command in zip(("qbsp", "vis", "light"), commands):
        log = work_dir / (name + ".log")
        print("Running", name, "(log:", str(log) + ")", flush=True)
        # Inherit stdout/stderr together so tool diagnostics are retained even
        # when a compiler exits nonzero. Never proceed after a failed stage.
        with log.open("wb") as stream:
            result = subprocess.run(command, cwd=work_dir, stdout=stream,
                                    stderr=subprocess.STDOUT, check=False)
        if result.returncode:
            raise RuntimeError("{} failed (exit {}). Read {}".format(
                name, result.returncode, log))
        check_bsp(bsp)
    build_receipt = {
        "schema": 1,
        "map_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "bsp_sha256": hashlib.sha256(bsp.read_bytes()).hexdigest(),
    }
    if hull_count:
        build_receipt['prop_hulls'] = {
            'version': PROP_HULL_VERSION, 'count': hull_count,
            'compiled_map_sha256': hashlib.sha256(compiled_bytes).hexdigest(),
        }
    if daylight:
        build_receipt['lighting'] = {'preset': 'daylight-v1', 'light_args': light_args}
    receipt.write_text(json.dumps(build_receipt, indent=2) + "\n", encoding="utf-8")
    print("SUCCESS:", bsp)
    print("Map compilation only; use stage_runtime.py for the separate first-launch test.")
    return bsp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", required=True, type=Path,
                        help="Folder containing qbsp, vis and light (keep DLLs/plugins nearby)")
    parser.add_argument('--map', dest='map_name', default='tpp_test',
                        help='Basename under mygame/maps, without .map (default: tpp_test)')
    parser.add_argument('--daylight', action='store_true',
                        help='Opt-in baked sunlight/skylight preset; overrides sun keys without editing the map')
    args = parser.parse_args()
    try:
        build_map(args.tools, map_name=args.map_name, daylight=args.daylight)
    except (OSError, RuntimeError) as error:
        print("ERROR:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
