"""Read-only 128px ground-tile audit; self-contained HTML, no image dependencies.

GPL-2.0-or-later. Does not make art seamless or modify/import any game assets.
Edge statistics are diagnostic, never an automatic seamlessness verdict.
"""

import argparse
import base64
import html
from pathlib import Path
import struct
import sys
import zlib

from import_texture import MAX_PNG_BYTES, decode_png

SIZE = 128


def encode_png(rgb):
    """Losslessly encode decoded opaque RGB for offline browser previews."""
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data +
                struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff))
    rows = b''.join(b'\0' + rgb[y * SIZE * 3:(y + 1) * SIZE * 3]
                    for y in range(SIZE))
    return (b'\x89PNG\r\n\x1a\n' +
            chunk(b'IHDR', struct.pack('>IIBBBBB', SIZE, SIZE, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def read_tile(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_PNG_BYTES:
        raise RuntimeError('Expected a PNG file, at most 32 MiB: ' + str(path))
    raw = path.read_bytes()
    width, height, rgb = decode_png(raw)
    if (width, height) != (SIZE, SIZE):
        raise RuntimeError('Ground audit requires a native 128x128 export: ' + str(path))
    return path.name, rgb


def differences(a, b):
    values = [abs(x - y) for x, y in zip(a, b)]
    return sum(values) / len(values), max(values)


def edge(rgb, side):
    if side == 'left':
        return bytes(rgb[(y * SIZE) * 3 + c] for y in range(SIZE) for c in range(3))
    if side == 'right':
        return bytes(rgb[(y * SIZE + SIZE - 1) * 3 + c] for y in range(SIZE) for c in range(3))
    if side == 'top':
        return rgb[:SIZE * 3]
    if side == 'bottom':
        return rgb[-SIZE * 3:]
    raise ValueError('Unknown edge: ' + side)


def join_statistics(a, b):
    """Ordered joins: A left of B, and A above B. RGB delta in 0..255."""
    return {'right_to_left': differences(edge(a, 'right'), edge(b, 'left')),
            'bottom_to_top': differences(edge(a, 'bottom'), edge(b, 'top'))}


def interior_mean(rgb):
    horizontal = differences(
        bytes(rgb[(y * SIZE + x) * 3 + c]
              for y in range(SIZE) for x in range(SIZE - 1) for c in range(3)),
        bytes(rgb[(y * SIZE + x + 1) * 3 + c]
              for y in range(SIZE) for x in range(SIZE - 1) for c in range(3)))[0]
    vertical = differences(rgb[:-SIZE * 3], rgb[SIZE * 3:])[0]
    return horizontal, vertical


def uri(rgb):
    return 'data:image/png;base64,' + base64.b64encode(encode_png(rgb)).decode('ascii')


def report(tiles):
    if not 1 <= len(tiles) <= 3 or any(len(rgb) != SIZE * SIZE * 3 for _, rgb in tiles):
        raise RuntimeError('Expected one to three decoded 128x128 RGB tiles')
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<title>Heathen ground tile audit</title><style>
body{background:#242424;color:#eee;font:16px system-ui;margin:24px;max-width:1100px}
h1,h2{color:#ecd0a0}p{max-width:85ch}code{color:#ecd0a0}
.repeat{width:512px;height:512px;image-rendering:pixelated;background-repeat:repeat}
.join{display:flex;width:max-content;line-height:0}.vertical{flex-direction:column}
img{width:256px;height:256px;image-rendering:pixelated;display:block}
.pairs{display:flex;gap:24px;flex-wrap:wrap}table{border-collapse:collapse}
th,td{border:1px solid #777;padding:8px;text-align:left}section{margin:32px 0}
</style><h1>Ground tile audit — native 128 × 128</h1>
<p>Offline, source-color-only preview. No filtering, recoloring or source edits.
Each repeated field is four by four tiles at native pixel size. Join previews
are enlarged 2× with nearest-neighbor display. Browser zoom may affect pixels.</p>
<p><strong>Not a seamlessness certificate.</strong> RGB edge deltas measure the
jump between neighboring pixels, not how much the borders ought to match.
Compare them with interior neighbor deltas, then inspect visible lines,
recognizable repeating patches and gameplay-angle shimmer. A constant image
scores zero but is not finished earth art. One tile always repeats.</p>''']
    images = [uri(rgb) for _, rgb in tiles]
    for i, (name, rgb) in enumerate(tiles):
        safe = html.escape(name)
        h, v = interior_mean(rgb)
        parts.append(f'<section><h2>{i + 1}. {safe}</h2>'
                     f'<p>Interior mean absolute RGB delta: horizontal {h:.2f}; vertical {v:.2f} (0–255).</p>'
                     f'<div class="repeat" role="img" aria-label="Repeated tile {safe}" '
                     f'style="background-image:url({images[i]})"></div></section>')
    parts.append('<h2>Ordered joins, including each tile with itself</h2>'
                 '<p>Left/right and top/bottom order matters. Matching random seeds '
                 'or similar colors do not prove cross-variant compatibility. '
                 'Rotated/flipped joins are not tested here.</p>'
                 '<table><tr><th>A → B</th><th>Right → left mean / max</th>'
                 '<th>Bottom → top mean / max</th></tr>')
    for i, (name_a, a) in enumerate(tiles):
        for j, (name_b, b) in enumerate(tiles):
            stats = join_statistics(a, b)
            h, v = stats['right_to_left'], stats['bottom_to_top']
            parts.append(f'<tr><td>{i + 1} → {j + 1}</td>'
                         f'<td>{h[0]:.2f} / {h[1]}</td><td>{v[0]:.2f} / {v[1]}</td></tr>')
    parts.append('</table>')
    for i, (name_a, _) in enumerate(tiles):
        for j, (name_b, _) in enumerate(tiles):
            label = html.escape(name_a + ' → ' + name_b)
            a = f'<img src="{images[i]}" alt="{html.escape(name_a)}">'
            b = f'<img src="{images[j]}" alt="{html.escape(name_b)}">'
            parts.append(f'<section><h2>{i + 1} → {j + 1}: {label}</h2>'
                         '<div class="pairs"><div><p>A left of B</p>'
                         f'<div class="join">{a}{b}</div></div>'
                         '<div><p>A above B</p>'
                         f'<div class="join vertical">{a}{b}</div></div></div></section>')
    parts.append('<p>Next: import a verified opaque base-color PNG using import_texture.py; '
                 'test a small floor patch before replacing a whole map.</p></html>')
    return '\n'.join(parts)


def audit(sources, output):
    sources = [Path(path) for path in sources]
    output = Path(output)
    if not 1 <= len(sources) <= 3:
        raise RuntimeError('Provide one to three ground PNGs')
    if output.suffix.lower() != '.html':
        raise RuntimeError('Output must end in .html')
    if output.exists() or output.is_symlink():
        raise RuntimeError('Output already exists; choose a new report filename')
    tiles = [read_tile(path) for path in sources]
    document = report(tiles)
    # Exclusive creation: never overwrite source, reports or game assets.
    with output.open('x', encoding='utf-8') as stream:
        stream.write(document)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path, nargs='+', help='One to three opaque 128x128 RGB/RGBA PNGs')
    parser.add_argument('--output', type=Path, required=True, help='New offline .html report (never overwritten)')
    args = parser.parse_args()
    try:
        output = audit(args.sources, args.output)
    except (OSError, RuntimeError, ValueError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print('Ground audit: ' + str(output.resolve()))
    print('Open the HTML in your browser. No sources or game assets were changed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
