"""Read stored chest counts directly from a named local save. Never writes files.

Supports current 11 / 0x103 level saves, plain or gzip. Does not load a map,
modify a save, guess lost item counts or expose client/userinfo records.
"""
import argparse
import gzip
import io
from pathlib import Path
import re
import struct
import sys
import zlib

from build_test_map import validate_map_name
from install_map import plain_path

ROOT=Path(__file__).resolve().parents[1]
LIMIT=32*1024*1024


def fields(name):
    """Read the actual stable level/entity codec descriptors, never eval C."""
    source=(ROOT/'src/game/g_save.c').read_text()
    block=source.split('static const save_field_t '+name+'[] = {',1)[1].split('};',1)[0]
    result=[]
    for line in block.splitlines():
        line=line.strip()
        if not line or line.startswith(('#','//','{0}')):continue
        match=re.fullmatch(r'(I|F|V|L|SZ|E|P|T|O)\(([^)]+)\),',line)
        if not match:raise RuntimeError('Unsupported save codec descriptor: '+line)
        kind,args=match.groups();result.append((kind,args.split(',')[0].strip()))
    return result


class Reader:
    def __init__(self,data):self.stream=io.BytesIO(data)
    def read(self,size):
        data=self.stream.read(size)
        if len(data)!=size:raise RuntimeError('Truncated saved level; nothing changed')
        return data
    def integer(self):return struct.unpack('<i',self.read(4))[0]
    def record(self,descriptor):
        result={}
        for kind,name in descriptor:
            if kind in ('L','SZ'):
                size=self.integer()
                if size==-1:result[name]=None;continue
                if not 0<=size<65536:raise RuntimeError('Invalid saved string length')
                result[name]=self.read(size).decode('utf-8',errors='replace')
            elif kind=='V':result[name]=struct.unpack('<3f',self.read(12))
            elif kind=='F':result[name]=struct.unpack('<f',self.read(4))[0]
            else:result[name]=self.integer()
        return result


def inspect_level(path):
    path=Path(path)
    if not path.is_file():raise RuntimeError('Saved level not found: '+str(path))
    with path.open('rb') as stream:
        if path.stat().st_size>LIMIT:raise RuntimeError('Saved level exceeds diagnostic size limit')
        compressed=stream.read(2)==b'\x1f\x8b';stream.seek(0)
        if compressed:
            with gzip.GzipFile(fileobj=stream) as decoded:data=decoded.read(LIMIT+1)
        else:data=stream.read(LIMIT+1)
    if len(data)>LIMIT:raise RuntimeError('Decoded saved level exceeds diagnostic size limit')
    reader=Reader(data)
    if reader.read(4)!=b'SAV1':raise RuntimeError('Not a supported game-DLL level save')
    version=reader.integer()
    if version not in (11,0x103):raise RuntimeError('Expected current level schema 11 / 0x103; got '+str(version))
    level=reader.record(fields('levelfields'));descriptor=fields('entityfields');chests=[];seen=set()
    while True:
        number=reader.integer()
        if number==-1:break
        if not 0<=number<65536 or number in seen:raise RuntimeError('Invalid/duplicate saved entity number')
        seen.add(number);entity=reader.record(descriptor)
        if entity['classname']=='misc_heathen_storage':
            chests.append({'entity':number,'count':entity['count'],'origin':entity['s.origin']})
    if reader.stream.read(1):raise RuntimeError('Unexpected trailing level data')
    return {'map':level['mapname'],'frame':level['framenum'],'chests':chests,'compressed':compressed}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',default='build-runtime-sky-fix-v2')
    parser.add_argument('--slot',required=True,help='Existing named save directory (no paths)')
    parser.add_argument('--map',dest='map_name',default='tpp_camp')
    args=parser.parse_args()
    try:
        validate_map_name(args.map_name)
        if not re.fullmatch(r'build-runtime(?:-[A-Za-z0-9_-]+)?',args.runtime):raise RuntimeError('Invalid runtime basename')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',args.slot):raise RuntimeError('Invalid save slot basename')
        path=plain_path(ROOT,ROOT/args.runtime/'mygame/save'/args.slot/(args.map_name+'.sav'))
        report=inspect_level(path)
        print('READ ONLY - named save:',args.slot)
        print('Saved map:',repr(report['map']),'| frame:',report['frame'])
        print('Camp chests:',len(report['chests']))
        for chest in report['chests']:
            print('Entity',chest['entity'],'| stored draughts:',chest['count'],'| origin:',chest['origin'])
        print('No files changed. These are saved counts, not the currently running world.')
    except (OSError,RuntimeError,EOFError,ValueError,zlib.error) as error:
        print('ERROR:',error,file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
