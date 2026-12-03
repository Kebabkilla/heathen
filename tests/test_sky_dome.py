"""Square cloud art -> palette-preserving dome, regeneration and runtime staging."""
import hashlib
import json
from pathlib import Path
import sys
import struct
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import import_sky_dome as dome
import stage_runtime
from test_import_texture import png


def artwork(size=128):
    # Deliberately non-periodic edges, five colors like the user's original art.
    colors=[bytes(c) for c in ((20,30,50),(40,60,80),(90,100,120),(150,160,170),(220,220,210))]
    rgb=b''.join(colors[(x//13+y//17)%5] for y in range(size) for x in range(size))
    return rgb,colors


class DomeTests(unittest.TestCase):
    def test_shared_edges_corners_source_colors_and_directional_projection(self):
        rgb,colors=artwork()
        faces=dome.project(128,128,rgb,128)
        shared={}
        for face,suffix in enumerate(dome.SUFFIXES):
            pixels=faces[suffix][18:]
            self.assertEqual(len(pixels),128*128*3)
            for y in range(128):
                for x in range(128):
                    color=pixels[(y*128+x)*3:(y*128+x+1)*3][::-1]
                    self.assertIn(color,colors)
                    if x in (0,127) or y in (0,127):
                        direction=dome.direction(face,x,y,128)
                        if direction in shared:self.assertEqual(shared[direction],color)
                        shared[direction]=color
        self.assertEqual(len(shared),12*126+8)
        self.assertGreater(len(set(faces.values())),3) # Not six repeats.
        self.assertEqual(faces['dn'][18:],colors[0][::-1]*(128*128))
        self.assertEqual(dome.sample(rgb,128,(0,0,1),colors[0]),rgb[(64*128+64)*3:(64*128+64+1)*3])
        self.assertEqual(dome.sample(rgb,128,(1,0,0),colors[0]),colors[0])
        for angle in range(100):
            self.assertEqual(dome.sample(rgb,128,(angle-50,10,-.01),colors[0]),colors[0])

    def test_smooth_export_has_no_ordered_dots_and_keeps_shared_edges(self):
        # A uniform cloud field isolates the horizon fade. At fixed elevation
        # all azimuths must have the same RGB, unlike the old Bayer stipple.
        width=128;rgb=bytes((200,210,220))*(width*width);base=bytes((40,60,80))
        import math
        for z in (.001,.05,.15,.3):
            values={dome.sample(rgb,width,(math.cos(a)*math.sqrt(1-z*z),math.sin(a)*math.sqrt(1-z*z),z),base,dome.SMOOTH)
                    for a in range(60)}
            self.assertEqual(len(values),1)
            color=values.pop()
            self.assertTrue(all(base[i]<=color[i]<=220 for i in range(3)))
        rgb,_=artwork();faces=dome.project(128,128,rgb,128,dome.SMOOTH);shared={}
        for face,suffix in enumerate(dome.SUFFIXES):
            for y in range(128):
                for x in range(128):
                    if x not in (0,127) and y not in (0,127):continue
                    direction=dome.direction(face,x,y,128)
                    pixel=faces[suffix][18+(y*128+x)*3:18+(y*128+x+1)*3]
                    if direction in shared:self.assertEqual(shared[direction],pixel)
                    shared[direction]=pixel
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'clouds.png'
            source.write_bytes(png(128,128,channels=3,pixels=rgb))
            receipt=dome.import_dome(source,'smooth_v2','Original fixture',128,root,smooth=True)
            self.assertEqual(receipt['mode'],dome.SMOOTH)
            self.assertEqual(dome.registered_domes(root/'mygame')[0][0],receipt)

    def test_import_registry_regenerates_no_overwrite_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'clouds.png'
            rgb,_=artwork();original=png(128,128,channels=3,pixels=rgb);source.write_bytes(original)
            receipt=dome.import_dome(source,'sky_fixture','Original fixture',128,root)
            registered=dome.registered_domes(root/'mygame')
            self.assertEqual(registered[0][0],receipt)
            self.assertEqual(len(registered[0][1]),7)
            self.assertFalse(any(name.endswith('.png') for name in registered[0][1]))
            self.assertEqual(source.read_bytes(),original)
            with self.assertRaisesRegex(RuntimeError,'exists'):
                dome.import_dome(source,'sky_fixture','fixture',128,root)
            face=root/'mygame/env/sky_fixturert.tga';data=bytearray(face.read_bytes());data[-1]^=1;face.write_bytes(data)
            # Altering both output and receipt cannot bypass source regeneration.
            receipt['faces']['rt']=hashlib.sha256(data).hexdigest()
            (face.parent/'sky_fixture.sky-dome.json').write_text(json.dumps(receipt))
            with self.assertRaisesRegex(RuntimeError,'regenerated'):
                dome.registered_domes(root/'mygame')

    def test_invalid_inputs_collisions_symlinks_and_failed_publish(self):
        rgb,_=artwork()
        for args in ((128,128,rgb,64),(128,256,rgb,128),(64,64,rgb,128),(2048,2048,rgb,128),(128,128,rgb,2048),(128,128,rgb[:-1],128)):
            with self.assertRaises(RuntimeError):dome.project(*args)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'clouds.png';source.write_bytes(png(128,128,channels=3,pixels=rgb))
            for name,note in (('../escape','a'),('CON','a'),('good',''),('good','x'*513)):
                with self.assertRaises(RuntimeError):dome.import_dome(source,name,note,128,root)
            env=root/'mygame/env';env.mkdir(parents=True)
            (env/'collision.sky-panorama.json').write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'exists'):dome.import_dome(source,'collision','a',128,root)
            (env/'linkedrt.tga').symlink_to(source)
            with self.assertRaisesRegex(RuntimeError,'exists'):dome.import_dome(source,'linked','a',128,root)
            link=root/'link.png';link.symlink_to(source)
            with self.assertRaises(RuntimeError):dome.import_dome(link,'source_link','a',128,root)
            original_open=Path.open
            def broken(path,*args,**kwargs):
                if path.name=='interruptedbk.tga':raise OSError('synthetic publish failure')
                return original_open(path,*args,**kwargs)
            with patch.object(Path,'open',broken),self.assertRaises(OSError):
                dome.import_dome(source,'interrupted','a',128,root)
            self.assertFalse(list(env.glob('interrupted*')))
            dome.import_dome(source,'valid','fixture',128,root)
            (env/'valid.sky-source.png').write_bytes(b'bad')
            with self.assertRaises(RuntimeError):dome.registered_domes(root/'mygame')

    def test_1024_source_roundtrip_keeps_source_and_fine_features(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'clouds1024.png'
            # A native one-pixel edge near the source center, not an enlarged
            # low-res fixture. Adjacent source texels remain distinguishable.
            size=1024
            row=bytes((30,60,90))*512+bytes((200,210,220))*512
            rgb=row*size
            original=png(size,size,channels=3,pixels=rgb)
            source.write_bytes(original)
            base=bytes((30,60,90))
            vector=lambda u: (2*(2*u-1)/(1+(2*u-1)**2),0,(1-(2*u-1)**2)/(1+(2*u-1)**2))
            self.assertEqual(dome.sample(rgb,size,vector(511/1023),base,dome.SMOOTH),base)
            self.assertEqual(dome.sample(rgb,size,vector(512/1023),base,dome.SMOOTH),bytes((200,210,220)))
            receipt=dome.import_dome(source,'native1024','Original native test art',128,root,smooth=True)
            self.assertEqual(receipt['source_dimensions'],[1024,1024])
            self.assertEqual(dome.registered_domes(root/'mygame')[0][0],receipt)
            self.assertEqual(source.read_bytes(),original)
            self.assertEqual((root/'mygame/env/native1024.sky-source.png').read_bytes(),original)
            with self.assertRaisesRegex(RuntimeError,'exists'):
                dome.import_dome(source,'native1024','No overwrite',128,root,smooth=True)

    def test_1024_faces_real_projection_headers_and_shared_edges(self):
        # Exercise the real large output path once, including bilinear/fade
        # math; use a smaller source to bound fixture storage, not a stub.
        rgb,_=artwork()
        faces=dome.project(128,128,rgb,1024,dome.SMOOTH)
        shared={}
        for face,suffix in enumerate(dome.SUFFIXES):
            data=faces[suffix]
            self.assertEqual(len(data),18+1024*1024*3)
            self.assertEqual(struct.unpack_from('<HH',data,12),(1024,1024))
            for x,y in ((0,i) for i in range(1024)):
                direction=dome.direction(face,x,y,1024)
                pixel=data[18+(y*1024+x)*3:18+(y*1024+x+1)*3]
                if direction in shared:self.assertEqual(shared[direction],pixel)
                shared[direction]=pixel
            for x,y in ((1023,i) for i in range(1024)):
                direction=dome.direction(face,x,y,1024)
                pixel=data[18+(y*1024+x)*3:18+(y*1024+x+1)*3]
                if direction in shared:self.assertEqual(shared[direction],pixel)
                shared[direction]=pixel
            for y in (0,1023):
                for x in range(1,1023):
                    direction=dome.direction(face,x,y,1024)
                    pixel=data[18+(y*1024+x)*3:18+(y*1024+x+1)*3]
                    if direction in shared:self.assertEqual(shared[direction],pixel)
                    shared[direction]=pixel
        self.assertEqual(len(shared),12*1022+8)
        self.assertIn(1024,dome.DOME_SIZES)
        # Reuse the actual large projection above for publication/registry
        # checks rather than repeating its costly pixel loop twice more.
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'clouds.png'
            source.write_bytes(png(128,128,channels=3,pixels=rgb))
            with patch.object(dome,'project',return_value=faces) as project:
                receipt=dome.import_dome(source,'large_faces','Original test art',1024,root,smooth=True)
                registered=dome.registered_domes(root/'mygame')
                self.assertEqual(project.call_count,2)
                self.assertEqual(project.call_args.args[3],1024)
            self.assertEqual(receipt['face_size'],1024)
            self.assertEqual(registered[0][0],receipt)
            for suffix in dome.SUFFIXES:
                self.assertEqual(registered[0][1]['large_faces'+suffix+'.tga'],faces[suffix])

    def test_staging_only_registered_outputs_and_sunny_stormy_configs(self):
        from test_runtime_tools import StagingTests
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root;source=root/'clouds.png';rgb,_=artwork()
            source.write_bytes(png(128,128,channels=3,pixels=rgb))
            for variant in ('sunny','stormy'):
                dome.import_dome(source,'heathen_'+variant+'_v1','Original fixture',128,root)
            (root/'mygame/env/unregistered.tga').write_bytes(b'not registered')
            staged=stage_runtime.stage_runtime(root,'build-runtime-dome')
            manifest=json.loads((staged/'manifest.json').read_text())
            self.assertEqual(len(manifest['dome_skies']),2)
            self.assertFalse(list(staged.rglob('*.sky-source.png')))
            self.assertFalse((staged/'mygame/env/unregistered.tga').exists())
            for receipt,files in dome.registered_domes(root/'mygame'):
                for name,data in files.items():self.assertEqual((staged/'mygame/env'/name).read_bytes(),data)
            sunny=(staged/'mygame/heathen-sky-sunny.cfg').read_text()
            self.assertIn('sky heathen_sunny_v1 0',sunny)
            self.assertNotIn('heathen-sky-sunny.cfg',(staged/'mygame/heathen-test.cfg').read_text())
            (root/'mygame/env/heathen_sunny_v1ft.tga').write_bytes(b'bad')
            with self.assertRaises(RuntimeError):stage_runtime.stage_runtime(root,'build-runtime-bad-dome')
            self.assertFalse((root/'build-runtime-bad-dome').exists())
        finally:fixture.doCleanups()


if __name__=='__main__':unittest.main()
