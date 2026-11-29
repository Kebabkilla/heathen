/* Execute the actual camera menu against real UI types, with engine mocks.
 * GPL-2.0-or-later. No renderer, real config writer or input backend is run.
 */
#include "../src/client/ui/camera.c"
#include <assert.h>
#include <stdlib.h>

uiStatic_t uis;
LIST_DECL(ui_menus);
static keydest_t destination = KEY_GAME;
static cvar_t vars[CAMERA_SETTINGS];
static bool registered;
static int writes;

keydest_t Key_GetDest(void) { return destination; }

cvar_t *Cvar_FindVar(const char *name)
{
    if (!registered)
        return NULL;
    for (int i = 0; i < CAMERA_SETTINGS; i++)
        if (!strcmp(name, camera_settings[i].cvar))
            return &vars[i];
    return NULL;
}

void Cvar_SetValue(cvar_t *var, float value, from_t from)
{
    assert(from == FROM_MENU);
    writes++;
    var->value = value;
}

float Cvar_ClampValue(cvar_t *var, float min, float max)
{
    return Q_clipf(var->value, min, max);
}

void Menu_AddItem(menuFrameWork_t *menu, void *item)
{
    menu->items = realloc(menu->items, sizeof(void *) * (menu->nitems + 1));
    assert(menu->items);
    menu->items[menu->nitems++] = item;
    ((menuCommon_t *)item)->parent = menu;
}

void Key_SetDest(keydest_t value) { destination = value; }
bool UI_DoHitTest(void) { return false; }

/* MENU_EXIT_FUNCTIONS */
void Z_Free(void *ptr) { free(ptr); }
void Menu_Draw(menuFrameWork_t *menu) { }
void UI_DrawString(int x, int y, int flags, const char *text) { }
void R_DrawFill32(int x, int y, int w, int h, uint32_t color) { }
q_noreturn void Com_Error(error_type_t code, const char *fmt, ...) { abort(); }

/* SLIDER_INPUT_FUNCTIONS */

static void enter(void)
{
    assert(Camera_Push(&camera.menu));
    destination = KEY_MENU;
    uis.activeMenu = &camera.menu;
    uis.layers[0] = &camera.menu;
    uis.menuDepth = 1;
}

static void action(int id)
{
    menuCommon_t *item = &camera.actions[id].generic;
    assert(item->activate);
    item->activate(item);
}

int main(void)
{
    // UI definitions must be safe before client camera cvar registration.
    M_Menu_Camera();
    assert(camera.menu.nitems == 8);
    assert(!Camera_Push(&camera.menu));
    assert(!camera.preview);
    registered = true;
    for (int i = 0; i < CAMERA_SETTINGS; i++)
        vars[i].value = camera_settings[i].initial;
    uis.width = 640;
    Camera_Size(&camera.menu);

    enter();
    menuSlider_t *height = &camera.sliders[2];
    Slider_DoSlide(height, 1);
    assert(UI_CameraValue(&vars[2], 0, 64) == 17 && vars[2].value == 16);
    Slider_Key(height, K_END);
    assert(UI_CameraValue(&vars[2], 0, 64) == 64 && vars[2].value == 16);
    Slider_Key(height, K_HOME);
    assert(UI_CameraValue(&vars[2], 0, 64) == 0 && vars[2].value == 16);
    uis.mouseTracker = &height->generic;
    uis.mouseCoords[0] = height->generic.x + RCOLUMN_OFFSET + CONCHAR_WIDTH
                         + SLIDER_RANGE * CONCHAR_WIDTH / 2;
    Slider_MouseMove(height);
    assert(UI_CameraValue(&vars[2], 0, 64) == 32 && vars[2].value == 16);
    uis.mouseTracker = NULL;
    camera.sliders[1].curvalue = 120;
    camera.sliders[3].curvalue = -20;
    assert(UI_CameraValue(&vars[1], 40, 160) == 120);
    assert(UI_CameraValue(&vars[3], -64, 64) == -20);
    // Config writer would still see committed values during preview.
    assert(vars[1].value == 80 && vars[3].value == 20 && writes == 0);
    camera.sliders[1].curvalue = 999;
    assert(UI_CameraValue(&vars[1], 40, 160) == 160);
    assert(vars[1].value == 80 && writes == 0);
    action(CAMERA_CANCEL);
    assert(UI_CameraValue(&vars[1], 40, 160) == 80 && writes == 0);

    enter();
    camera.sliders[1].curvalue = 95;
    action(CAMERA_APPLY);
    assert(vars[1].value == 95 && camera.preview && writes == 4);
    camera.sliders[1].curvalue = 110;
    action(CAMERA_CANCEL);
    assert(vars[1].value == 95); // Cancel only discards edits since Apply.

    enter();
    action(CAMERA_RESET);
    assert(vars[1].value == 95); // Reset itself is only a draft.
    assert(UI_CameraValue(&vars[1], 40, 160) == 80);
    action(CAMERA_CANCEL);
    assert(vars[1].value == 95);

    enter();
    action(CAMERA_RESET);
    action(CAMERA_DONE);
    assert(vars[1].value == 80 && !camera.preview);

    enter();
    camera.sliders[0].curvalue = 0;
    camera.sliders[2].curvalue = 30;
    assert(UI_CameraValue(&vars[0], 0, 1) == 0);
    // Same pop hook used by Escape/right click, shutdown and force-menu-off.
    UI_ForceMenuOff();
    assert(UI_CameraValue(&vars[0], 0, 1) == 1);
    assert(vars[2].value == 16);

    enter();
    camera.sliders[2].curvalue = 30;
    uis.activeMenu = NULL;
    assert(UI_CameraValue(&vars[2], 0, 64) == 16);
    uis.activeMenu = &camera.menu;
    destination = KEY_GAME;
    assert(UI_CameraValue(&vars[2], 0, 64) == 16);
    UI_ForceMenuOff();

    // Exercise the registered Escape handler, not just the pop callback.
    // Camera opened over Options must close the whole stack, not reveal it.
    menuFrameWork_t parent = { 0 };
    assert(camera.menu.keydown);
    for (int nested = 0; nested < 2; nested++) {
        for (int cancel = 0; cancel < 2; cancel++) {
            enter();
            if (nested) {
                uis.layers[0] = &parent;
                uis.layers[1] = &camera.menu;
                uis.menuDepth = 2;
            }
            camera.sliders[1].curvalue = 105;
            int before_writes = writes;
            assert(camera.menu.keydown(&camera.menu, K_RIGHTARROW) == QMS_NOTHANDLED);
            assert(camera.preview && uis.activeMenu == &camera.menu);
            if (cancel)
                action(CAMERA_CANCEL);
            else
                assert(camera.menu.keydown(&camera.menu, K_ESCAPE) == QMS_OUT);
            assert(writes == before_writes && vars[1].value == 80);
            assert(!camera.preview && uis.menuDepth == 0 && !uis.activeMenu);
            assert(!(Key_GetDest() & KEY_MENU));
            assert(UI_CameraValue(&vars[1], 40, 160) == 80);
        }
    }
    enter();
    camera.sliders[1].curvalue = 95;
    action(CAMERA_APPLY);
    int applied_writes = writes;
    camera.sliders[1].curvalue = 130;
    camera.menu.keydown(&camera.menu, K_ESCAPE);
    assert(vars[1].value == 95 && writes == applied_writes && !camera.preview);

    Camera_Free(&camera.menu);
    puts("Camera menu draft/apply/cancel/Escape lifecycle tests passed.");
    return 0;
}
