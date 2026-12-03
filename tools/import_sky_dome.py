"""Project an original square cloud painting onto a hemispherical sky dome.

GPL-2.0-or-later; stdlib only. Deterministic nearest samples, no AI imagery.
Not an equirectangular panorama and not six repeated square faces. A single
stereographic cap puts the source center overhead; its disk perimeter meets a
quiet horizon. Ordered color selection fades to a source color without inventing
new colors in v1. Optional --smooth v2 uses bilinear source samples and a
continuous RGB horizon blend (adds intermediate colors, no ordered dots).
The lower hemisphere uses that same horizon color.
"""
import argparse
import json
import math
from pathlib import Path
import sys

from build_test_map import validate_map_name
from import_texture import decode_png, digest, MAX_PNG_BYTES
from import_sky_panorama import direction, tga
from import_sky_study import SUFFIXES, environment_directory

ROOT = Path(__file__).resolve().parents[1]
NEAREST = 'cloud-dome-nearest-v1'
SMOOTH = 'cloud-dome-smooth-v2'
DOME_SIZES = (128, 256, 512, 1024)
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def horizon_color(rgb):
    # The user's gradients begin with open-sky/shadow color. No global palette
    # replacement: choose the darkest RGB already present in this image.
    colors = {rgb[i:i+3] for i in range(0, len(rgb), 3)}
    return min(colors, key=lambda c: (2126*c[0]+7152*c[1]+722*c[2], c))


def sample(rgb, width, vector, horizon, mode=NEAREST):
    length = math.sqrt(sum(v*v for v in vector))
    x, y, z = (v/length for v in vector)
    if z <= 0:
        return horizon
    # Map the upper hemisphere continuously into one disk in the source square.
    # No pole singularity, periodic seam, arbitrary source wrap or cube-face ID.
    u, v = .5 + .5*x/(1+z), .5 - .5*y/(1+z)
    px = min(width-1, max(0, int(u*(width-1)+.5)))
    py = min(width-1, max(0, int(v*(width-1)+.5)))
    if mode == SMOOTH:
        # Local sky-only interpolation, not a global palette/filter change.
        fx, fy = u*(width-1), v*(width-1)
        x0, y0 = int(fx), int(fy)
        x1, y1 = min(width-1,x0+1), min(width-1,y0+1)
        tx, ty = fx-x0, fy-y0
        amount = min(1.0, z/.35)
        amount = amount*amount*(3-2*amount)
        result = []
        for channel in range(3):
            a = rgb[(y0*width+x0)*3+channel]*(1-tx) + rgb[(y0*width+x1)*3+channel]*tx
            b = rgb[(y1*width+x0)*3+channel]*(1-tx) + rgb[(y1*width+x1)*3+channel]*tx
            color = a*(1-ty)+b*ty
            result.append(round(horizon[channel]*(1-amount)+color*amount))
        return bytes(result)
    # Fade clouds below ~20 degrees elevation. Source pixel coordinates keep
    # dither anchored in the dome and identical across shared cube directions.
    amount = min(1.0, z/.35)
    amount = amount*amount*(3-2*amount)
    if amount < (BAYER[py % 4][px % 4]+.5)/16:
        return horizon
    offset = (py*width+px)*3
    return rgb[offset:offset+3]


def project(width, height, rgb, size, mode=NEAREST):
    if mode not in (NEAREST, SMOOTH):
        raise RuntimeError('Unknown cloud-dome projection mode')
    if type(size) is not int or size not in DOME_SIZES or width != height or width not in DOME_SIZES:
        raise RuntimeError('Use a square 128/256/512/1024 cloud PNG; cube faces 128, 256, 512 or 1024')
    if len(rgb) != width*height*3:
        raise RuntimeError('Invalid cloud pixel count')
    horizon = horizon_color(rgb)
    return {suffix: tga(size, b''.join(sample(rgb, width, direction(face, x, y, size), horizon, mode)
                                     for y in range(size) for x in range(size)))
            for face, suffix in enumerate(SUFFIXES)}


def plain_directory(game):
    game = Path(game).absolute()
    if any(path.is_symlink() for path in (game, *game.parents)):
        raise RuntimeError('Sky directory ancestors must not be symlinks')
    return environment_directory(game)


def import_dome(source, name, source_note, size=256, root=ROOT, smooth=False):
    validate_map_name(name)
    if not isinstance(source_note, str) or not 1 <= len(source_note.strip()) <= 512:
        raise RuntimeError('Provide a source/provenance note (1-512 characters)')
    source = Path(source)
    if source.is_symlink() or source.suffix.lower() != '.png' or source.stat().st_size > MAX_PNG_BYTES:
        raise RuntimeError('Use a regular source PNG, at most 32 MiB')
    original = source.read_bytes()
    width, height, rgb = decode_png(original)
    mode = SMOOTH if smooth else NEAREST
    faces = project(width, height, rgb, size, mode)
    directory = plain_directory(Path(root)/'mygame')
    receipt_name = name+'.sky-dome.json'
    source_name = name+'.sky-source.png'
    files = {name+suffix+'.tga': data for suffix, data in faces.items()}
    receipt = {'schema': 1, 'mode': mode, 'name': name,
               'source_file': source.name, 'source_note': source_note.strip(),
               'source_sha256': digest(original), 'source_dimensions': [width, height],
               'face_size': size, 'horizon_rgb': list(horizon_color(rgb)),
               'faces': {suffix: digest(data) for suffix, data in faces.items()}}
    files[source_name] = original
    files[receipt_name] = (json.dumps(receipt, indent=2)+'\n').encode('utf-8')
    collisions = set(files) | {name+'.sky-study.json', name+'.sky-panorama.json'}
    if any((directory/n).exists() or (directory/n).is_symlink() for n in collisions):
        raise RuntimeError('Sky export exists; choose another name, nothing overwritten')
    directory.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        # Validate all data first, then create exact files exclusively. Publish
        # receipt last; clean up only files created by this call on failure.
        for filename, data in files.items():
            with (directory/filename).open('xb') as stream:
                created.append(directory/filename)
                stream.write(data)
    except OSError:
        for path in reversed(created):
            path.unlink()
        raise
    print('CLOUD DOME REGISTERED:', name)
    print('Projection:', mode, '- face size:', size)
    print('Source SHA256:', receipt['source_sha256'])
    print('Horizon RGB:', receipt['horizon_rgb'])
    return receipt


def registered_domes(game):
    directory = plain_directory(game)
    paths = sorted(directory.glob('*.sky-dome.json'))
    if len(paths) > 16:
        raise RuntimeError('At most 16 registered cloud domes')
    result = []
    for path in paths:
        name = validate_map_name(path.name[:-len('.sky-dome.json')])
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
            raise RuntimeError('Invalid cloud-dome receipt')
        data = path.read_bytes()
        receipt = json.loads(data)
        if (not isinstance(receipt, dict) or type(receipt.get('schema')) is not int or receipt['schema'] != 1
                or receipt.get('mode') not in (NEAREST, SMOOTH) or receipt.get('name') != name
                or not isinstance(receipt.get('source_note'), str)
                or not 1 <= len(receipt['source_note'].strip()) <= 512
                or type(receipt.get('face_size')) is not int or receipt['face_size'] not in DOME_SIZES):
            raise RuntimeError('Invalid cloud-dome metadata')
        source = directory/(name+'.sky-source.png')
        if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_PNG_BYTES:
            raise RuntimeError('Missing/invalid retained cloud-dome source')
        original = source.read_bytes()
        width, height, rgb = decode_png(original)
        if (receipt.get('source_sha256') != digest(original) or receipt.get('source_dimensions') != [width,height]
                or receipt.get('horizon_rgb') != list(horizon_color(rgb))):
            raise RuntimeError('Cloud-dome source/receipt differs')
        faces = project(width, height, rgb, receipt['face_size'], receipt['mode'])
        if receipt.get('faces') != {suffix: digest(face) for suffix,face in faces.items()}:
            raise RuntimeError('Cloud-dome face receipt differs from regenerated source')
        files = {path.name: data}
        for suffix, expected in faces.items():
            face = directory/(name+suffix+'.tga')
            if (face.is_symlink() or not face.is_file() or face.stat().st_size != len(expected)
                    or face.read_bytes() != expected):
                raise RuntimeError('Cloud-dome face differs from regenerated source')
            files[face.name] = expected
        result.append((receipt, files))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--name', required=True)
    parser.add_argument('--source-note', required=True)
    parser.add_argument('--size', type=int, choices=DOME_SIZES, default=256)
    parser.add_argument('--smooth', action='store_true',
                        help='Sky-only bilinear sampling and continuous horizon blend (adds intermediate RGB colors)')
    args = parser.parse_args()
    try:
        import_dome(args.source,args.name,args.source_note,args.size,smooth=args.smooth)
    except (OSError,ValueError,RuntimeError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
