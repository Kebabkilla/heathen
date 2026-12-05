"""Read-only saved-chest diagnostic, including gzip, bounds and bad input."""
import gzip
from pathlib import Path
import struct
import tempfile
import unittest

import inspect_storage_save as inspector


def record(descriptor,values):
    data=bytearray()
    for kind,name in descriptor:
        value=values.get(name)
        if kind in ('L','SZ'):
            raw=value.encode() if value is not None else None
            data+=struct.pack('<i',len(raw) if raw is not None else -1)
            if raw is not None:data+=raw
        elif kind=='V':data+=struct.pack('<3f',*(value or (0,0,0)))
        elif kind=='F':data+=struct.pack('<f',value or 0)
        else:data+=struct.pack('<i',value or 0)
    return bytes(data)


def level(version=11,count=1):
    return (b'SAV1'+struct.pack('<i',version)+
            record(inspector.fields('levelfields'),{'mapname':'tpp_camp','framenum':123})+
            struct.pack('<i',24)+record(inspector.fields('entityfields'),
                {'classname':'misc_heathen_storage','count':count,'s.origin':(224,-1152,0)})+
            struct.pack('<i',-1))


class StorageSaveInspectorTests(unittest.TestCase):
    def test_plain_and_gzip_both_abis_exact_count_and_no_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'tpp_camp.sav'
            for version in (11,0x103):
                for compress in (False,True):
                    data=level(version,7);path.write_bytes(gzip.compress(data) if compress else data)
                    before=path.read_bytes();mtime=path.stat().st_mtime_ns
                    result=inspector.inspect_level(path)
                    self.assertEqual(result,{'map':'tpp_camp','frame':123,'compressed':compress,
                        'chests':[{'entity':24,'count':7,'origin':(224,-1152,0)}]})
                    self.assertEqual(path.read_bytes(),before);self.assertEqual(path.stat().st_mtime_ns,mtime)

    def test_bad_magic_version_truncation_and_extra_data_are_refused_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'tpp_camp.sav'
            for data in (b'bad!',level(10),level()[:60],level()+b'extra'):
                path.write_bytes(data)
                with self.assertRaises(RuntimeError):inspector.inspect_level(path)
                self.assertEqual(path.read_bytes(),data)


if __name__=='__main__':unittest.main()
