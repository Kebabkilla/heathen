"""Bake opt-in static crate hulls into a disposable Quake II map copy.

Original stdlib-only tooling, GPL-2.0-or-later. No source/asset writes.
The generated world brushes use native solid/nodraw collision on both peers.
"""
import math
import re
import struct

MAX_BYTES = 32 * 1024 * 1024
VERSION = 2
HORIZONTAL_INSET = 0.5  # Fixed world units per side; never lower the support top.
BAKED_FLAG = 1  # Reserved for compiler output, never set in the editor.


def tokens(data):
    pattern = re.compile(rb'\s+|//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|[{}]|[^\s{}"]+')
    pos = 0
    while pos < len(data):
        match = pattern.match(data, pos)
        if not match:
            raise RuntimeError('Unterminated map string near byte ' + str(pos))
        raw = match.group()
        if not raw.isspace() and not raw.startswith((b'//', b'/*')):
            yield raw, pos, match.end()
        pos = match.end()


def entities(data):
    stream = iter(tokens(data))
    for token in stream:
        if token[0] != b'{':
            raise RuntimeError('Expected a map entity opening brace')
        pairs = []
        for token in stream:
            raw = token[0]
            if raw == b'}':
                yield pairs, token[1]
                break
            if raw == b'{':
                depth = 1
                for nested in stream:
                    if nested[0] == b'{': depth += 1
                    if nested[0] == b'}': depth -= 1
                    if not depth: break
                if depth:
                    raise RuntimeError('Unclosed map brush')
            elif raw.startswith(b'"'):
                value = next(stream, None)
                if value is None or not value[0].startswith(b'"'):
                    raise RuntimeError('Expected a quoted map property value')
                pairs.append((raw[1:-1], value[0][1:-1], value[1], value[2]))
            else:
                raise RuntimeError('Unexpected token outside map brush')
        else:
            raise RuntimeError('Unclosed map entity')


def number(value, label):
    try:
        result = struct.unpack('<f', struct.pack('<f', float(value)))[0]
    except (ValueError, OverflowError, struct.error):
        raise RuntimeError('Invalid finite ' + label) from None
    if not math.isfinite(result):
        raise RuntimeError('Invalid finite ' + label)
    return result


def crate_geometry(pairs):
    values = {}
    critical = {b'classname', b'origin', b'angle', b'angles', b'crate_scale', b'crate_collision', b'spawnflags'}
    yaw = 0
    for key, value, _, _ in pairs:
        if key in critical and key in values:
            raise RuntimeError('Duplicate crate property: ' + key.decode('ascii'))
        values[key] = value
        if key == b'angle':
            yaw = number(value, 'crate angle')
        if key == b'angles':
            angles = value.split()
            if len(angles) != 3:
                raise RuntimeError('Crate angles must contain three numbers')
            pitch, yaw, roll = [number(v, 'crate angles') for v in angles]
            if pitch or roll:
                raise RuntimeError('Compiled crate hull supports yaw only; set pitch/roll to 0')
    try:
        flags = int(values.get(b'spawnflags', b'0'))
    except ValueError:
        raise RuntimeError('Invalid crate spawnflags') from None
    if flags:
        raise RuntimeError('Compiled crate hull requires spawnflags 0 (no conditional spawns or baked copies)')
    origin = values.get(b'origin', b'').split()
    if len(origin) != 3:
        raise RuntimeError('Compiled crate hull requires an explicit three-number origin')
    origin = [number(v, 'crate origin') for v in origin]
    requested = number(values.get(b'crate_scale', b'1'), 'crate_scale')
    scale = 1 if requested <= 0 else math.floor(min(4, max(.5, requested)) * 2 + .5) / 2
    # Match C's float scale/yaw inputs. Plane vertices use double precision and
    # six decimal places to avoid the coarse 8-unit entity-box quantization.
    radians = math.radians(math.fmod(yaw, 360))
    c, s = math.cos(radians), math.sin(radians)
    e, h = 16 * scale - HORIZONTAL_INSET, 32 * scale
    faces = [
        ((-e,-e,0),( e, e,0),(-e, e,0)),
        ((-e,-e,h),( e, e,h),( e,-e,h)),
        ((-e,-e,0),(-e, e,h),(-e,-e,h)),
        (( e,-e,0),( e, e,h),( e, e,0)),
        ((-e,-e,0),( e,-e,h),( e,-e,0)),
        ((-e, e,0),( e, e,h),(-e, e,h)),
    ]
    transformed = []
    for face in faces:
        points = [(origin[0] + x*c-y*s, origin[1] + x*s+y*c, origin[2]+z) for x,y,z in face]
        if any(abs(v) > 16384 for p in points for v in p):
            raise RuntimeError('Compiled crate hull coordinates exceed +/-16384')
        transformed.append(points)
    return transformed


def brush(pairs):
    lines = ['{']
    for face in crate_geometry(pairs):
        points = ' '.join('( ' + ' '.join(f'{v:.6f}' for v in p) + ' )' for p in face)
        # Existing generated material; explicit CONTENTS_SOLID=1, SURF_NODRAW=128.
        # Not playerclip-only: shots and monster traces must also hit the hull.
        lines.append(points + ' heathen/blockout 0 0 0 1 1 1 128 0')
    return ('\n'.join(lines) + '\n}\n').encode('ascii')


def bake(data):
    """Return (compiler input bytes, hull count); no opt-in => byte-identical."""
    if len(data) > MAX_BYTES:
        raise RuntimeError('Map exceeds 32 MiB hull preprocessing limit')
    if b'crate_collision' not in data:
        return data, 0
    patches, hulls, world_end = [], [], None
    for index, (pairs, end) in enumerate(entities(data)):
        if index >= 8192:
            raise RuntimeError('Too many map entities for hull preprocessing')
        props = {k:v for k,v,_,_ in pairs}
        if props.get(b'classname') == b'worldspawn':
            if world_end is not None or index != 0:
                raise RuntimeError('Expected exactly one first worldspawn')
            world_end = end
        if props.get(b'classname') != b'misc_heathen_crate':
            continue
        mode = props.get(b'crate_collision', b'0')
        if mode not in (b'0', b'1'):
            raise RuntimeError('crate_collision must be 0 (box) or 1 (compiled hull)')
        if mode == b'0':
            continue
        hulls.append(brush(pairs))
        flags = next((pair for pair in pairs if pair[0] == b'spawnflags'), None)
        if flags:
            patches.append((flags[2], flags[3], b'"1"'))
        else:
            patches.append((end, end, b'\n"spawnflags" "1"\n'))
    if not hulls:
        return data, 0
    if world_end is None:
        raise RuntimeError('Compiled hulls require first worldspawn')
    patches.append((world_end, world_end, b'\n// Heathen compiled prop hulls v2\n' + b''.join(hulls)))
    for start, end, value in sorted(patches, reverse=True):
        data = data[:start] + value + data[end:]
    return data, len(hulls)
