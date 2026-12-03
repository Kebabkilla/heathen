"""Original static crate exchange -> local MD2/TGA registry. GPL-2.0-or-later.

No downloads, source edits or overwrites. One 32-unit solid-cube slot, one PNG.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from import_texture import decode_png, MAX_PNG_BYTES
from static_model import encode_md2, encode_tga, read_bounded, validate_mesh, MAX_JSON

ROOT = Path(__file__).resolve().parents[1]
SLOT = 'models/heathen_crate'
IMPORTED = 'models/imported/crate_v1'
FILES = {'mesh.json', 'skin.png', 'model.md2', 'skin.tga'}


def plain(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise RuntimeError('Crate paths must not contain symlinks')
    return path


def convert(mesh_data, png_data):
    mesh = json.loads(mesh_data)
    if not isinstance(mesh, dict) or mesh.get('purpose') != 'heathen-static-crate':
        raise RuntimeError('Expected Heathen static crate exchange')
    triangles = validate_mesh(mesh, repeat_uv=True)
    repeating = any(v < 0 or v > 1 for tri in triangles for corner in tri for v in corner['uv'])
    points = [c['position'] for tri in triangles for c in tri]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    if any(abs(a-b) > .001 for a,b in zip(lo+hi,[-16,-16,0,16,16,32])):
        raise RuntimeError('Crate must fit fixed bounds -16 -16 0 to 16 16 32; use the crate exporter')
    width,height,rgb = decode_png(png_data)
    return {'model.md2': encode_md2(mesh,width,height,skin_path=SLOT+'/skin.tga',atlas_sizes=(64,128,256,512,1024),repeat_uv=repeating),
            'skin.tga': encode_tga(width,height,rgb)}


def import_crate(mesh_path, skin_path, author, license_text, game=None):
    if not all(isinstance(v,str) and 1 <= len(v.strip()) <= 2000 for v in (author,license_text)):
        raise RuntimeError('Supply author and actual texture/mesh provenance (1-2000 characters each)')
    game = plain(game if game is not None else ROOT/'mygame')
    destination = plain(game/IMPORTED)
    if destination.exists():
        raise RuntimeError('Crate import already exists; back up its whole folder externally before reimporting')
    source = {'mesh.json': read_bounded(plain(mesh_path),MAX_JSON),
              'skin.png': read_bounded(plain(skin_path),MAX_PNG_BYTES)}
    files = {**source, **convert(source['mesh.json'],source['skin.png'])}
    receipt = {'schema':1,'purpose':'heathen-static-crate','author':author.strip(),
               'license':license_text.strip(),
               'files':{n:hashlib.sha256(d).hexdigest() for n,d in files.items()}}
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='crate-import-',dir=destination.parent) as temporary:
        payload = Path(temporary)/'payload';payload.mkdir()
        for name,data in files.items():(payload/name).write_bytes(data)
        (payload/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        payload.rename(destination)
    return destination


def registered_crate(game):
    directory = plain(Path(game)/IMPORTED)
    if not directory.exists():return None
    if ({p.name for p in directory.iterdir()} != FILES|{'receipt.json'}
            or any(p.is_symlink() or not p.is_file() for p in directory.iterdir())):
        raise RuntimeError('Incomplete or unexpected crate registry files')
    receipt = json.loads(read_bounded(directory/'receipt.json',32768))
    files = {n:read_bounded(directory/n,MAX_PNG_BYTES if n in ('skin.png','skin.tga') else MAX_JSON) for n in FILES}
    if (not isinstance(receipt,dict) or receipt.get('schema') != 1
            or receipt.get('purpose') != 'heathen-static-crate'
            or not all(isinstance(receipt.get(k),str) and 1 <= len(receipt[k].strip()) <= 2000 for k in ('author','license'))
            or receipt.get('files') != {n:hashlib.sha256(d).hexdigest() for n,d in files.items()}):
        raise RuntimeError('Crate provenance/hash receipt mismatch')
    outputs = convert(files['mesh.json'],files['skin.png'])
    if any(files[n] != d for n,d in outputs.items()):
        raise RuntimeError('Crate outputs differ from validated sources')
    return receipt,outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mesh',type=Path)
    parser.add_argument('skin',type=Path)
    parser.add_argument('--author',required=True)
    parser.add_argument('--license',dest='license_text',required=True)
    args = parser.parse_args()
    try:
        destination = import_crate(args.mesh,args.skin,args.author,args.license_text)
    except (OSError,ValueError,RuntimeError) as error:
        print('ERROR:',error,file=sys.stderr)
        return 1
    print('CRATE REGISTERED:',destination)
    print('Model/skin ready; source mesh and PNG retained locally, not staged.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
