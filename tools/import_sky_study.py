"""Register a deliberately repeated six-face sky STUDY, not a seamless skybox.

GPL-2.0-or-later. Uses original opaque 128x128 PNG artwork unchanged in color.
No source edits, palette changes or third-party image packages.
"""
import argparse
import json
from pathlib import Path
import sys

from build_test_map import validate_map_name
from import_texture import decode_png, digest, encode_tga, MAX_PNG_BYTES

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = ('rt', 'lf', 'bk', 'ft', 'up', 'dn')


def environment_directory(game):
    game = Path(game)
    directory = game / 'env'
    if game.is_symlink() or directory.is_symlink():
        raise RuntimeError('Sky directories must not be symlinks')
    return directory


def registered_skies(game):
    directory = environment_directory(game)
    if not directory.exists():
        return []
    receipts = sorted(directory.glob('*.sky-study.json'))
    if len(receipts) > 16:
        raise RuntimeError('At most 16 registered sky studies')
    result = []
    for path in receipts:
        name = validate_map_name(path.name[:-len('.sky-study.json')])
        if path.is_symlink() or path.stat().st_size > 16384:
            raise RuntimeError('Invalid sky-study receipt')
        data = path.read_bytes()
        receipt = json.loads(data)
        if (not isinstance(receipt, dict) or receipt.get('schema') != 1
                or receipt.get('name') != name or receipt.get('mode') != 'repeated-study'
                or receipt.get('dimensions') != [128, 128]
                or not isinstance(receipt.get('source_note'), str)
                or not receipt['source_note'].strip()
                or len(receipt['source_note']) > 512):
            raise RuntimeError('Invalid sky-study metadata')
        files = {}
        reference = None
        for suffix in SUFFIXES:
            face = directory / (name + suffix + '.tga')
            if face.is_symlink() or face.stat().st_size != 18 + 128 * 128 * 3:
                raise RuntimeError('Invalid/missing sky-study face: ' + str(face))
            pixels = face.read_bytes()
            if (pixels[:18] != encode_tga(128, b'')
                    or digest(pixels) != receipt.get('face_sha256')
                    or (reference is not None and reference != pixels)):
                raise RuntimeError('Sky-study face differs from receipt: ' + str(face))
            reference = pixels
            files[face.name] = pixels
        files[path.name] = data
        result.append((receipt, files))
    return result


def import_sky(source, name='heathen_cloud_study', source_note='', root=ROOT):
    validate_map_name(name)
    if not source_note.strip() or len(source_note) > 512:
        raise RuntimeError('Provide a source/provenance note (1-512 characters)')
    source = Path(source)
    if source.suffix.lower() != '.png' or source.stat().st_size > MAX_PNG_BYTES:
        raise RuntimeError('Expected PNG, at most 32 MiB')
    original = source.read_bytes()
    width, height, rgb = decode_png(original)
    if (width, height) != (128, 128):
        raise RuntimeError('This study tool requires a native opaque 128x128 PNG')
    directory = environment_directory(Path(root) / 'mygame')
    filenames = [name + suffix + '.tga' for suffix in SUFFIXES]
    receipt_name = name + '.sky-study.json'
    for filename in (*filenames, receipt_name):
        path = directory / filename
        if path.exists() or path.is_symlink():
            raise RuntimeError('Sky export exists; choose a new --name, nothing overwritten')
    tga = encode_tga(128, rgb)
    receipt = {'schema': 1, 'name': name, 'mode': 'repeated-study', 'dimensions': [128, 128],
               'source_file': source.name, 'source_sha256': digest(original),
               'source_note': source_note.strip(), 'face_sha256': digest(tga)}
    directory.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects previous artwork. Receipt is published last;
    # interrupted imports can't be accepted by staging as a complete study.
    for filename in filenames:
        with (directory / filename).open('xb') as stream:
            stream.write(tga)
    with (directory / receipt_name).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(receipt, indent=2) + '\n')
    print('SKY STUDY REGISTERED:', name)
    print('Six IDENTICAL faces: seams/repetition expected; not a finished environment.')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--name', default='heathen_cloud_study')
    parser.add_argument('--source-note', required=True)
    args = parser.parse_args()
    try:
        import_sky(args.source, args.name, args.source_note)
    except (OSError, ValueError, RuntimeError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
