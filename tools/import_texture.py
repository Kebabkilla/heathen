"""Import an opaque RGB/RGBA PNG into an aspect-preserving WAL/TGA pair.

Stdlib only, GPL-2.0-or-later. Never edits source images, maps or the palette.
Only textures/imported/<name> exports with receipts are eligible for staging.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
SIZES = (64, 128)
ASPECTS = {'1:1': (1, 1), '1:2': (1, 2), '2:1': (2, 1),
           '1:4': (1, 4), '4:1': (4, 1)}
MAX_PNG_BYTES = 32 * 1024 * 1024
MAX_DIMENSION = 4096
MAX_PIXELS = 2048 * 2048


def validate_name(name):
    # WAL's internal name is 32 bytes including NUL, hence 22 for basename.
    if (not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,21}', name)
            or name in {'con', 'prn', 'aux', 'nul'}
            or re.fullmatch(r'(?:com|lpt)[1-9]', name)):
        raise RuntimeError('Texture name: 1-22 lowercase letters/digits/underscores, '
                           'leading letter, no path/extension/Windows device name')
    return name


def paeth(a, b, c):
    p = a + b - c
    distances = (abs(p - a), abs(p - b), abs(p - c))
    return (a, b, c)[distances.index(min(distances))]


def decode_png(data):
    """Narrow, bounded PNG reader: 8-bit RGB/RGBA, no interlace/transparency."""
    if len(data) > MAX_PNG_BYTES or data[:8] != b'\x89PNG\r\n\x1a\n':
        raise RuntimeError('Expected PNG, at most 32 MiB')
    position = 8
    header = None
    compressed = bytearray()
    seen_idat = ended_idat = ended = False
    while position < len(data):
        if len(data) - position < 12:
            raise RuntimeError('Truncated PNG chunk')
        length, kind = struct.unpack_from('>I4s', data, position)
        position += 8
        if length > len(data) - position - 4:
            raise RuntimeError('Truncated PNG chunk data')
        payload = data[position:position + length]
        crc = struct.unpack_from('>I', data, position + length)[0]
        if zlib.crc32(kind + payload) & 0xffffffff != crc:
            raise RuntimeError('PNG chunk CRC mismatch')
        position += length + 4
        if header is None and kind != b'IHDR':
            raise RuntimeError('PNG must begin with IHDR')
        if kind == b'IHDR':
            if header is not None or length != 13:
                raise RuntimeError('Invalid/duplicate PNG IHDR')
            header = struct.unpack('>IIBBBBB', payload)
            width, height, depth, color, compression, filtering, interlace = header
            if (not (1 <= width <= MAX_DIMENSION and 1 <= height <= MAX_DIMENSION)
                    or width * height > MAX_PIXELS):
                raise RuntimeError('PNG dimensions must be 1-4096, at most 4194304 total pixels')
            if depth != 8 or color not in (2, 6) or compression or filtering or interlace:
                raise RuntimeError('Export PNG as 8-bit RGB or RGBA, non-interlaced (not indexed/16-bit)')
        elif kind == b'IDAT':
            if ended_idat:
                raise RuntimeError('PNG IDAT chunks must be consecutive')
            compressed.extend(payload)
            seen_idat = True
        elif kind == b'IEND':
            if length or not seen_idat or position != len(data):
                raise RuntimeError('Invalid PNG end/trailing data')
            ended = True
            break
        else:
            if seen_idat:
                ended_idat = True
            if kind in (b'acTL', b'fcTL', b'fdAT'):
                raise RuntimeError('Animated PNG unsupported; export one still RGB/RGBA frame')
            if kind == b'tRNS':
                raise RuntimeError('Transparent PNG unsupported; flatten onto an opaque background')
            if not kind[0] & 32 and kind != b'PLTE':
                raise RuntimeError('Unsupported critical PNG chunk')
    if not ended or header is None:
        raise RuntimeError('Missing PNG header/data/end')
    channels = 3 if header[3] == 2 else 4
    stride = width * channels
    expected = (stride + 1) * height
    inflater = zlib.decompressobj()
    try:
        raw = inflater.decompress(compressed, expected + 1)
    except zlib.error as error:
        raise RuntimeError('Invalid PNG compressed data') from error
    if (len(raw) != expected or not inflater.eof or inflater.unconsumed_tail
            or inflater.unused_data):
        raise RuntimeError('PNG decompressed length/stream mismatch')
    previous = bytes(stride)
    rgb = bytearray()
    for y in range(height):
        start = y * (stride + 1)
        method = raw[start]
        if method > 4:
            raise RuntimeError('Invalid PNG scanline filter')
        row = bytearray(raw[start + 1:start + 1 + stride])
        if method:
            for x in range(stride):
                left = row[x - channels] if x >= channels else 0
                above = previous[x]
                corner = previous[x - channels] if x >= channels else 0
                predictor = (left if method == 1 else above if method == 2 else
                             (left + above) // 2 if method == 3 else paeth(left, above, corner))
                row[x] = (row[x] + predictor) & 255
        if channels == 4:
            if any(alpha != 255 for alpha in row[3::4]):
                raise RuntimeError('Transparent PNG unsupported; flatten onto an opaque background')
            for x in range(0, stride, 4):
                rgb.extend(row[x:x + 3])
        else:
            rgb.extend(row)
        previous = row
    return width, height, bytes(rgb)


def export_dimensions(size):
    """Legacy square size or explicit bounded power-of-two rectangle."""
    dimensions = (size, size) if type(size) is int else size
    if (not isinstance(dimensions, (tuple, list)) or len(dimensions) != 2
            or any(type(value) is not int for value in dimensions)):
        raise RuntimeError('Invalid export dimensions')
    width, height = dimensions
    short, long = min(dimensions), max(dimensions)
    if short not in SIZES or long not in (short, short * 2, short * 4):
        raise RuntimeError('Export needs short edge 64/128 and aspect ratio 1:1, 1:2 or 1:4 (either orientation)')
    return width, height


def target_dimensions(width, height, size, aspect='source'):
    """Preserve source aspect by default; only explicitly override packed art."""
    if type(size) is not int or size not in SIZES:
        raise RuntimeError('Target short edge must be 64/128')
    if aspect != 'source':
        if not isinstance(aspect, str) or aspect not in ASPECTS:
            raise RuntimeError('Aspect must be source, 1:1, 1:2, 2:1, 1:4 or 4:1')
        out_width, out_height = (size * factor for factor in ASPECTS[aspect])
        if (width < out_width or height < out_height or width % out_width
                or height % out_height):
            raise RuntimeError('Explicit aspect needs integer reductions on both axes; no upscaling')
        return export_dimensions((out_width, out_height))
    short = min(width, height)
    if short < size or short % size:
        raise RuntimeError('Source short edge must be an integer multiple of target 64/128')
    scale = short // size
    if width % scale or height % scale:
        raise RuntimeError('Source dimensions must share one integer downscale factor')
    return export_dimensions((width // scale, height // scale))


def downsample(width, height, rgb, size, aspect='source'):
    """Integer area average; axis reductions may differ only by explicit request."""
    out_width, out_height = target_dimensions(width, height, size, aspect)
    if len(rgb) != width * height * 3:
        raise RuntimeError('RGB pixel count differs from source dimensions')
    scale_x, scale_y = width // out_width, height // out_height
    count = scale_x * scale_y
    result = bytearray()
    for y in range(out_height):
        for x in range(out_width):
            totals = [0, 0, 0]
            for dy in range(scale_y):
                start = ((y * scale_y + dy) * width + x * scale_x) * 3
                for offset in range(start, start + scale_x * 3, 3):
                    for channel in range(3):
                        totals[channel] += rgb[offset + channel]
            result.extend(value // count for value in totals)
    return bytes(result)


def encode_tga(size, rgb):
    # Uncompressed, opaque BGR, top-left origin. Supported by built-in TGA loader.
    width, height = export_dimensions(size)
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0x20)
    bgr = bytearray(rgb)
    bgr[0::3], bgr[2::3] = rgb[2::3], rgb[0::3]
    return header + bytes(bgr)


def encode_wal(name, size, rgb):
    validate_name(name)
    out_width, out_height = export_dimensions(size)
    if len(rgb) != out_width * out_height * 3:
        raise RuntimeError('RGB pixel count differs from export dimensions')
    mip = bytes(min(254, (77 * r + 150 * g + 29 * b + 128) >> 8)
                for r, g, b in zip(rgb[0::3], rgb[1::3], rgb[2::3]))
    offsets, mips, offset = [], [], 100
    width, height = out_width, out_height
    for level in range(4):
        offsets.append(offset)
        mips.append(mip)
        offset += len(mip)
        if level < 3:
            half = width // 2
            mip = bytes(sum(mip[(y * 2 + dy) * width + x * 2 + dx]
                            for dy in range(2) for dx in range(2)) // 4
                        for y in range(height // 2) for x in range(half))
            width, height = half, height // 2
    return struct.pack('<32s6I32s3I', ('imported/' + name).encode('ascii'),
                       out_width, out_height, *offsets, bytes(32), 0, 1, 0) + b''.join(mips)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def import_directory(game):
    game = Path(game)
    directory = game / 'textures/imported'
    if any(path.is_symlink() for path in (game, game / 'textures', directory)):
        raise RuntimeError('Texture export directories must not be symlinks')
    return directory


def read_import(directory, name):
    """Validate exact local files, never receipt-provided paths or recursive trees."""
    validate_name(name)
    receipt_path = directory / (name + '.texture.json')
    if receipt_path.is_symlink() or receipt_path.stat().st_size > 16384:
        raise RuntimeError('Invalid imported texture receipt: ' + str(receipt_path))
    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    if not isinstance(receipt, dict):
        raise RuntimeError('Invalid imported texture receipt: ' + str(receipt_path))
    # Keep v1 square receipts/bytes usable without a forced reimport.
    if receipt.get('schema') == 1 and 'dimensions' not in receipt:
        size = receipt.get('size')
        if type(size) is not int or size not in SIZES:
            raise RuntimeError('Invalid legacy square import size')
    elif receipt.get('schema') == 2 and 'size' not in receipt:
        size = receipt.get('dimensions')
    else:
        raise RuntimeError('Invalid imported texture receipt schema/dimensions')
    width, height = export_dimensions(size)
    if 'aspect_override' in receipt:
        aspect = receipt['aspect_override']
        source_dimensions = receipt.get('source_dimensions')
        if (not isinstance(aspect, str) or aspect not in ASPECTS
                or not isinstance(source_dimensions, list) or len(source_dimensions) != 2
                or any(type(value) is not int or not 1 <= value <= MAX_DIMENSION
                       for value in source_dimensions)
                or source_dimensions[0] * source_dimensions[1] > MAX_PIXELS
                or target_dimensions(*source_dimensions, min(width, height), aspect) != (width, height)):
            raise RuntimeError('Invalid explicit aspect metadata in import receipt')
    if (receipt.get('material') != 'imported/' + name
            or not isinstance(receipt.get('source_note'), str) or not receipt['source_note'].strip()
            or len(receipt['source_note']) > 512
            or not isinstance(receipt.get('source_file'), str)
            or not isinstance(receipt.get('source_sha256'), str)
            or not re.fullmatch('[a-f0-9]{64}', receipt['source_sha256'])):
        raise RuntimeError('Invalid imported texture receipt: ' + str(receipt_path))
    files = {}
    for extension in ('wal', 'tga'):
        path = directory / (name + '.' + extension)
        expected_length = (100 + sum((width >> level) * (height >> level) for level in range(4))
                           if extension == 'wal' else 18 + width * height * 3)
        if path.is_symlink() or path.stat().st_size != expected_length:
            raise RuntimeError('Invalid imported texture output: ' + str(path))
        data = path.read_bytes()
        if receipt.get(extension + '_sha256') != digest(data):
            raise RuntimeError('Imported texture differs from receipt: ' + str(path))
        files[path.name] = data
    tga = files[name + '.tga']
    if tga[:18] != encode_tga(size, b''):
        raise RuntimeError('Invalid imported TGA header')
    bgr = tga[18:]
    rgb = bytearray(bgr)
    rgb[0::3], rgb[2::3] = bgr[2::3], bgr[0::3]
    if files[name + '.wal'] != encode_wal(name, size, rgb):
        raise RuntimeError('Imported WAL does not match its color TGA/palette')
    files[receipt_path.name] = receipt_bytes
    return receipt, files


def registered_imports(game):
    directory = import_directory(game)
    if not directory.exists():
        return []
    receipts = sorted(directory.glob('*.texture.json'))
    if len(receipts) > 128:
        raise RuntimeError('At most 128 registered imported textures per snapshot')
    return [read_import(directory, path.name[:-len('.texture.json')]) for path in receipts]


def import_texture(source, name, size=64, source_note='', replace=False, root=ROOT, aspect='source'):
    validate_name(name)
    if size not in SIZES or not source_note.strip() or len(source_note) > 512:
        raise RuntimeError('Choose size 64/128 and provide --source-note (1-512 characters)')
    source = Path(source)
    if source.suffix.lower() != '.png' or source.stat().st_size > MAX_PNG_BYTES:
        raise RuntimeError('Source must be a PNG, at most 32 MiB')
    source_bytes = source.read_bytes()
    width, height, rgb = decode_png(source_bytes)
    dimensions = target_dimensions(width, height, size, aspect)
    rgb = downsample(width, height, rgb, size, aspect)
    wal, tga = encode_wal(name, dimensions, rgb), encode_tga(dimensions, rgb)
    directory = import_directory(Path(root) / 'mygame')
    targets = [directory / (name + extension) for extension in ('.wal', '.tga', '.texture.json')]
    if any(path.exists() or path.is_symlink() for path in targets):
        if not replace:
            raise RuntimeError('Export exists; use a new --name or --replace for a verified prior import')
        read_import(directory, name)  # Never overwrite unregistered or manually edited files.
    receipt = {'schema': 1, 'material': 'imported/' + name, 'size': size,
               'source_file': source.name, 'source_sha256': digest(source_bytes),
               'source_dimensions': [width, height], 'source_note': source_note.strip(),
               'wal_sha256': digest(wal), 'tga_sha256': digest(tga)}
    if dimensions[0] != dimensions[1]:
        receipt['schema'] = 2
        del receipt['size']
        receipt['dimensions'] = list(dimensions)
    if aspect != 'source':
        receipt['aspect_override'] = aspect
    outputs = (wal, tga, (json.dumps(receipt, indent=2) + '\n').encode('utf-8'))
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.import-', dir=directory) as temporary:
        for path, data in zip(targets, outputs):
            (Path(temporary) / path.name).write_bytes(data)
        # Receipt last: a failed/interrupted publication cannot look successful.
        targets[2].unlink(missing_ok=True)
        for target in targets:
            (Path(temporary) / target.name).replace(target)
    print('IMPORTED:', receipt['material'], '{}x{}'.format(*dimensions))
    print('Original PNG unchanged. Reload TrenchBroom assets; apply material; save/recompile map.')
    print('Stage fresh runtimes; default TGA overrides preserve color in-game.')
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--name', required=True, help='New imported-material basename, e.g. test_brick')
    parser.add_argument('--size', type=int, choices=SIZES, default=64,
                        help='Target SHORT edge; preserve square/1:2/1:4 aspect (default: 64)')
    parser.add_argument('--aspect', choices=('source', *ASPECTS), default='source',
                        help='Default source preserves proportions; override only for intentionally packed/stretched art')
    parser.add_argument('--source-note', required=True, help='Your source/license/provenance note; not a license grant')
    parser.add_argument('--replace', action='store_true', help='Replace only a verified existing import')
    args = parser.parse_args()
    try:
        import_texture(args.source, args.name, args.size, args.source_note, args.replace, aspect=args.aspect)
    except (OSError, ValueError, RuntimeError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
