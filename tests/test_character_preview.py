"""Synthetic local character pipeline fixtures; no third-party art or Blender required."""
import copy
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import character_preview as preview
from test_import_texture import png


def pose():
    points = [[-8,-12,-24], [8,-12,-24], [0,12,-24], [0,0,32]]
    return {'schema': 1, 'purpose': 'local-character-pose-preview', 'test_only': True,
            'triangles': [[{'position': points[i], 'normal': [0,0,1], 'uv': uv}
                           for i, uv in zip(face, ([0,0],[1,0],[.5,1]))]
                          for face in ((0,1,2),(0,3,1),(1,3,2),(2,3,0))]}


class CharacterPreviewTests(unittest.TestCase):
    def compile_run(self, code):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            (path/'test.c').write_text(code)
            flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-g','-no-pie'] if os.environ.get('HEATHEN_SANITIZE') else []
            result=subprocess.run([shutil.which('cc'),'-std=c11','-fms-extensions',
                '-DUSE_CLIENT=1','-DUSE_PROTOCOL_EXTENSIONS=1',
                '-DUSE_'+sys.byteorder.upper()+'_ENDIAN=1','-I',str(ROOT/'inc'),
                *flags,str(path/'test.c'),'-lm','-o',str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            result=subprocess.run([str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_md3_layout_winding_positions_normals_bounds_and_uv(self):
        data = preview.encode_md3(pose())
        h = struct.unpack_from('<4sI64s9I', data)
        self.assertEqual(h[:2], (b'IDP3',15))
        self.assertEqual(h[3:], (0,1,0,1,0,108,164,164,len(data)))
        frame = struct.unpack_from('<10f16s',data,108)
        self.assertEqual(frame[:9], (-8,-12,-24,8,12,32,0,0,0))
        self.assertGreaterEqual(frame[9], math.sqrt(8**2+12**2+32**2)-1e-5)
        s = struct.unpack_from('<4s64s10I',data,164)
        self.assertEqual(s[0],b'IDP3')
        self.assertEqual(s[2:5],(0,1,1))
        self.assertEqual(s[6],4)
        indexes, skins, tcs, verts, size = s[7:]
        self.assertEqual(164+size,len(data))
        self.assertEqual(struct.unpack_from('<3I',data,164+indexes),(2,1,0))
        self.assertEqual(data[164+skins:164+skins+64].rstrip(b'\0').decode(),preview.SKIN)
        self.assertEqual(struct.unpack_from('<2f',data,164+tcs),(0,1))
        for i, expected in enumerate(([-8,-12,-24],[8,-12,-24],[0,12,-24])):
            v = struct.unpack_from('<3h2B',data,164+verts+i*8)
            self.assertEqual([x/64 for x in v[:3]],expected)
            self.assertEqual(v[3:],(0,0)) # Engine polar, azimuth -> +Z.
        # Far more triangles than the separate sword exporter allows.
        large=pose();large['triangles']*=256
        self.assertEqual(struct.unpack_from('<4s64s10I',preview.encode_md3(large),164)[6],1024)
        out=preview.convert(json.dumps(pose()),png(256,256))
        self.assertEqual(set(out),{'model.md3','skin.tga'})
        self.assertEqual(out['skin.tga'][18:21],bytes([20,60,100]))

    def test_reject_bad_geometry_dimensions_flags_png_and_caps(self):
        cases=[{},[],{'schema':True},pose()]
        cases[-1]['test_only']=False
        for field, value in [('position',[float('nan'),0,0]),('position',[129,0,0]),
                             ('normal',[0,0,0]),('uv',[-.1,0]),('uv',[0,True])]:
            p=pose();p['triangles'][0][0][field]=value;cases.append(p)
        p=pose();p['triangles']*=513;cases.append(p)
        p=pose();p['triangles'][0][1]=copy.deepcopy(p['triangles'][0][0]);cases.append(p)
        p=pose();p['triangles'][0][1]['position']=[-7.999,-12,-24];cases.append(p)
        p=pose()
        for tri in p['triangles']:
            for c in tri:c['position']=[v*.5 for v in c['position']]
        cases.append(p)
        p=pose();base=copy.deepcopy(p['triangles'][1]);p['triangles']=[]
        for i in range(1600):
            tri=copy.deepcopy(base)
            for corner in tri:corner['uv'][0]=i/1600
            p['triangles'].append(tri)
        cases.append(p) # More than 4096 split vertices, within triangle cap.
        for p in cases:
            with self.subTest(p=p),self.assertRaises((RuntimeError, ValueError)):
                preview.encode_md3(p)
        with self.assertRaises(RuntimeError):preview.convert(json.dumps(pose()),png(64,64))
        with self.assertRaises(RuntimeError):preview.convert(json.dumps(pose()),b'bad PNG')

    def bundle(self, root):
        source=root/'pose.json';texture=root/'skin.png'
        source.write_text(json.dumps(pose()));texture.write_bytes(png(256,256))
        return preview.create_bundle(source,texture,root/'bundle','Fixture author','Original test fixture','local fixture')

    def test_receipt_regeneration_no_overwrite_no_source_mutations_and_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);bundle=self.bundle(root)
            before=(root/'pose.json').read_bytes(),(root/'skin.png').read_bytes()
            receipt,outputs=preview.load_preview(bundle)
            self.assertTrue(receipt['test_only'])
            with self.assertRaises(RuntimeError):self.bundle(root)
            (bundle/'model.md3').write_bytes(b'bad')
            receipt['files']['model.md3']=hashlib.sha256(b'bad').hexdigest()
            (bundle/'receipt.json').write_text(json.dumps(receipt))
            with self.assertRaisesRegex(RuntimeError,'regenerated'):preview.load_preview(bundle)
            self.assertEqual(before,((root/'pose.json').read_bytes(),(root/'skin.png').read_bytes()))
            link=root/'link';link.symlink_to(bundle,target_is_directory=True)
            with self.assertRaises(RuntimeError):preview.load_preview(link)
            with self.assertRaises(RuntimeError):preview.create_bundle(root/'pose.json',root/'skin.png',link/'child','a','b','c')
            with self.assertRaises(RuntimeError):preview.create_bundle(root/'pose.json',root/'skin.png',root/'new','','b','c')
            self.assertFalse((root/'new').exists())

    def test_staging_explicit_opt_in_only_and_no_source_files(self):
        from test_runtime_tools import StagingTests
        import stage_runtime
        fixture=StagingTests();fixture.setUp()
        try:
            root=fixture.root;bundle=self.bundle(root)
            normal=stage_runtime.stage_runtime(root,'build-runtime-no-character')
            self.assertFalse((normal/'mygame'/preview.SLOT).exists())
            self.assertIsNone(json.loads((normal/'manifest.json').read_text())['character_preview'])
            staged=stage_runtime.stage_runtime(root,'build-runtime-character',character_preview=bundle)
            receipt,outputs=preview.load_preview(bundle)
            self.assertEqual({p.name for p in (staged/'mygame'/preview.SLOT).iterdir()},set(outputs))
            for name,data in outputs.items():self.assertEqual((staged/'mygame'/preview.SLOT/name).read_bytes(),data)
            self.assertTrue((staged/'LOCAL-CHARACTER-TEST-ONLY.txt').is_file())
            manifest=json.loads((staged/'manifest.json').read_text())
            self.assertEqual(manifest['character_preview'],receipt)
            self.assertFalse(list(staged.rglob('pose.json')))
            self.assertFalse(list(staged.rglob('skin.png')))
            (bundle/'skin.tga').write_bytes(b'bad')
            with self.assertRaises(RuntimeError):stage_runtime.stage_runtime(root,'build-runtime-bad-character',character_preview=bundle)
            self.assertFalse((root/'build-runtime-bad-character').exists())
        finally:fixture.doCleanups()

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_renderer_md3_validators(self):
        from test_camera_shoulder import extract_function
        code='#include "shared/shared.h"\n#include "format/md3.h"\n#include <assert.h>\n'
        for line in (ROOT/'src/refresh/gl.h').read_text().splitlines():
            if line.startswith(('#define TESS_MAX_VERTICES ', '#define TESS_MAX_INDICES ')):code+=line+'\n'
        code+='typedef struct { int numframes; } model_t;\n#define ENSURE(x,e) if (!(x)) return e\n'
        text=(ROOT/'src/refresh/models.c').read_text()
        code+=extract_function(text,'static const char *MOD_ValidateMD3Mesh(')+'\n'
        code+=extract_function(text,'static const char *MOD_ValidateMD3(')+'\n'
        data=preview.encode_md3(pose())
        code+='static const unsigned char data[]={'+','.join(map(str,data))+'};\n'
        code+='''int main(void) {
 dmd3header_t h; dmd3mesh_t s; model_t model = { 1 };
 memcpy(&h,data,sizeof(h)); assert(!MOD_ValidateMD3(&h,sizeof(data)));
 memcpy(&s,data+h.ofs_meshes,sizeof(s));
 assert(!MOD_ValidateMD3Mesh(&model,&s,sizeof(data)-h.ofs_meshes));
 s.ofs_verts++; assert(MOD_ValidateMD3Mesh(&model,&s,sizeof(data)-h.ofs_meshes));
 h.ofs_meshes++; assert(MOD_ValidateMD3(&h,sizeof(data)));
 return 0;
}'''
        self.compile_run(code)

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_client_command_lifecycle_and_no_authoritative_mutations(self):
        from test_camera_shoulder import extract_function
        view=(ROOT/'src/client/view.c').read_text()
        main=(ROOT/'src/client/main.c').read_text()
        self.assertIn('V_ClearCharacterPreview();',extract_function(main,'void CL_ClearState('))
        self.assertIn('V_ClearCharacterPreview();',extract_function(view,'void V_Shutdown('))
        self.assertIn('{ "character_preview", V_CharacterPreview_f }',view)
        command=extract_function(view,'static void V_CharacterPreview_f(')
        for forbidden in ('G_Spawn','T_Damage','Cvar_Set','MSG_Write','CL_ForwardToServer','cl.predicted_origin[2] ='):
            self.assertNotIn(forbidden,command)
        code=r'''#include "shared/shared.h"
#include <assert.h>
#include <stdarg.h>
typedef struct { qhandle_t model; vec3_t origin,oldorigin,angles; int frame,oldframe; float backlerp; } entity_t;
static bool character_preview_active;
static entity_t character_preview;
static bool character_preview_playing;
static double character_preview_phase;
static int character_preview_start;
static struct { int state; } cls;
static struct { struct { bool extended; } pmp; struct { bool valid; } frame;
 struct { vec3_t viewangles; } refdef; vec3_t predicted_origin; int time; } cl;
enum { ca_active=3 };
static int argc=1, model_handle=5, traces, blocked, added, ground=1, frame_count=1;
static const char *arg="clear";
static int Cmd_Argc(void) { return argc; }
static const char *Cmd_Argv(int i) { return arg; }
void Com_LPrintf(print_type_t type, const char *fmt, ...) { }
qhandle_t R_RegisterModel(const char *name) {
 assert(!strcmp(name,"models/heathen_character_preview/model.md3")); return model_handle;
}
int R_ModelFrameCount(qhandle_t model) { return model ? frame_count : 0; }
void AngleVectors(const vec3_t a, vec3_t f, vec3_t r, vec3_t u) { VectorSet(f,1,0,0); }
void CL_Trace(trace_t *tr,const vec3_t a,const vec3_t b,const vec3_t mins,const vec3_t maxs,int mask) {
 assert(mask==MASK_PLAYERSOLID && mins[2]==-24 && maxs[2]==32);
 assert(mins[0]==-PM_PlayerHalfWidth(cl.pmp.extended) && maxs[1]==PM_PlayerHalfWidth(cl.pmp.extended));
 memset(tr,0,sizeof(*tr)); traces++;
 if (traces%2) { tr->fraction=blocked ? 0.5f : 1; VectorCopy(b,tr->endpos); }
 else { tr->fraction=ground ? 0.25f : 1; VectorSet(tr->plane.normal,0,0,1); VectorCopy(b,tr->endpos); tr->endpos[2]+=96; }
}
void V_AddEntity(const entity_t *e) { assert(e->model==model_handle); added++; }
'''
        for signature in ('static double V_CharacterPreviewPhase(', 'void V_ClearCharacterPreview(', 'static void V_CharacterPreview_f(', 'static void V_AddCharacterPreview('):
            code+=extract_function(view,signature)+'\n'
        code+=r'''int main(void) {
 V_CharacterPreview_f(); assert(!character_preview_active && traces==0);
 cls.state=ca_active; cl.frame.valid=true;
 model_handle=0; V_CharacterPreview_f(); assert(!character_preview_active && traces==0);
 model_handle=5; blocked=1; V_CharacterPreview_f(); assert(!character_preview_active && traces==1);
 blocked=0; ground=0; traces=0; V_CharacterPreview_f(); assert(!character_preview_active);
 cl.pmp.extended=true; ground=1; traces=0; V_CharacterPreview_f(); assert(character_preview_active && traces==2);
 assert(character_preview.origin[0]==96 && character_preview.origin[2]==-32);
 assert(character_preview.oldorigin[0]==96 && character_preview.angles[YAW]==180);
 V_AddCharacterPreview(); assert(added==1);
 model_handle=9; V_AddCharacterPreview(); assert(added==2 && character_preview.model==9);
 argc=2; arg="bad"; V_CharacterPreview_f(); assert(character_preview_active);
 arg="clear"; V_CharacterPreview_f(); assert(!character_preview_active && character_preview.model==0);
 argc=1; traces=0; V_CharacterPreview_f(); assert(character_preview_active);
 model_handle=0; V_AddCharacterPreview(); assert(!character_preview_active && added==2);
 model_handle=5; frame_count=4; cl.time=1000; traces=0; V_CharacterPreview_f();
 cl.time=1125; V_AddCharacterPreview();
 assert(character_preview.oldframe==3 && character_preview.frame==0 && character_preview.backlerp==1);
 cl.time=1150; V_AddCharacterPreview(); assert(fabsf(character_preview.backlerp-.4f)<.001f);
 argc=2; arg="pause"; V_CharacterPreview_f(); assert(!character_preview_playing);
 cl.time=9150; V_AddCharacterPreview(); assert(fabsf(character_preview.backlerp-.4f)<.001f);
 arg="play"; V_CharacterPreview_f(); cl.time=9200; V_AddCharacterPreview();
 assert(character_preview.oldframe==0 && character_preview.frame==1 && fabsf(character_preview.backlerp-.2f)<.001f);
 arg="rewind"; V_CharacterPreview_f(); V_AddCharacterPreview();
 assert(!character_preview_playing && character_preview.oldframe==0 && character_preview.backlerp==1);
 character_preview_playing=true; character_preview_start=INT_MIN; cl.time=INT_MAX;
 assert(isfinite(V_CharacterPreviewPhase(4)));
 frame_count=49; V_AddCharacterPreview(); assert(!character_preview_active);
 return 0;
}'''
        self.compile_run(code)


if __name__ == '__main__':unittest.main()
