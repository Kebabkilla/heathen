"""Optional full native engine/game save test, including restart and noreload.

Requires explicitly selected local verification builds; never runs a user runtime.
"""
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from test_prop_hulls import hulls
from generate_blockout import generate_assets
from inspect_storage_save import inspect_level

ROOT=Path(__file__).resolve().parents[1]
READY=all(os.environ.get(key) for key in ('HEATHEN_SAVE_ENGINE','HEATHEN_SAVE_GAME','HEATHEN_QBSP'))


class EngineProcess:
    def __init__(self,command,env):
        self.process=subprocess.Popen(command,env=env,stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        self.selector=selectors.DefaultSelector();self.selector.register(self.process.stdout,selectors.EVENT_READ)
        self.log=bytearray()

    def wait(self,text,timeout=15):
        start=len(self.log);end=time.monotonic()+timeout
        while time.monotonic()<end:
            if text.encode() in self.log[start:]:return
            for key,_ in self.selector.select(.1):
                data=os.read(key.fileobj.fileno(),65536)
                self.log.extend(data)
                if not data:raise AssertionError('Engine exited waiting for '+text+'\n'+self.log.decode(errors='replace'))
        raise AssertionError('Timed out waiting for '+text+'\n'+self.log.decode(errors='replace'))

    def send(self,command):
        self.process.stdin.write((command+'\n').encode());self.process.stdin.flush()

    def close(self):
        if self.process.poll() is None:
            self.send('quit')
        try:tail=self.process.communicate(timeout=5)[0]
        except subprocess.TimeoutExpired:
            self.process.kill();tail=self.process.communicate()[0]
        self.log.extend(tail);self.selector.close()


@unittest.skipUnless(READY and shutil.which('cc') and sys.platform.startswith('linux'),
                     'Optional Linux native engine/game + real QBSP integration')
class EngineStorageSaveTests(unittest.TestCase):
    def test_real_engine_save_restore_with_noreload_restart_and_missing_world_refusal(self):
        with tempfile.TemporaryDirectory(prefix='heathen real save ') as directory:
            root=Path(directory);game=root/'mygame';generate_assets(game)
            path=root/'tpp_camp.map';path.write_bytes(hulls.bake((ROOT/'mygame/maps/tpp_camp.map').read_bytes())[0])
            result=subprocess.run([os.environ['HEATHEN_QBSP'],'-q2bsp','-leaktest','-nodefaultpaths',
                                   '-path',str(game),str(path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            (game/'maps').mkdir();shutil.copy2(path.with_suffix('.bsp'),game/'maps/tpp_camp.bsp')
            source=(ROOT/'tests/engine_storage_fixture.c').read_text().replace('../src/game/g_local.h',str(ROOT/'src/game/g_local.h'))
            (root/'fixture.c').write_text(source);fixture=game/'gamex86_64.so'
            result=subprocess.run(['cc','-shared','-fPIC','-std=c11','-fms-extensions',
                                   '-DUSE_PROTOCOL_EXTENSIONS=1','-DUSE_'+sys.byteorder.upper()+'_ENDIAN=1',
                                   '-I',str(ROOT/'inc'),str(root/'fixture.c'),'-ldl','-o',str(fixture)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            env=dict(os.environ,HEATHEN_TEST_GAME=str(Path(os.environ['HEATHEN_SAVE_GAME']).resolve()))
            base=[str(Path(os.environ['HEATHEN_SAVE_ENGINE']).resolve()),
                  '+set','basedir',str(root),'+set','libdir',str(root),'+set','homedir','',
                  '+set','sys_forcegamelib',str(fixture),'+set','game','mygame','+set','fs_autoexec','0',
                  '+set','net_enable_ipv6','0','+set','net_port','0','+set','maxclients','4',
                  '+set','deathmatch','0','+set','g_protocol_extensions','1','+set','coop','1','+set','g_lootbags','1']
            engine=EngineProcess(base+['+map','tpp_camp'],env)
            try:
                engine.wait('STORAGE_TEST fresh spawn chest=0 carry=0')
                engine.send('sv storage_fixture_deposit');engine.wait('STORAGE_TEST transfer chest=1 carry=1')
                engine.send('save regression');engine.wait('Game saved.')
                for flag in (0,1):
                    engine.send('sv storage_fixture_take');engine.wait('STORAGE_TEST transfer chest=0 carry=2')
                    engine.send('set sv_noreload '+str(flag));engine.send('load regression')
                    engine.wait('STORAGE_TEST ReadLevel chest=1 carry=1')
            finally:engine.close()
            original={p.name:p.read_bytes() for p in (game/'save/regression').iterdir() if p.is_file()}
            self.assertEqual([c['count'] for c in inspect_level(game/'save/regression/tpp_camp.sav')['chests']],[1])
            # Restart the engine entirely and explicitly load without a new map command.
            engine=EngineProcess(base+['+set','sv_noreload','1','+load','regression'],env)
            try:
                engine.wait('STORAGE_TEST ReadLevel chest=1 carry=1')
                broken=game/'save/broken';shutil.copytree(game/'save/regression',broken)
                (broken/'tpp_camp.sv2').unlink()
                engine.send('load broken');engine.wait("Couldn't restore saved level")
            finally:engine.close()
            self.assertEqual({p.name:p.read_bytes() for p in (game/'save/regression').iterdir() if p.is_file()},original)


if __name__=='__main__':unittest.main()
