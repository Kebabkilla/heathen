"""Compile and install the saved sandbox in the existing runtime, without backups.

Only verified imported materials referenced by the compiled BSP are synchronized.
No engine, DLL, launcher, configuration, save, editable map or original PNG is
installed. Lighting is an explicit choice; quit the game before running.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import re
import struct
import tempfile

from build_test_map import build_map, verify_map_build
from generate_blockout import (MATERIALS, blockout_wal, material_wal,
                               palette_pcx, sky_marker_wal)
from import_texture import import_directory, read_import, validate_name
from install_map import install_map, plain_path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = 'build-runtime-sky-fix-v2'
MAP = 'tpp_sandbox'
MAX_BSP = 128 * 1024 * 1024
HEADER_BYTES = 8 + 19 * 8
TEXINFO = struct.Struct('<8fii32si')


def bsp_imports(data):
    """Read material names from Q2's texinfo lump, not guessed map tokens."""
    if len(data) < HEADER_BYTES or len(data) > MAX_BSP or data[:8] != b'IBSP\x26\x00\x00\x00':
        raise RuntimeError('Invalid or oversized Quake II BSP')
    start, length = struct.unpack_from('<ii', data, 8 + 5 * 8)
    if start < HEADER_BYTES or length < 0 or length % TEXINFO.size or start + length > len(data):
        raise RuntimeError('Invalid BSP texinfo lump')
    names = set()
    for record in struct.iter_unpack(TEXINFO.format, data[start:start + length]):
        raw = record[10].split(b'\0', 1)[0]
        if raw.lower().startswith(b'imported/'):
            try:
                full = raw.decode('ascii')
                if not full.startswith('imported/'):
                    raise ValueError('case')
                name = validate_name(full[len('imported/'):])
            except (UnicodeError, ValueError, RuntimeError):
                raise RuntimeError('Unsupported imported BSP material name: ' + repr(raw)) from None
            names.add(name)
            if len(names) > 128:
                raise RuntimeError('Too many imported materials in BSP')
    return sorted(names)


def guard_generated_assets(root):
    """The existing builder regenerates these files; never clobber local edits."""
    game = root / 'mygame'
    outputs = [
        (game / 'pics/colormap.pcx', palette_pcx()),
        (game / 'textures/heathen/blockout.wal', blockout_wal()),
        (game / 'textures/heathen/sky.wal', sky_marker_wal()),
    ]
    outputs.extend((game / 'textures/heathen' / (name + '.wal'), material_wal(name))
                   for name in MATERIALS)
    for path, expected in outputs:
        plain_path(root, path)
        if path.exists() and (not path.is_file() or path.read_bytes() != expected):
            raise RuntimeError('Builder would replace a changed local asset: ' + str(path))


def atomic_write(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.' + path.name + '-', suffix='.tmp',
                                         dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)



def verified_bsp(root, daylight):
    data = verify_map_build(root, MAP, daylight)
    if not daylight:
        receipt = root / 'build-maps' / MAP / 'build-success.json'
        if receipt.stat().st_size > 64 * 1024:
            raise RuntimeError('Oversized map-build receipt')
        metadata = json.loads(receipt.read_text(encoding='utf-8'))
        if 'lighting' in metadata:
            raise RuntimeError('Expected map lighting without daylight override')
    return data


def update(root, tools, *, daylight, update_materials=False):
    root = Path(root).resolve()
    runtime = plain_path(root, root / RUNTIME)
    for path in (runtime / 'q2pro.exe', runtime / 'mygame/gamex86_64.dll',
                 runtime / 'launch-advanced-sky.cmd'):
        if not plain_path(root, path).is_file():
            raise RuntimeError('Existing runtime file missing: ' + str(path))
    maps = plain_path(root, runtime / 'mygame/maps')
    destination_dir = plain_path(root, runtime / 'mygame/textures/imported')
    if not maps.is_dir() or not destination_dir.is_dir():
        raise RuntimeError('Existing runtime map/imported texture folders required')
    source = plain_path(root, root / 'mygame/maps/tpp_sandbox.map')
    if not source.is_file():
        raise RuntimeError('Saved sandbox map not found: ' + str(source))
    source_dir = import_directory(root / 'mygame')
    plain_path(root, source_dir)
    # The compiler writes/unlinks these known scratch files. Reject redirects
    # before invoking it, not only later when the receipt is verified.
    work = plain_path(root, root / 'build-maps' / MAP)
    for filename in (MAP + '.map', MAP + '.bsp', MAP + '.prt', MAP + '.pts',
                     MAP + '.lin', 'build-success.json', 'qbsp.log', 'vis.log', 'light.log'):
        plain_path(root, work / filename)
    guard_generated_assets(root)
    print('Compiling saved sandbox; editor source is not changed.', flush=True)
    build_map(tools, root=root, map_name=MAP, daylight=daylight)
    bsp = verified_bsp(root, daylight)
    materials = bsp_imports(bsp)
    changes = []
    for name in materials:
        for extension in ('.texture.json', '.wal', '.tga'):
            plain_path(root, source_dir / (name + extension))
        _, files = read_import(source_dir, name)
        for extension in ('.wal', '.tga'):
            filename = name + extension
            dest = plain_path(root, destination_dir / filename)
            if dest.exists():
                if not dest.is_file():
                    raise RuntimeError('Runtime texture is not a regular file: ' + str(dest))
                if dest.read_bytes() == files[filename]:
                    continue
                if not update_materials:
                    raise RuntimeError('Runtime texture differs: ' + str(dest) +
                                       '. Review it; --update-materials permits replacing referenced runtime copies.')
            changes.append((dest, files[filename]))
    # Revalidate the exact map/receipt and runtime before publishing anything.
    install_map(root, runtime_name=RUNTIME, map_name=MAP, daylight=daylight, check=True)
    if verified_bsp(root, daylight) != bsp:
        raise RuntimeError('Compiled map changed during preflight')
    for dest, data in changes:
        plain_path(root, dest)
        atomic_write(dest, data)
        print('Updated runtime texture:', dest, flush=True)
    install_map(root, runtime_name=RUNTIME, map_name=MAP, daylight=daylight, show_map_command=False)
    print('DONE: one existing runtime updated; no launcher or EXE/DLL changes.')
    print('Imported materials checked:', ', '.join(materials) if materials else '(none)')
    return materials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', required=True, type=Path, help='Existing ericw-tools folder')
    lighting = parser.add_mutually_exclusive_group(required=True)
    lighting.add_argument('--daylight', action='store_true', help='Use daylight-v1; overrides map sun keys')
    lighting.add_argument('--map-lighting', action='store_true', help='Use saved map lighting without daylight-v1 override')
    parser.add_argument('--update-materials', action='store_true',
                        help='Allow replacing different runtime copies of verified referenced imports')
    args = parser.parse_args()
    try:
        update(ROOT, args.tools, daylight=args.daylight, update_materials=args.update_materials)
    except (OSError, RuntimeError, ValueError, TypeError, struct.error) as error:
        print('SANDBOX UPDATE ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
