/* Actual client command, no automatic handshake or hit/position submission.
 * GPL-2.0-or-later. */
#include "../src/client/client.h"
#include <assert.h>

client_static_t cls;
static cvar_t mode, range, height, side, angle;
cvar_t *cl_thirdperson=&mode, *cl_thirdperson_range=&range, *cl_thirdperson_height=&height;
cvar_t *cl_thirdperson_side=&side, *cl_thirdperson_angle=&angle;
static int arguments=1, sends, prints;
static char command[160];
int Cmd_Argc(void) { return arguments; }
void Com_LPrintf(print_type_t type, const char *format, ...) { prints++; }
size_t Q_snprintf(char *dest, size_t size, const char *fmt, ...) {
    va_list args; va_start(args,fmt); int n=vsnprintf(dest,size,fmt,args); va_end(args);
    assert(n>=0 && n<size); return n;
}
void CL_ClientCommand(const char *text) { sends++; strcpy(command,text); }
/* SEND_SETTINGS */
/* COMMAND */
/* MELEE_COMMAND */
int main(void) {
    mode.value=1;range.value=80;height.value=16;side.value=20;angle.value=0;
    cls.state=ca_disconnected;CL_CameraAimCheck_f();assert(!sends);
    cls.state=ca_active;cls.demo.playback=true;CL_CameraAimCheck_f();assert(!sends);
    cls.demo.playback=false;arguments=2;CL_CameraAimCheck_f();assert(!sends);
    arguments=1;CL_CameraAimCheck_f();assert(sends==1);
    assert(!strcmp(command,"cameraaimcheck 1 80.0000 16.0000 20.0000 0.0000"));
    mode.value=0;range.value=999;height.value=-999;side.value=-999;angle.value=450;
    CL_CameraAimCheck_f();assert(sends==2);
    assert(!strcmp(command,"cameraaimcheck 0 160.0000 0.0000 -64.0000 90.0000"));
    CL_MeleeTest_f();assert(sends==3);
    assert(!strcmp(command,"meleetest 0 160.0000 0.0000 -64.0000 90.0000"));
    // Snapshotting preferences must not write/clamp the player's archived cvars.
    assert(range.value==999 && height.value==-999 && side.value==-999 && angle.value==450);
    cvar_t *vars[]={&mode,&range,&height,&side,&angle};
    for (unsigned i=0;i<5;i++) {
        float saved=vars[i]->value;
        vars[i]->value=NAN;CL_CameraAimCheck_f();assert(sends==3);
        vars[i]->value=INFINITY;CL_CameraAimCheck_f();assert(sends==3);
        vars[i]->value=saved;
    }
    return 0;
}
