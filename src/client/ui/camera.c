/*
 * Heathen's Fate camera preferences. GPL-2.0-or-later.
 * Drafts live in menu controls, never archived cvars. Rendering reads the
 * drafts through UI_CameraValue; only Apply/Done writes player preferences.
 */
#include "ui.h"

#define CAMERA_SETTINGS 4

enum {
    CAMERA_RESET,
    CAMERA_APPLY,
    CAMERA_DONE,
    CAMERA_CANCEL
};

static struct {
    menuFrameWork_t menu;
    menuSlider_t sliders[CAMERA_SETTINGS];
    menuAction_t actions[4];
    bool preview;
} camera;

static const struct {
    char *name;
    char *cvar;
    float min, max, initial;
} camera_settings[CAMERA_SETTINGS] = {
    { "Third person 0/1", "cl_thirdperson",         0,   1,  1 },
    { "Distance",         "cl_thirdperson_range",  40, 160, 80 },
    { "Height",           "cl_thirdperson_height",  0,  64, 16 },
    { "Side L- / R+",     "cl_thirdperson_side",  -64,  64, 20 }
};

float UI_CameraValue(cvar_t *var, float min, float max)
{
    if (camera.preview && uis.activeMenu == &camera.menu &&
        (Key_GetDest() & KEY_MENU)) {
        for (int i = 0; i < CAMERA_SETTINGS; i++) {
            if (camera.sliders[i].cvar == var)
                return Q_clipf(camera.sliders[i].curvalue, min, max);
        }
    }
    return Cvar_ClampValue(var, min, max);
}

static bool Camera_Push(menuFrameWork_t *menu)
{
    for (int i = 0; i < CAMERA_SETTINGS; i++) {
        menuSlider_t *slider = &camera.sliders[i];
        // UI registration precedes CL_InitLocal on initial startup. Resolve
        // camera cvars on entry, not while building the menu definitions.
        slider->cvar = Cvar_FindVar(camera_settings[i].cvar);
        if (!slider->cvar)
            return false;
        slider->curvalue = Q_clipf(slider->cvar->value, slider->minvalue, slider->maxvalue);
        slider->modified = false;
    }
    camera.preview = true;
    return true;
}

static void Camera_Pop(menuFrameWork_t *menu)
{
    // Deliberately do NOT call Menu_Pop: its sliders commit automatically.
    // All exit routes, including UI shutdown, discard unaccepted drafts.
    camera.preview = false;
}

static menuSound_t Camera_Action(menuCommon_t *item)
{
    if (item->id == CAMERA_RESET) {
        for (int i = 0; i < CAMERA_SETTINGS; i++)
            camera.sliders[i].curvalue = camera_settings[i].initial;
        return QMS_MOVE;
    }

    if (item->id == CAMERA_APPLY || item->id == CAMERA_DONE) {
        for (int i = 0; i < CAMERA_SETTINGS; i++) {
            menuSlider_t *slider = &camera.sliders[i];
            Cvar_SetValue(slider->cvar,
                          Q_clipf(slider->curvalue, slider->minvalue, slider->maxvalue),
                          FROM_MENU);
        }
    }

    if (item->id == CAMERA_DONE) {
        UI_ForceMenuOff();
        return QMS_OUT;
    }
    if (item->id == CAMERA_CANCEL) {
        UI_ForceMenuOff();
        return QMS_OUT;
    }
    return QMS_MOVE;
}

static menuSound_t Camera_Keydown(menuFrameWork_t *menu, int key)
{
    if (key == K_ESCAPE) {
        // Leave the entire stack, even when opened over Options. Pop hooks
        // discard the camera draft; previously applied preferences survive.
        UI_ForceMenuOff();
        return QMS_OUT;
    }
    return QMS_NOTHANDLED;
}

static void Camera_Size(menuFrameWork_t *menu)
{
    // Put controls on the right so the shoulder-framed player stays visible.
    int x = uis.width - 164;
    int y = 76;

    menu->y1 = 40;
    menu->y2 = 270;
    for (int i = 0; i < menu->nitems; i++) {
        menuCommon_t *item = menu->items[i];
        item->x = x;
        item->y = y;
        y += 20;
        if (i == CAMERA_SETTINGS - 1)
            y += 12;
    }
}

static void Camera_Draw(menuFrameWork_t *menu)
{
    int left = uis.width - 312;

    R_DrawFill32(left, 40, 312, 230, MakeColor(0, 0, 0, 120));
    Menu_Draw(menu);
    UI_DrawString(left + 156, 48, UI_CENTER, "CAMERA - LIVE PREVIEW");
    UI_DrawString(left + 156, 250, UI_CENTER, "ESC: cancel and return to game");
    UI_DrawString(left + 156, 260, UI_CENTER, "Defaults: 80 / 16 / 20");
}

static void Camera_Free(menuFrameWork_t *menu)
{
    // Controls and names are static; only Menu_AddItem's pointer array is owned.
    Z_Free(camera.menu.items);
    memset(&camera, 0, sizeof(camera));
}

void M_Menu_Camera(void)
{
    static char *const actions[] = { "Reset defaults", "Apply", "Done", "Cancel" };

    camera.menu.name = "camera";
    camera.menu.transparent = true;
    camera.menu.push = Camera_Push;
    camera.menu.pop = Camera_Pop;
    camera.menu.keydown = Camera_Keydown;
    camera.menu.size = Camera_Size;
    camera.menu.draw = Camera_Draw;
    camera.menu.free = Camera_Free;
    camera.menu.color.u32 = 0;

    for (int i = 0; i < CAMERA_SETTINGS; i++) {
        menuSlider_t *slider = &camera.sliders[i];
        slider->generic.type = MTYPE_SLIDER;
        slider->generic.name = camera_settings[i].name;
        slider->minvalue = camera_settings[i].min;
        slider->maxvalue = camera_settings[i].max;
        slider->step = 1;
        slider->showvalue = true;
        Menu_AddItem(&camera.menu, slider);
    }
    for (int i = 0; i < q_countof(camera.actions); i++) {
        menuAction_t *action = &camera.actions[i];
        action->generic.type = MTYPE_ACTION;
        action->generic.name = actions[i];
        action->generic.id = i;
        action->generic.activate = Camera_Action;
        Menu_AddItem(&camera.menu, action);
    }
    List_Append(&ui_menus, &camera.menu.entry);
}
