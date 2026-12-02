"""Gameplay/menu replies must not disappear with the stock HUD hidden."""
from pathlib import Path
import shutil
import unittest

import test_camera_aim
from test_camera_shoulder import extract_function

ROOT = Path(__file__).resolve().parents[1]


class GameMessageTests(unittest.TestCase):
    compile_run = test_camera_aim.CameraAimTests.compile_run

    @unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
    def test_actual_fallback_hidden_hud_menu_latest_reply_and_no_duplicate(self):
        source = '#include "' + str(ROOT / 'src/client/client.h') + '"\n#include <assert.h>\n'
        source += r'''
client_state_t cl;
client_static_t cls;
refcfg_t r_config;
static struct { int hud_width,hud_height; } scr;
static cvar_t hud;
static cvar_t *scr_draw2d=&hud;
static unsigned scr_centerhead,scr_centertail;
static int draws;
void R_SetScale(float scale) { assert(scale==1); }
void R_ClearColor(void) {}
static void SCR_DrawCenterString(void) {
 assert(scr.hud_width==640 && scr.hud_height==480);draws++;
}
'''
        source += extract_function((ROOT / 'src/client/screen.c').read_text(), 'static void SCR_DrawGameMessages(')
        source += r'''
int main(void) {
 cls.state=ca_active;cl.frame.valid=true;r_config.width=640;r_config.height=480;
 hud.integer=2;scr_centerhead=1;SCR_DrawGameMessages();assert(!draws); // Normal HUD owns it.
 hud.integer=0;SCR_DrawGameMessages();assert(draws==1);
 hud.integer=2;cls.key_dest=KEY_MENU;scr_centerhead=4;scr_centertail=0;
 SCR_DrawGameMessages();assert(draws==2 && scr_centertail==3); // Current reply over old combat text.
 draws=0;cl.frame.valid=false;SCR_DrawGameMessages();assert(!draws);
 cl.frame.valid=true;cls.state=ca_connected;SCR_DrawGameMessages();assert(!draws);
 cls.state=ca_cinematic;SCR_DrawGameMessages();assert(!draws);
 cls.state=ca_active;scr_centertail=scr_centerhead;SCR_DrawGameMessages();assert(!draws);
 cls.key_dest=0;hud.integer=0;scr_centerhead=9;scr_centertail=8;
 SCR_DrawGameMessages();assert(draws==1 && scr_centertail==8);
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_reply_draws_after_menu_before_console_and_character_tooltips_explain_locks(self):
        screen = (ROOT / 'src/client/screen.c').read_text()
        update = extract_function(screen, 'void SCR_UpdateScreen(')
        self.assertLess(update.index('UI_Draw(cls.realtime);'), update.index('SCR_DrawGameMessages();'))
        self.assertLess(update.index('SCR_DrawGameMessages();'), update.index('Con_DrawConsole();'))
        menu = (ROOT / 'mygame/q2pro.menu').read_text().split('begin character', 1)[1]
        self.assertIn('Class changes lock after earning XP', menu)
        self.assertIn('loading does not refund points', menu)
        for command in ('status', 'class warrior', 'class rogue', 'class mage',
                        'skill might', 'skill fortitude', 'skill technique'):
            self.assertIn('cmd character ' + command, menu)


if __name__ == '__main__':
    unittest.main()
