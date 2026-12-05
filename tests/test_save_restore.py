"""Engine restore policy: explicit loads must never silently use a fresh world."""
import shutil
import unittest
from pathlib import Path

import test_player_collision
from test_camera_shoulder import extract_function

ROOT=Path(__file__).resolve().parents[1]


class SaveRestoreTests(unittest.TestCase):
    compile_run=test_player_collision.PlayerCollisionTests.compile_run

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_engine_load_policy_noreload_missing_world_and_autosave(self):
        function=extract_function((ROOT/'src/server/save.c').read_text(),'void SV_CheckForSavegame(')
        source=r'''
#include <assert.h>
#include <stdbool.h>
#include <setjmp.h>
#define SV_FRAMERATE 10
#define ERR_DROP 1
enum {LOAD_NONE,LOAD_NORMAL,LOAD_LEVEL_START};
typedef struct {int loadgame;} mapcmd_t;
static struct {int integer;} flag,*sv_noreload=&flag;
static struct {int framenum;} sv;
static bool disabled,missing;static int reads,frames,errors;
static jmp_buf dropped;
static bool no_save_games(void){return disabled;}
static int read_level_file(void){reads++;return missing?-1:0;}
static void run(void){frames++;}
static struct {void (*RunFrame)(void);} exports={run},*ge=&exports;
static void __attribute__((noreturn)) Com_Error(int type,const char *fmt,...) {
 assert(type==ERR_DROP);errors++;longjmp(dropped,1);
}
'''+function+r'''
int main(void) {
 for(int mode=0;mode<3;mode++)for(int noreload=0;noreload<2;noreload++)
 for(int off=0;off<2;off++)for(int absent=0;absent<2;absent++) {
  mapcmd_t cmd={mode};flag.integer=noreload;disabled=off;missing=absent;
  reads=frames=errors=sv.framenum=0;
  if(!setjmp(dropped))SV_CheckForSavegame(&cmd);
  bool normal=mode==LOAD_NORMAL;
  assert(errors==(normal&&(off||absent)));
  assert(reads==(!off&&(normal||!noreload)));
  int expected=(!off&&!absent&&(normal||!noreload))?(normal?2:100):0;
  assert(frames==expected && sv.framenum==expected);
 }
 return 0;
}
'''
        self.compile_run(source)


if __name__=='__main__':unittest.main()
