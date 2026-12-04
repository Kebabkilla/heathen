"""Stage a fresh Windows x64 host/join test, without modifying source/builds.

No downloads, no recursive asset copying, no overwrite/delete of existing test
runtimes. Use --name build-runtime-02 for a new snapshot, and --map <basename>
to select a successfully compiled map (default: tpp_test). DLLs come
only from the local engine build directory, never from installed Quake II.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

from build_test_map import check_bsp, validate_map_name
from generate_blockout import generate_assets
from prop_hulls import bake as bake_prop_hulls, VERSION as PROP_HULL_VERSION
from generate_runtime import generate_runtime_assets
from character_preview import load_preview, SLOT as CHARACTER_PREVIEW_SLOT
from import_texture import registered_imports
from import_sky_study import registered_skies
from import_sky_panorama import registered_panorama_skies
from import_sky_dome import registered_domes
from import_crate import registered_crate, SLOT as CRATE_SLOT
from static_model import (registered_pilot, generate_fallback, generate_starter_axe,
                          generate_loot_bag, generate_starter_shield, SLOT)

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_CONFIGS = ('heathen-test.cfg', 'heathen-client-test.cfg', 'heathen-join-test.cfg',
                   'heathen-perf-on.cfg', 'heathen-perf-off.cfg', 'heathen-ground-preview.cfg', 'heathen-sky-preview.cfg', 'heathen-sky-sunny.cfg', 'heathen-sky-stormy.cfg',
                   'heathen-sky-sunny-v2.cfg', 'heathen-sky-stormy-v2.cfg', 'heathen-sky-animated.cfg', 'q2pro.menu')
# The host uses one fixed local server port. Each client chooses an ephemeral
# source port, so two clients do not compete for a client socket binding.
_LAUNCH_PREFIX = ('@echo off\r\n'
                  'cd /d "%~dp0"\r\n'
                  'q2pro.exe +set basedir "." +set libdir "." +set homedir "" '
                  '+set sys_forcegamelib "" +set game mygame +set fs_autoexec 0 '
                  '+set s_enable 0 +set net_ip "127.0.0.1" +set net_enable_ipv6 0 '
                  '+set net_port 27910 +set net_clientport -1 '
                  '+set logfile 1 +set logfile_flush 1 ')
LAUNCHER = _LAUNCH_PREFIX + '+exec heathen-test.cfg\r\n'
JOIN_LAUNCHER = _LAUNCH_PREFIX + '+exec heathen-join-test.cfg\r\n'


def check_pe64(path, dll=False):
    """Catch missing, wrong-platform or wrong-architecture build inputs early."""
    path = Path(path)
    size = path.stat().st_size
    with path.open('rb') as stream:
        dos = stream.read(64)
        if len(dos) != 64 or dos[:2] != b'MZ':
            raise RuntimeError('Not a Windows PE binary: ' + str(path))
        offset = struct.unpack_from('<I', dos, 60)[0]
        if offset < 64 or offset > size - 26:
            raise RuntimeError('Invalid PE header offset: ' + str(path))
        stream.seek(offset)
        pe = stream.read(26)
    if (pe[:4] != b'PE\0\0' or struct.unpack_from('<H', pe, 4)[0] != 0x8664
            or struct.unpack_from('<H', pe, 24)[0] != 0x20B):
        raise RuntimeError('Expected Windows x64 PE32+ binary: ' + str(path))
    is_dll = bool(struct.unpack_from('<H', pe, 22)[0] & 0x2000)
    if is_dll != dll:
        raise RuntimeError('Wrong executable/DLL type: ' + str(path))


def host_config_for_map(data, map_name):
    """Change ONLY the staged host's exact startup command, preserving CRLF."""
    validate_map_name(map_name)
    pattern = rb'(?m)^map tpp_test(?=\r?$)'
    if len(re.findall(pattern, data)) != 1:
        raise RuntimeError('Host config must contain exactly one map tpp_test startup command')
    return re.sub(pattern, b'map ' + map_name.encode('ascii'), data)


def stage_runtime(root=ROOT, name='build-runtime', map_name='tpp_test', character_preview=None):
    map_name = validate_map_name(map_name)
    root = Path(root).resolve()
    if not re.fullmatch(r'build-runtime(?:-[A-Za-z0-9_-]+)?', name):
        raise RuntimeError('Runtime name must be build-runtime or build-runtime-<letters/digits/dashes>')
    destination = root / name
    if destination.exists() or destination.is_symlink():
        raise RuntimeError('Runtime already exists; nothing overwritten. Use --name build-runtime-02: '
                           + str(destination))
    build = root / 'build'
    executable = build / 'q2pro.exe'
    library = build / 'gamex86_64.dll'
    bsp = root / 'build-maps' / map_name / (map_name + '.bsp')
    configs = [root / 'mygame' / filename for filename in RUNTIME_CONFIGS]
    for path in (executable, library, bsp, *configs):
        if not path.is_file():
            raise RuntimeError('Required input not found: ' + str(path))
    check_pe64(executable)
    check_pe64(library, dll=True)
    check_bsp(bsp)
    source_map = root / 'mygame/maps' / (map_name + '.map')
    host_config = host_config_for_map((root / 'mygame/heathen-test.cfg').read_bytes(), map_name)
    receipt_path = bsp.parent / 'build-success.json'
    if not receipt_path.is_file() or not source_map.is_file():
        raise RuntimeError('Missing successful map-build receipt/source. Re-run build_test_map.py.')
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    if (not isinstance(receipt, dict) or receipt.get('schema') != 1
            or receipt.get('bsp_sha256') != hashlib.sha256(bsp.read_bytes()).hexdigest()
            or receipt.get('map_sha256') != hashlib.sha256(source_map.read_bytes()).hexdigest()):
        raise RuntimeError('Map/BSP differs from successful build receipt. Re-run build_test_map.py.')
    compiled_bytes, hull_count = bake_prop_hulls(source_map.read_bytes())
    expected_hulls = ({'version': PROP_HULL_VERSION, 'count': hull_count,
                       'compiled_map_sha256': hashlib.sha256(compiled_bytes).hexdigest()}
                      if hull_count else None)
    if receipt.get('prop_hulls') != expected_hulls:
        raise RuntimeError('Compiled prop hull receipt mismatch. Re-run build_test_map.py.')
    # Only immediate build-directory DLLs are eligible, not subproject trees.
    dependencies = sorted(p for p in build.iterdir()
                          if p.is_file() and p.suffix.lower() == '.dll'
                          and p.name.lower() != 'gamex86_64.dll')
    for path in dependencies:
        check_pe64(path, dll=True)
    dedicated = build / 'q2proded.exe'
    if dedicated.is_file():
        check_pe64(dedicated)

    # Only validated WAL/TGA/receipt triples in textures/imported are eligible.
    # Source PNGs and unrelated textures/archives are never recursively copied.
    imports = registered_imports(root / 'mygame')
    skies = registered_skies(root / 'mygame')
    panorama_skies = registered_panorama_skies(root / 'mygame')
    dome_skies = registered_domes(root / 'mygame')
    crate = registered_crate(root / 'mygame')
    sword = registered_pilot(root / 'mygame')
    character = load_preview(character_preview) if character_preview is not None else None

    # Construct in a temporary sibling. Do not expose a partial runtime after
    # an input/copy/generation failure. TemporaryDirectory removes only its own
    # generated contents; never remove the source root or an existing runtime.
    with tempfile.TemporaryDirectory(prefix='build-runtime-stage-', dir=root) as temporary:
        stage = Path(temporary) / 'payload'
        game = stage / 'mygame'
        base = stage / 'baseq2'
        game.mkdir(parents=True)
        base.mkdir()
        shutil.copy2(executable, stage / executable.name)
        shutil.copy2(library, game / library.name)
        for dependency in dependencies:
            shutil.copy2(dependency, stage / dependency.name)
        if dedicated.is_file():
            shutil.copy2(dedicated, stage / dedicated.name)
        (game / 'maps').mkdir()
        shutil.copy2(bsp, game / 'maps' / bsp.name)
        for config in configs:
            if config.name == 'heathen-test.cfg':
                (game / config.name).write_bytes(host_config)
            else:
                shutil.copy2(config, game / config.name)
        generate_assets(game)
        generate_runtime_assets(game)
        generate_fallback(game)
        generate_starter_axe(game)
        generate_starter_shield(game)
        generate_loot_bag(game)
        if crate:
            crate_dir = game / CRATE_SLOT
            crate_dir.mkdir(parents=True)
            for filename, data in crate[1].items():
                (crate_dir / filename).write_bytes(data)
        if sword:
            for filename, data in sword[1].items():
                (game / SLOT / filename).write_bytes(data)
        if character:
            preview = game / CHARACTER_PREVIEW_SLOT
            preview.mkdir(parents=True)
            for filename, data in character[1].items():
                (preview / filename).write_bytes(data)
            (stage / 'LOCAL-CHARACTER-TEST-ONLY.txt').write_text(
                'Contains temporary third-party character test art. Do not distribute as final game.\n',
                encoding='utf-8')
        for imported, imported_files in imports:
            collection = game / 'textures/imported'
            collection.mkdir(parents=True, exist_ok=True)
            for filename, data in imported_files.items():
                (collection / filename).write_bytes(data)
        for sky, sky_files in skies + panorama_skies + dome_skies:
            environment = game / 'env'
            environment.mkdir(parents=True, exist_ok=True)
            for filename, data in sky_files.items():
                (environment / filename).write_bytes(data)
        # Make early startup rendering work even before the mod search path is
        # selected. These are identical generated originals, not retail data.
        (base / 'pics').mkdir()
        for filename in ('colormap.pcx', 'conchars.pcx', 'conback.pcx'):
            shutil.copy2(game / 'pics' / filename, base / 'pics' / filename)
        (base / 'default.cfg').write_text('// Heathen isolated test bootstrap.\n', encoding='ascii')
        shutil.copy2(game / 'q2pro.menu', base / 'q2pro.menu')
        (stage / 'launch-test.cmd').write_bytes(LAUNCHER.encode('ascii'))
        (stage / 'launch-join.cmd').write_bytes(JOIN_LAUNCHER.encode('ascii'))
        # Asset provenance and exact staged-file hashes help diagnose accidental
        # runtime changes. This is not a security signature or a release bill of materials.
        files = {p.relative_to(stage).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(stage.rglob('*')) if p.is_file()}
        if any(Path(path).suffix.lower() in ('.pak', '.pkz', '.zip') for path in files):
            raise RuntimeError('Unexpected asset archive in runtime')
        manifest = {'schema': 1, 'purpose': "Heathen's Fate runtime diagnostic", 'map': map_name,
                    'asset_source': 'Original generated placeholders; GPL-2.0-or-later. '
                                    'Imported materials have separate source notes below.',
                    'imported_textures': [receipt for receipt, _ in imports],
                    'sky_studies': [receipt for receipt, _ in skies],
                    'panorama_skies': [receipt for receipt, _ in panorama_skies],
                    'dome_skies': [receipt for receipt, _ in dome_skies],
                    'crate': crate[0] if crate else None,
                    'sword_pilot': sword[0] if sword else None,
                    'character_preview': character[0] if character else None,
                    'files': files}
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        if destination.exists() or destination.is_symlink():
            raise RuntimeError('Runtime appeared during staging; nothing overwritten')
        stage.rename(destination)
    print('STAGED:', destination)
    print('Map:', map_name)
    print('Registered imported textures:', len(imports))
    print('Registered sky studies:', len(skies))
    print('Registered panorama skies:', len(panorama_skies))
    print('Registered cloud domes:', len(dome_skies))
    print('Character preview:', 'LOCAL TEST ONLY' if character else 'excluded (default)')
    print('Loot asset: original generated bag placeholder')
    print('Axe asset: original generated starter placeholder')
    print('Sword asset:', 'registered custom pilot' if sword else 'generated fallback (no custom pilot registered)')
    print('Host / standalone launch:', destination / 'launch-test.cmd')
    print('Join-only launch (use a separate runtime folder):', destination / 'launch-join.cmd')
    print('Verify this snapshot in-game; existing runtimes and map sources are unchanged.')
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='build-runtime', help='New ignored runtime folder name')
    parser.add_argument('--map', dest='map_name', default='tpp_test',
                        help='Successfully compiled map basename (default: tpp_test)')
    parser.add_argument('--character-preview', metavar='EXTERNAL_BUNDLE',
                        help='Explicit local test-only character bundle; omitted by default')
    args = parser.parse_args()
    try:
        stage_runtime(name=args.name, map_name=args.map_name, character_preview=args.character_preview)
    except (OSError, RuntimeError, ValueError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
