/* Actual HUD-independent marker with mocked rectangle drawing. GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>

client_state_t cl;
refcfg_t r_config;
static cvar_t enabled;
cvar_t *cl_cameraaimdebug=&enabled;
static struct { qhandle_t font_pic; } scr;
static bsp_t bsp;
static int draws, labels, scales, clears;
static int rectangles[4][4];
void R_SetScale(float scale) { assert(scale==1); scales++; }
void R_ClearColor(void) { clears++; }
void R_DrawFill32(int x,int y,int w,int h,uint32_t color) {
    assert(draws<4);
    rectangles[draws][0]=x;rectangles[draws][1]=y;
    rectangles[draws][2]=w;rectangles[draws++][3]=h;
}
int R_DrawString(int x,int y,int flags,size_t length,const char *text,qhandle_t font) {
    assert(strstr(text,"INTENT ONLY, NOT A HIT")); labels++; return x;
}
/* MARKER */
int main(void) {
    enabled.integer=1;cl.frame.valid=true;cl.bsp=&bsp;
    cl.frame.ps.pmove.pm_type=PM_NORMAL;cl.frame.ps.stats[STAT_HEALTH]=100;
    cl.refdef.x=100;cl.refdef.y=40;cl.refdef.width=400;cl.refdef.height=200;
    r_config.height=720;
    SCR_DrawCameraAimDebug();
    assert(draws==4 && labels==1 && scales==1 && clears==1);
    assert(rectangles[2][0]==296 && rectangles[2][1]==140);
    assert(rectangles[3][0]==300 && rectangles[3][1]==136);
    for(int n=0;n<7;n++) {
        switch(n) {
        case 0:enabled.integer=0;break;
        case 1:enabled.integer=1;cl.frame.valid=false;break;
        case 2:cl.frame.valid=true;cl.bsp=NULL;break;
        case 3:cl.bsp=&bsp;cl.frame.ps.pmove.pm_type=PM_SPECTATOR;break;
        case 4:cl.frame.ps.pmove.pm_type=PM_NORMAL;cl.frame.ps.stats[STAT_HEALTH]=0;break;
        case 5:cl.frame.ps.stats[STAT_HEALTH]=100;cl.refdef.width=8;break;
        case 6:cl.refdef.width=400;cl.refdef.height=8;break;
        }
        SCR_DrawCameraAimDebug();assert(draws==4 && labels==1);
    }
    return 0;
}
