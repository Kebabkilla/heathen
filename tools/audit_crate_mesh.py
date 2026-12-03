"""Read-only static crate JSON audit; standalone stdlib, GPL-2.0-or-later.

Print field ranges and first invalid corners, not the complete mesh. No writes,
imports, relabeling, UV correction, art uploads or network access.
"""
import argparse
import json
import math
from pathlib import Path
import sys


def audit(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file():
        raise RuntimeError('Expected a regular mesh JSON file')
    with path.open('rb') as stream:data=stream.read(2*1024*1024+1)
    if len(data)>2*1024*1024:raise RuntimeError('Mesh JSON exceeds 2 MiB')
    mesh=json.loads(data)
    if not isinstance(mesh,dict) or not isinstance(mesh.get('triangles'),list):
        raise RuntimeError('Expected a triangles list')
    triangles=mesh['triangles']
    if not 1 <= len(triangles) <= 512:raise RuntimeError('Expected 1-512 triangles')
    ranges={k:[] for k in ('position','normal','uv')}
    issues=[]
    for ti,tri in enumerate(triangles):
        if not isinstance(tri,list) or len(tri)!=3:
            issues.append('triangle %d: expected three corners'%ti);continue
        for ci,corner in enumerate(tri):
            prefix='triangle %d corner %d '%(ti,ci)
            if not isinstance(corner,dict):issues.append(prefix+'expected corner object');continue
            for key,count,limit in (('position',3,128),('normal',3,1.001),('uv',2,8)):
                value=corner.get(key)
                if (not isinstance(value,list) or len(value)!=count
                        or any(type(x) not in (int,float) or not math.isfinite(x) for x in value)):
                    issues.append(prefix+key+': malformed/nonfinite vector');continue
                ranges[key].append(value)
                if any(abs(x)>limit for x in value):
                    issues.append(prefix+key+' outside importer range: '+repr(value))
                if key=='normal' and abs(sum(x*x for x in value)-1)>.01:
                    issues.append(prefix+'normal is not unit length: '+repr(value))
    summary={k:[[min(v[i] for v in rows),max(v[i] for v in rows)] for i in range(len(rows[0]))]
             if rows else [] for k,rows in ranges.items()}
    return {'triangles':len(triangles),'ranges':summary,'issues':issues,'repeated_uv_corners':sum(any(v<0 or v>1 for v in uv) for uv in ranges['uv'])}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mesh',type=Path)
    args=parser.parse_args()
    try:result=audit(args.mesh)
    except (OSError,ValueError,RuntimeError) as error:
        print('AUDIT ERROR:',error,file=sys.stderr);return 1
    print('READ-ONLY CRATE AUDIT - no files changed')
    print('Triangles:',result['triangles'])
    for key,value in result['ranges'].items():print(key+' per-axis min/max:',value)
    for issue in result['issues'][:8]:print('CHECK:',issue)
    print('Repeated-UV corners (supported within +/-8):',result['repeated_uv_corners'])
    print('Invalid field reports:',len(result['issues']))
    print('Field-range audit only; import also checks bounds, degeneracy, UV atlas and texture.')
    return 0


if __name__=='__main__':sys.exit(main())
