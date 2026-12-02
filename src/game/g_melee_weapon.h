/* Server-owned neutral starter weapon definitions. GPL-2.0-or-later.
 * Prototype balance, not inventory ownership or specialist class permissions.
 */
#pragma once

typedef enum {
    SWORD_EQUIP_STOCK,
    SWORD_EQUIP_SWORD,
    SWORD_EQUIP_UNARMED,
    SWORD_EQUIP_AXE
} sword_equipment_t;

typedef struct {
    const char *name;
    const char *model;
    int damage;
    float reach;
    float arc;
    int windup;
    int contact_end;
    int complete;
    float step_speed;
} melee_weapon_t;

static inline bool G_MeleeEquipped(int selection)
{
    return selection == SWORD_EQUIP_SWORD || selection == SWORD_EQUIP_AXE;
}

static inline const melee_weapon_t *G_MeleeWeapon(int selection)
{
    static const melee_weapon_t sword = {
        "Sword", "models/heathen_sword/model.md2", 25, 60, 90, 2, 5, 8, 60
    };
    static const melee_weapon_t axe = {
        "Axe", "models/heathen_axe/model.md2", 32, 52, 110, 3, 6, 10, 0
    };

    // Stock/unarmed diagnostic melee retains the original sword baseline.
    return selection == SWORD_EQUIP_AXE ? &axe : &sword;
}
