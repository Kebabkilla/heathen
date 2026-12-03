"""Local test-only pose/short clip JSON + PNG -> validated MD3/TGA bundle.

GPL-2.0-or-later; stdlib only. No runtime rig/player replacement or downloads.
Keep third-party sources and the generated bundle outside Git/AI uploads.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import tempfile

from import_texture import decode_png
from static_model import encode_tga, number_vector, read_bounded

SLOT = 'models/heathen_character_preview'
SKIN = SLOT + '/skin.tga'
MAX_JSON = 32 * 1024 * 1024
MAX_POSE_JSON = 4 * 1024 * 1024
MAX_CLIP_FRAMES = 48
MAX_PNG = 32 * 1024 * 1024
FILES = {'pose.json', 'skin.png', 'model.md3', 'skin.tga'}


def plain_path(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise RuntimeError('Preview paths must not contain symlinks')
    return path


def encode_md3(pose, *, normalized=True):
    if (not isinstance(pose, dict) or type(pose.get('schema')) is not int or pose['schema'] != 1
            or pose.get('purpose') != 'local-character-pose-preview' or pose.get('test_only') is not True):
        raise RuntimeError('Expected local test-only character pose schema 1')
    triangles = pose.get('triangles')
    if not isinstance(triangles, list) or not 1 <= len(triangles) <= 2048:
        raise RuntimeError('Expected 1-2048 triangles')
    vertices, lookup, indices = [], {}, []
    for triangle in triangles:
        if not isinstance(triangle, list) or len(triangle) != 3:
            raise RuntimeError('Expected three corners per triangle')
        packed_triangle = []
        for corner in triangle:
            if not isinstance(corner, dict):
                raise RuntimeError('Expected position/normal/UV corner')
            p = number_vector(corner.get('position'), 3, 128)
            n = number_vector(corner.get('normal'), 3, 1.001)
            uv = number_vector(corner.get('uv'), 2, 1)
            if min(uv) < 0 or abs(sum(v*v for v in n)-1) > .01:
                raise RuntimeError('Expected 0..1 UVs and unit normals')
            q = tuple(round(v*64) for v in p)
            packed_triangle.append(q)
            # Engine norm[0] is polar angle, norm[1] is azimuth; period 255.
            normal = (round(math.acos(max(-1, min(1, n[2])))*255/(2*math.pi)),
                      round((math.atan2(n[1], n[0]) % (2*math.pi))*255/(2*math.pi)))
            key = (q, normal, tuple(uv))
            if key not in lookup:
                lookup[key] = len(vertices)
                vertices.append(key)
            indices.append(lookup[key])
        a, b, c = packed_triangle
        ab, ac = [[v[i]-a[i] for i in range(3)] for v in (b, c)]
        if (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]) == (0, 0, 0):
            raise RuntimeError('Degenerate triangle at MD3 precision; do not silently drop geometry')
    if len(vertices) > 4096:
        raise RuntimeError('Pilot exceeds 4096 UV/normal-split vertices')
    lo = [min(v[0][i]/64 for v in vertices) for i in range(3)]
    hi = [max(v[0][i]/64 for v in vertices) for i in range(3)]
    if ((normalized and (abs(lo[2]+24) > .04 or abs(hi[2]-32) > .04))
            or any(hi[i]-lo[i] < .05 for i in range(3))):
        raise RuntimeError('Expected normalized 56-unit pose, feet -24, top +32 and nonzero thickness')
    # Blender CCW to engine clockwise. Keep each corner's UV/normal association.
    indexes = b''.join(struct.pack('<3I', *indices[i:i+3][::-1]) for i in range(0, len(indices), 3))
    skins = struct.pack('<64sI', SKIN.encode('ascii'), 0)
    coords = b''.join(struct.pack('<2f', uv[0], 1-uv[1]) for _, _, uv in vertices)
    packed = b''.join(struct.pack('<3h2B', *q, *n) for q, n, _ in vertices)
    offsets = [108, 108+len(indexes), 108+len(indexes)+len(skins)]
    offsets += [offsets[-1]+len(coords)]
    offsets += [offsets[-1]+len(packed)]
    surface = struct.pack('<4s64s10I', b'IDP3', b'local_pose', 0, 1, 1, len(vertices),
                          len(triangles), *offsets) + indexes + skins + coords + packed
    radius = math.sqrt(sum(max(abs(lo[i]), abs(hi[i]))**2 for i in range(3)))
    frame = struct.pack('<10f16s', *lo, *hi, 0, 0, 0, radius, b'local_pose')
    header = struct.pack('<4sI64s9I', b'IDP3', 15, b'local_character_preview',
                         0, 1, 0, 1, 0, 108, 164, 164, 164+len(surface))
    return header + frame + surface


def encode_md3_clip(clip):
    if (not isinstance(clip, dict) or type(clip.get('schema')) is not int or clip['schema'] != 2
            or clip.get('purpose') != 'local-character-clip-preview' or clip.get('test_only') is not True
            or type(clip.get('fps')) is not int or clip['fps'] != 24):
        raise RuntimeError('Expected local test-only 24 FPS clip schema 2')
    frames = clip.get('frames')
    if not isinstance(frames, list) or not 2 <= len(frames) <= MAX_CLIP_FRAMES:
        raise RuntimeError('Expected 2-48 clip frames')
    frame_headers, samples, reference_uv = [], [], None
    for index, triangles in enumerate(frames):
        # Reuse the established finite/bounds/normal/UV/quantization checks.
        # Only the reference frame must span -24..32; never rescale later poses.
        encoded = encode_md3({'schema': 1, 'purpose': 'local-character-pose-preview',
                              'test_only': True, 'triangles': triangles}, normalized=(index == 0))
        uv = [tuple(c['uv']) for t in triangles for c in t]
        if reference_uv is None:
            reference_uv = uv
        elif uv != reference_uv:
            raise RuntimeError('Clip UVs/corner counts must remain identical across frames')
        surface = struct.unpack_from('<4s64s10I', encoded, 164)
        count = surface[6] * 3
        ids = struct.unpack_from('<' + 'I'*count, encoded, 164+surface[7])
        # Undo the static encoder's triangle winding to obtain stable source
        # corner correspondence. Do not deduplicate independently per frame.
        order = [v for i in range(0, count, 3) for v in ids[i:i+3][::-1]]
        samples.append([encoded[164+surface[10]+v*8:164+surface[10]+(v+1)*8] for v in order])
        frame_headers.append(encoded[108:164])
    if all(all(p[:6] == q[:6] for p,q in zip(sample, samples[0])) for sample in samples[1:]):
        raise RuntimeError('Clip has no vertex motion at MD3 precision; check the rig keyframes')
    vertices, lookup, indices = [], {}, []
    for corner, uv in enumerate(reference_uv):
        key = (uv, tuple(sample[corner] for sample in samples))
        if key not in lookup:
            lookup[key] = len(vertices)
            vertices.append(key)
        indices.append(lookup[key])
    if len(vertices) > 4096:
        raise RuntimeError('Clip exceeds 4096 split vertices across all frames')
    indexes = b''.join(struct.pack('<3I', *indices[i:i+3][::-1]) for i in range(0, len(indices), 3))
    skins = struct.pack('<64sI', SKIN.encode('ascii'), 0)
    coords = b''.join(struct.pack('<2f', uv[0], 1-uv[1]) for uv, _ in vertices)
    packed = b''.join(samples_by_vertex[frame] for frame in range(len(frames))
                      for _, samples_by_vertex in vertices)
    offsets = [108, 108+len(indexes), 108+len(indexes)+len(skins)]
    offsets += [offsets[-1]+len(coords)]
    offsets += [offsets[-1]+len(packed)]
    surface = struct.pack('<4s64s10I', b'IDP3', b'local_clip', 0, len(frames), 1, len(vertices),
                          len(indices)//3, *offsets) + indexes + skins + coords + packed
    start = 108+56*len(frames)
    header = struct.pack('<4sI64s9I', b'IDP3', 15, b'local_character_clip',
                         0, len(frames), 0, 1, 0, 108, start, start, start+len(surface))
    return header + b''.join(frame_headers) + surface


def convert(pose_bytes, png):
    pose = json.loads(pose_bytes)
    width, height, rgb = decode_png(png)
    if width != height or width not in (128, 256):
        raise RuntimeError('Expected opaque 128x128 or 256x256 PNG')
    if isinstance(pose, dict) and pose.get('schema') == 2:
        model = encode_md3_clip(pose)
    else:
        if len(pose_bytes) > MAX_POSE_JSON:
            raise RuntimeError('Static pose JSON exceeds 4 MiB')
        model = encode_md3(pose)
    return {'model.md3': model, 'skin.tga': encode_tga(width, height, rgb)}


def provenance(author, license_text, source):
    if not all(isinstance(s, str) and 1 <= len(s.strip()) <= 2000 for s in (author, license_text, source)):
        raise RuntimeError('Supply author, retained license description and source URL/note (1-2000 characters each)')
    return {'schema': 1, 'test_only': True, 'author': author, 'license': license_text, 'source': source}


def create_bundle(pose_path, png_path, destination, author, license_text, source):
    receipt = provenance(author, license_text, source)
    pose_path, png_path, destination = map(plain_path, (pose_path, png_path, destination))
    if destination.exists():
        raise RuntimeError('Preview destination exists; choose a new external folder')
    inputs = {'pose.json': read_bounded(pose_path, MAX_JSON), 'skin.png': read_bounded(png_path, MAX_PNG)}
    files = {**inputs, **convert(inputs['pose.json'], inputs['skin.png'])}
    receipt['files'] = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='character-preview-', dir=destination.parent) as directory:
        payload = Path(directory) / 'payload'
        payload.mkdir()
        for name, data in files.items():
            (payload/name).write_bytes(data)
        (payload/'receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        if destination.exists() or destination.is_symlink():
            raise RuntimeError('Preview destination appeared; nothing overwritten')
        payload.rename(destination)
    return destination


def load_preview(directory):
    path = plain_path(directory)
    if not path.is_dir() or {p.name for p in path.iterdir()} != FILES | {'receipt.json'}:
        raise RuntimeError('Expected complete isolated character preview bundle')
    if any(p.is_symlink() or not p.is_file() for p in path.iterdir()):
        raise RuntimeError('Preview files must be regular files, not symlinks')
    receipt = json.loads(read_bounded(path/'receipt.json', 32768))
    if not isinstance(receipt, dict):
        raise RuntimeError('Invalid character preview receipt')
    expected = provenance(receipt.get('author'), receipt.get('license'), receipt.get('source'))
    if any(receipt.get(k) != v or type(receipt.get(k)) is not type(v) for k, v in expected.items()):
        raise RuntimeError('Invalid test-only preview receipt')
    files = {name: read_bounded(path/name, MAX_PNG if name == 'skin.png' else MAX_JSON) for name in FILES}
    if receipt.get('files') != {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}:
        raise RuntimeError('Character preview receipt/hash mismatch')
    outputs = convert(files['pose.json'], files['skin.png'])
    if any(outputs[name] != files[name] for name in outputs):
        raise RuntimeError('Character preview does not match regenerated sources')
    return receipt, outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pose')
    parser.add_argument('png')
    parser.add_argument('--output', required=True)
    parser.add_argument('--author', required=True)
    parser.add_argument('--license', required=True)
    parser.add_argument('--source', required=True)
    args = parser.parse_args()
    try:
        path = create_bundle(args.pose, args.png, args.output, args.author, args.license, args.source)
    except (OSError, RuntimeError, ValueError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    print('LOCAL TEST-ONLY CHARACTER BUNDLE:', path)
    print('Not registered for default staging, not final-game art.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
