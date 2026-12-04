"""Read-only checks for the exterior slice's existing local art (stdlib, GPL-2.0+).

Does not import, copy, recolor, upload or rewrite any source/runtime file. This
checks loose-file presence and headers, not live renderer appearance/provenance.
"""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
SKY = 'heathen_sunny_v2'
SUFFIXES = ('rt', 'bk', 'lf', 'ft', 'up', 'dn')


def required_assets(root, runtime):
    root, runtime = Path(root), Path(runtime)
    paths = [root/'mygame/textures/imported/dirt_2.wal',
             root/'mygame/textures/imported/dirt_2.tga',
             runtime/'mygame/textures/imported/dirt_2.wal',
             runtime/'mygame/textures/imported/dirt_2.tga',
             runtime/'mygame/models/heathen_crate/model.md2',
             runtime/'mygame/models/heathen_crate/skin.tga']
    paths.extend(runtime/'mygame/env'/(SKY+suffix+'.tga') for suffix in SUFFIXES)
    paths.extend(runtime/'mygame/textures/heathen'/(material+'.wal')
                 for material in ('rock', 'stone', 'wood'))
    return paths


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            digest.update(block)
    return digest.digest()


def check_assets(root=ROOT, runtime_name='build-runtime-sky-fix-v2'):
    root = Path(root).resolve()
    if not re.fullmatch(r'build-runtime(?:-[A-Za-z0-9_-]+)?', runtime_name):
        raise RuntimeError('Runtime name must be build-runtime or build-runtime-<letters/digits/dashes>')
    runtime = root/runtime_name
    if not runtime.is_dir():
        raise RuntimeError('Runtime folder not found; nothing changed: '+runtime_name)
    problems = []
    paths = required_assets(root, runtime)
    for path in paths:
        label = path.relative_to(root).as_posix()
        if not path.is_file():
            problems.append('Missing '+label)
            continue
        with path.open('rb') as stream:
            header = stream.read(100)
        if path.suffix == '.tga':
            if len(header)<18:
                problems.append('Truncated TGA '+label)
                continue
            width,height,bits = struct.unpack_from('<HHB',header,12)
            if (header[1] or header[2] not in (2,10) or bits not in (24,32)
                    or not 1<=width<=4096 or not 1<=height<=4096):
                problems.append('Expected true-color TGA '+label)
            elif path.name=='dirt_2.tga' and (width,height)!=(64,64):
                problems.append('Expected accepted native 64x64 dirt_2: '+label)
            elif header[2]==2 and path.stat().st_size<18+header[0]+width*height*(bits//8):
                problems.append('Truncated TGA pixels '+label)
        elif path.suffix == '.wal':
            if len(header)<100:
                problems.append('Truncated WAL '+label)
                continue
            width,height = struct.unpack_from('<II',header,32)
            if not 1<=width<=4096 or not 1<=height<=4096:
                problems.append('Invalid WAL dimensions '+label)
            elif path.name=='dirt_2.wal' and (width,height)!=(64,64):
                problems.append('Expected accepted native 64x64 dirt_2: '+label)
        elif len(header)<68 or header[:8]!=b'IDP2'+struct.pack('<I',8):
            problems.append('Expected MD2 version 8 header '+label)
    if not problems:
        source = root/'mygame/textures/imported/dirt_2.tga'
        staged = runtime/'mygame/textures/imported/dirt_2.tga'
        if file_digest(source)!=file_digest(staged):
            problems.append('Runtime dirt_2.tga differs from the current source export; no copy/reimport performed')
    if problems:
        raise RuntimeError('Exterior assets not ready; nothing changed:\n- '+'\n- '.join(problems))
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--runtime',default='build-runtime-sky-fix-v2')
    args = parser.parse_args()
    try:
        paths = check_assets(args.root,args.runtime)
    except (OSError,RuntimeError) as error:
        print('ERROR:',error,file=sys.stderr)
        return 1
    print('READY:',len(paths),'existing loose assets checked; no files changed.')
    print('Uses imported/dirt_2 at native 64x64, the existing sunny-v2 sky and original crate.')
    print('Header/presence check only; no live visual, receipt/provenance or packet-loss claim.')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
