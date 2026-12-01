"""Generate original, deterministic editor/compiler test assets (stdlib only).

These grayscale blockout assets are authored for Heathen, not extracted from
Quake II. They are distributed under the project's GPL-2.0-or-later license.
The PCX is a palette carrier, not a software renderer's lighting colormap.
"""

import argparse
from pathlib import Path
import struct


GAME_DIR = Path(__file__).resolve().parents[1] / "mygame"
TEXTURE_NAME = "heathen/blockout"


def palette_pcx():
    """Return a valid 16x16, 8-bit RLE PCX containing our grayscale palette."""
    header = struct.pack(
        "<4B6H48sBB4H54s",
        10, 5, 1, 8,                 # PCX v5, RLE, 8 bits per pixel
        0, 0, 15, 15, 16, 16,        # bounds and resolution
        bytes(48), 0, 1,             # legacy palette, reserved, one color plane
        16, 1, 16, 16, bytes(54),     # bytes/line, palette info, screen size, pad
    )
    pixels = bytearray()
    for index in range(256):
        if index >= 0xC0:
            pixels.extend((0xC1, index))
        else:
            pixels.append(index)
    # Entry 255 is reserved for transparency by Q2PRO. The WAL never uses it.
    palette = bytes(component for index in range(256) for component in (index,) * 3)
    return header + pixels + b"\x0c" + palette


def blockout_wal():
    """Return a 64x64 Quake II WAL, including all four mip levels."""
    mips = []
    for level in range(4):
        width = 64 >> level
        pixels = bytearray()
        for y in range(width):
            for x in range(width):
                # Keep a visible grid even at the smallest mip level.
                period = max(2, 16 >> level)
                if x % period == 0 or y % period == 0:
                    index = 112
                else:
                    index = 48 if ((x // period) + (y // period)) % 2 else 64
                pixels.append(index)
        mips.append(bytes(pixels))
    offsets = []
    offset = 100  # sizeof Quake II miptex_t
    for mip in mips:
        offsets.append(offset)
        offset += len(mip)
    header = struct.pack(
        "<32s6I32s3I", TEXTURE_NAME.encode("ascii"), 64, 64, *offsets,
        bytes(32), 0, 1, 0,  # no animation; no surface flags; CONTENTS_SOLID
    )
    return header + b"".join(mips)


# Original grayscale materials using the existing shared palette. Names are
# deliberately explicit: no automatic import of unknown/retail map textures.
MATERIALS = ('stone', 'brick', 'floor', 'wood', 'metal', 'steps', 'plaster', 'rock')


def material_pixel(material, x, y):
    """Sample a periodic 64x64 material; integer noise never uses global RNG."""
    x, y = x % 64, y % 64
    noise = ((x * 73 ^ y * 151 ^ x * y * 19) % 9) - 4
    if material == 'stone':
        row = y // 32
        u, v = (x + row * 16) % 32, y % 32
        value = 42 if u < 2 or v < 2 else 104 + (row * 11 + x // 32 * 7) % 19
        if u == 2 or v == 2:
            value = 142
    elif material == 'brick':
        u, v = (x + (y // 16) * 16) % 32, y % 16
        value = 40 if u < 2 or v < 2 else 92 + ((x + y * 3) // 16 % 4) * 5
        if u == 2 or v == 2:
            value = 128
    elif material == 'floor':
        u, v = x % 32, y % 32
        value = 44 if u < 2 or v < 2 else 110
        if u == 2 or v == 2:
            value = 146
        if u == 31 or v == 31:
            value = 78
    elif material == 'wood':
        u = x % 16
        value = 38 if u < 2 else 92 + ((x * 3 + (y // 8) % 2) % 7) * 3
        if y % 32 < 2 and u in (4, 12):
            value = 35  # nails, not transparent holes
    elif material == 'metal':
        value = 100 + x // 8 * 2
        if x < 2 or y < 2:
            value = 42
        if x == 2 or y == 2:
            value = 150
        if x % 56 in (4, 5) and y % 56 in (4, 5):
            value = 170
    elif material == 'steps':
        value = 112 + (x // 16 % 2) * 5
        if y % 16 < 2:
            value = 44
        elif y % 16 < 4:
            value = 156  # tread edge
    elif material == 'plaster':
        value = 138 + ((x // 8 * 3 + y // 8 * 5) % 5) * 2
    elif material == 'rock':
        value = 84 + ((x // 8 * 7 ^ y // 8 * 11) % 5) * 7
    else:
        raise ValueError('Unknown original material: ' + str(material))
    return value + noise


def material_wal(material):
    """Four box-filtered palette mip levels; opaque, solid, no surface effects."""
    if material not in MATERIALS:
        raise ValueError('Unknown original material: ' + str(material))
    name = ('heathen/' + material).encode('ascii')
    mip = bytes(material_pixel(material, x, y) for y in range(64) for x in range(64))
    mips = [mip]
    width = 64
    for _ in range(3):
        half = width // 2
        mip = bytes(sum(mip[(y * 2 + dy) * width + x * 2 + dx]
                        for dy in range(2) for dx in range(2)) // 4
                    for y in range(half) for x in range(half))
        mips.append(mip)
        width = half
    offsets = []
    offset = 100
    for mip in mips:
        offsets.append(offset)
        offset += len(mip)
    header = struct.pack('<32s6I32s3I', name, 64, 64, *offsets, bytes(32), 0, 1, 0)
    return header + b''.join(mips)


def sky_marker_wal():
    """Original editor marker with SURF_SKY (4), retaining solid brush contents."""
    data = bytearray(blockout_wal())
    struct.pack_into('<32s', data, 0, b'heathen/sky')
    struct.pack_into('<I', data, 88, 4)
    return bytes(data)


def generate_assets(game_dir=GAME_DIR):
    """Write only named original assets; leave map sources/other textures intact."""
    outputs = [
        (Path(game_dir) / "pics" / "colormap.pcx", palette_pcx()),
        (Path(game_dir) / "textures" / "heathen" / "blockout.wal", blockout_wal()),
        (Path(game_dir) / "textures" / "heathen" / "sky.wal", sky_marker_wal()),
    ]
    outputs.extend((Path(game_dir) / 'textures' / 'heathen' / (name + '.wal'),
                    material_wal(name)) for name in MATERIALS)
    for path, data in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
    return [path for path, _ in outputs]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, default=GAME_DIR)
    args = parser.parse_args()
    for path in generate_assets(args.game_dir):
        print("Generated:", path)
    print("Editor/compiler assets only; this is not a complete playable asset set.")


if __name__ == "__main__":
    main()
