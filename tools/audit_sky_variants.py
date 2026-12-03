"""Read-only audit of this sky audition's source labels and staged runtime.

GPL-2.0-or-later; stdlib + existing local import_texture.py. No file writes,
network, renderer restart, source relabeling or asset imports. Can be downloaded
outside the checkout and run with --root pointing at the normal code checkout.
"""
import argparse
import hashlib
import types
import json
from pathlib import Path
import sys

# Fingerprints of the two original PNGs supplied by the user, not inferred from
# filenames, receipts or brightness. Unknown art is reported, never relabeled.
KNOWN_SOURCES = {
    'f6e2f6e869ac5180689e509641b1bee1af16cd074b9614dedb6201cc08ef6c16': 'stormy',
    '7bc9cee36c638982c7a6bd8db1ca4382801435d70848c963111e29d77cb4afb5': 'sunny',
}
SUFFIXES = ('rt', 'lf', 'bk', 'ft', 'up', 'dn')


def bounded(path, limit):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise RuntimeError('missing/non-regular file: ' + path.name)
    with path.open('rb') as stream:
        data = stream.read(limit+1)
    if len(data) > limit:
        raise RuntimeError('oversized file: ' + path.name)
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def binary_hash(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        return None
    if path.stat().st_size > 128*1024*1024:
        raise RuntimeError('oversized executable: ' + path.name)
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            result.update(block)
    return result.hexdigest()


def audit(root, runtime):
    root = Path(root).resolve()
    runtime = Path(runtime)
    if not runtime.is_absolute():
        runtime = root/runtime
    if not runtime.is_dir():
        raise RuntimeError('Runtime directory not found; use the actual staged folder name')
    decoder_path = root/'tools/import_texture.py'
    if decoder_path.is_symlink() or not decoder_path.is_file():
        raise RuntimeError('--root must name the code checkout containing tools/import_texture.py')
    # Execute the existing trusted local decoder without importlib's optional
    # __pycache__ write, preserving this diagnostic's read-only contract.
    decoder = types.ModuleType('heathen_local_png_decoder')
    decoder.__file__ = str(decoder_path)
    exec(compile(bounded(decoder_path,256*1024),str(decoder_path),'exec'),decoder.__dict__)
    rows = []
    for variant in ('sunny', 'stormy'):
        name = 'heathen_'+variant+'_v2'
        row = {'slot': name, 'expected_art': variant, 'issues': []}
        rows.append(row)
        try:
            source_env = root/'mygame/env'
            staged_env = runtime/'mygame/env'
            receipt_bytes = bounded(source_env/(name+'.sky-dome.json'),16384)
            receipt = json.loads(receipt_bytes)
            if not isinstance(receipt,dict):
                raise RuntimeError('receipt must be an object')
            source = bounded(source_env/(name+'.sky-source.png'),32*1024*1024)
            fingerprint = digest(source)
            row['actual_art'] = KNOWN_SOURCES.get(fingerprint, 'unknown source (not either supplied original)')
            row['source_sha256'] = fingerprint
            width,height,rgb = decoder.decode_png(source)
            colors = {rgb[i:i+3] for i in range(0,len(rgb),3)}
            row['dimensions'] = [width,height]
            row['color_count'] = len(colors)
            row['rgb_min'] = [min(c[i] for c in colors) for i in range(3)]
            row['rgb_max'] = [max(c[i] for c in colors) for i in range(3)]
            row['mode'] = receipt.get('mode')
            if fingerprint != receipt.get('source_sha256'):
                row['issues'].append('retained source differs from receipt')
            if row['actual_art'] in ('sunny','stormy') and row['actual_art'] != variant:
                row['issues'].append('SOURCE LABEL REVERSED: this slot contains the other supplied PNG')
            if row['actual_art'].startswith('unknown'):
                row['issues'].append('unrecognized source; do not guess its identity from filename')
            if receipt.get('name') != name or receipt.get('mode') != 'cloud-dome-smooth-v2':
                row['issues'].append('receipt name/mode is not the requested v2 slot')
            if bounded(staged_env/(name+'.sky-dome.json'),16384) != receipt_bytes:
                row['issues'].append('runtime receipt differs from current import')
            hashes = receipt.get('faces')
            if not isinstance(hashes,dict):
                raise RuntimeError('receipt has no face hashes')
            for suffix in SUFFIXES:
                filename = name+suffix+'.tga'
                face = bounded(source_env/filename,1024*1024)
                staged = bounded(staged_env/filename,1024*1024)
                if digest(face) != hashes.get(suffix):
                    row['issues'].append('import face hash mismatch: '+suffix)
                if staged != face:
                    row['issues'].append('runtime face differs from current import: '+suffix)
            config_name = 'heathen-sky-'+variant+'-v2.cfg'
            config = bounded(runtime/'mygame'/config_name,16384).decode('utf-8')
            commands = [line.strip() for line in config.splitlines()
                        if line.strip() and not line.lstrip().startswith('//')]
            row['sky_commands'] = [line for line in commands if line.split()[0] == 'sky']
            if row['sky_commands'] != ['sky '+name+' 0']:
                row['issues'].append('runtime config selects an unexpected sky')
        except (OSError,RuntimeError,ValueError,KeyError,TypeError) as error:
            row['issues'].append(str(error))
    current = binary_hash(root/'build/q2pro.exe')
    staged = binary_hash(runtime/'q2pro.exe')
    executable = ('matches current build' if current == staged else 'DIFFERS from current build') if current and staged else 'not comparable (missing Windows executable)'
    return {'variants': rows, 'runtime_executable': executable,
            'note': 'File audit only; does not prove which pixels the live renderer displays or validate a shader compile.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Normal code checkout, not a staged runtime')
    parser.add_argument('--runtime', type=Path, default=Path('build-runtime-sky-fix-v2'), help='Runtime folder, absolute or relative to --root')
    args = parser.parse_args()
    try:
        result = audit(args.root,args.runtime)
    except (OSError,RuntimeError,ValueError) as error:
        print('SKY AUDIT ERROR:',error,file=sys.stderr)
        return 1
    print('READ-ONLY SKY AUDIT - no files changed')
    for row in result['variants']:
        print('\nSLOT:',row['slot'])
        print('  Supplied artwork:',row.get('actual_art','unavailable'))
        if 'source_sha256' in row:
            print('  Source SHA256:',row['source_sha256'])
            print('  Dimensions/colors:',row['dimensions'],row['color_count'])
            print('  RGB min/max:',row['rgb_min'],row['rgb_max'])
            print('  Projection:',row['mode'])
        if 'sky_commands' in row:
            print('  Runtime sky command:', '; '.join(row['sky_commands']))
        if row['issues']:
            for issue in row['issues']:print('  CHECK:',issue)
        else:
            print('  Files/receipt/config: match')
    print('\nRuntime executable:',result['runtime_executable'])
    print(result['note'])
    return 0


if __name__=='__main__':
    sys.exit(main())
