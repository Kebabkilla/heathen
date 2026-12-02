"""Project an original/licensed opaque 2:1 panorama to six matching Q2 sky faces.

GPL-2.0-or-later, standard library only. Nearest sampling preserves source colors.
No source/palette/map edits. Shared cube edges sample identical world directions.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

from build_test_map import validate_map_name
from import_texture import decode_png, digest, MAX_PNG_BYTES
from import_sky_study import SUFFIXES, environment_directory

ROOT = Path(__file__).resolve().parents[1]
# Exactly src/refresh/sky.c:st_to_vec, not a generic OpenGL cube convention.
ST_TO_VEC = ((3, -1, 2), (-3, 1, 2), (1, 3, 2), (-1, -3, 2), (-2, -1, 3), (2, -1, -3))


def direction(face, x, y, size):
    b = ((2*x - size + 1) / (size - 1), (size - 1 - 2*y) / (size - 1), 1)
    return tuple(b[abs(k) - 1] * (1 if k > 0 else -1) for k in ST_TO_VEC[face])


def sample(rgb, width, height, vector):
    x, y, z = vector
    length = math.sqrt(x*x + y*y + z*z)
    u = (math.atan2(y, x) / (2 * math.pi) + .5) % 1
    v = math.acos(max(-1, min(1, z / length))) / math.pi
    # Input explicitly duplicates its wrap edge and has uniform pole rows.
    px = min(width - 1, int(u * (width - 1) + .5))
    py = min(height - 1, int(v * (height - 1) + .5))
    offset = (py * width + px) * 3
    return rgb[offset:offset + 3]


def tga(size, rgb=b''):
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, size, size, 24, 0x20)
    bgr = bytearray(rgb)
    bgr[0::3], bgr[2::3] = rgb[2::3], rgb[0::3]
    return header + bgr


def project(width, height, rgb, size):
    if size not in (128, 256) or width not in (256, 512, 1024, 2048) or height * 2 != width:
        raise RuntimeError('Use an opaque 256x128, 512x256, 1024x512 or 2048x1024 panorama; faces 128 or 256')
    if len(rgb) != width * height * 3:
        raise RuntimeError('Invalid panorama pixel count')
    for y in range(height):
        offset = y * width * 3
        if rgb[offset:offset + 3] != rgb[offset + (width - 1)*3:offset + width*3]:
            raise RuntimeError('Panorama left/right edge differs; fix its wrap before importing')
    for y in (0, height - 1):
        row = rgb[y*width*3:(y+1)*width*3]
        if row != row[:3] * width:
            raise RuntimeError('Panorama pole rows must be uniform to avoid a pinched seam')
    return {suffix: tga(size, b''.join(sample(rgb, width, height, direction(face, x, y, size))
                                     for y in range(size) for x in range(size)))
            for face, suffix in enumerate(SUFFIXES)}


def registered_panorama_skies(game):
    directory = environment_directory(game)
    receipts = sorted(directory.glob('*.sky-panorama.json'))
    if len(receipts) > 16:
        raise RuntimeError('At most 16 registered panorama skies')
    result = []
    for path in receipts:
        name = validate_map_name(path.name[:-len('.sky-panorama.json')])
        if path.is_symlink() or path.stat().st_size > 16384:
            raise RuntimeError('Invalid sky-panorama receipt')
        data = path.read_bytes()
        receipt = json.loads(data)
        size = receipt.get('face_size') if isinstance(receipt, dict) else None
        if (type(size) is not int or size not in (128, 256) or receipt.get('schema') != 1 or receipt.get('name') != name
                or receipt.get('mode') != 'panorama-nearest'
                or not isinstance(receipt.get('source_note'), str)
                or not 1 <= len(receipt['source_note'].strip()) <= 512
                or not isinstance(receipt.get('faces'), dict)
                or set(receipt['faces']) != set(SUFFIXES)):
            raise RuntimeError('Invalid sky-panorama metadata')
        files = {}
        for suffix in SUFFIXES:
            face = directory / (name + suffix + '.tga')
            if face.is_symlink() or face.stat().st_size != 18 + size*size*3:
                raise RuntimeError('Invalid/missing panorama face')
            pixels = face.read_bytes()
            if pixels[:18] != tga(size) or digest(pixels) != receipt.get('faces', {}).get(suffix):
                raise RuntimeError('Panorama face differs from receipt')
            files[face.name] = pixels
        files[path.name] = data
        result.append((receipt, files))
    return result


def import_panorama(source, name, source_note, size=256, root=ROOT):
    validate_map_name(name)
    if not isinstance(source_note, str) or not 1 <= len(source_note.strip()) <= 512:
        raise RuntimeError('Provide a source/provenance note (1-512 characters)')
    source = Path(source)
    if source.suffix.lower() != '.png' or source.stat().st_size > MAX_PNG_BYTES:
        raise RuntimeError('Expected PNG, at most 32 MiB')
    original = source.read_bytes()
    width, height, rgb = decode_png(original)
    directory = environment_directory(Path(root) / 'mygame')
    names = [name + suffix + '.tga' for suffix in SUFFIXES] + [name + '.sky-panorama.json', name + '.sky-study.json']
    if any((directory / n).exists() or (directory / n).is_symlink() for n in names):
        raise RuntimeError('Sky export exists; choose another --name, nothing overwritten')
    faces = project(width, height, rgb, size)
    receipt = {'schema': 1, 'mode': 'panorama-nearest', 'name': name,
               'source_file': source.name, 'source_sha256': digest(original),
               'source_note': source_note.strip(), 'source_dimensions': [width, height],
               'face_size': size, 'faces': {key: digest(value) for key, value in faces.items()}}
    directory.mkdir(parents=True, exist_ok=True)
    for suffix, data in faces.items():
        with (directory / (name + suffix + '.tga')).open('xb') as stream:
            stream.write(data)
    with (directory / (name + '.sky-panorama.json')).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(receipt, indent=2) + '\n')
    print('PANORAMA SKY REGISTERED:', name, '- six projected faces, source colors preserved')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--name', required=True)
    parser.add_argument('--source-note', required=True)
    parser.add_argument('--size', type=int, choices=(128, 256), default=256)
    args = parser.parse_args()
    try:
        import_panorama(args.source, args.name, args.source_note, args.size)
    except (OSError, ValueError, TypeError, RuntimeError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
