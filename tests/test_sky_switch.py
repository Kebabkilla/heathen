"""Production shared-cubemap reload helper with a synthetic image cache and uploads."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

from test_camera_shoulder import extract_function

ROOT=Path(__file__).resolve().parents[1]


class SkySwitchTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_shared_cube_reuploads_cached_faces_without_ownership_or_metadata_changes(self):
        images=(ROOT/'src/refresh/images.c').read_text()
        lookup=extract_function(images,'static image_t *find_or_load_image(')
        self.assertIn('type == IT_SKY && (flags & (IF_CUBEMAP | IF_TURBULENT))',lookup)
        self.assertIn('if (!reload_skybox_side(image, flags))',lookup)
        self.assertLess(lookup.index('reload_skybox_side'),lookup.index('// allocate image slot'))
        sky=(ROOT/'src/refresh/sky.c').read_text()
        self.assertIn('flags = IF_CUBEMAP | IF_TURBULENT;',sky)
        self.assertNotIn('reload_skybox_side',(ROOT/'src/refresh/texture.c').read_text())
        code=r'''
#include "shared/shared.h"
#include <assert.h>
typedef int imageflags_t;
enum { IF_CUBEMAP=1, IF_TURBULENT=2, IM_TGA=3 };
typedef struct { char name[64]; int flags,upload_width,upload_height,texnum; } image_t;
static int uploaded[6],reads,uploads,frees,fail,nonsquare;
static byte pixel;
static int load_image_data(image_t *im,int fmt,bool dimensions,byte **pic) {
 assert(fmt==IM_TGA && !dimensions); reads++;
 if(fail) return -1;
 im->upload_width=256; im->upload_height=nonsquare?128:256;
 pixel=im->name[0]=='s'?200:20; *pic=&pixel; return 0;
}
static void print_error(const char *s,imageflags_t f,int e) { }
void Com_LPrintf(print_type_t type,const char *fmt,...) { }
static void Z_Free(void *p) { assert(p==&pixel); frees++; }
static void IMG_Load(image_t *im,byte *pic) {
 assert(im->flags==(IF_CUBEMAP|IF_TURBULENT));
 assert(im->texnum==0); // Side does not own the shared texture.
 int face=im->name[1]-'0'; assert(face>=0 && face<6);
 uploaded[face]=*pic; uploads++;
 // Emulate loader mutation: it must affect only the temporary image.
 im->upload_width=128;
}
'''
        code+=extract_function(images,'static bool reload_skybox_side(')
        code+=r'''
int main(void) {
 image_t sunny[6]={0},stormy[6]={0};
 for(int i=0;i<6;i++) {
  snprintf(sunny[i].name,64,"s%d",i);snprintf(stormy[i].name,64,"t%d",i);
  sunny[i].upload_width=stormy[i].upload_width=256;
  sunny[i].upload_height=stormy[i].upload_height=256;
 }
 for(int selection=0;selection<4;selection++) {
  image_t *set=selection%2?stormy:sunny;
  image_t before[6];memcpy(before,set,sizeof(before));
  for(int i=0;i<6;i++)assert(reload_skybox_side(&set[i],3));
  for(int i=0;i<6;i++)assert(uploaded[i]==(selection%2?20:200));
  assert(!memcmp(before,set,sizeof(before)));
 }
 assert(reads==24 && uploads==24 && frees==24);
 fail=1;assert(!reload_skybox_side(&sunny[0],3));assert(frees==24 && uploads==24);
 fail=0;nonsquare=1;assert(!reload_skybox_side(&sunny[0],3));
 assert(frees==25 && uploads==24);
 return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory);(path/'test.c').write_text(code)
            flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'] if os.environ.get('HEATHEN_SANITIZE') else []
            result=subprocess.run([shutil.which('cc'),'-std=c11','-D_GNU_SOURCE','-DUSE_LITTLE_ENDIAN=1','-I',str(ROOT/'inc'),
                                   *flags,str(path/'test.c'),'-lm','-o',str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            result=subprocess.run([str(path/'test')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':unittest.main()
