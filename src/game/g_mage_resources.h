/* Initial server-owned Mage pools. GPL-2.0-or-later.
 * Author approved: repulsion uses Concentration; both pools restore to 10%.
 * Caps, cost and restoration rate below are prototype tuning constants.
 */
#pragma once

#define MAGE_RESOURCE_CAP 100
#define MAGE_RESOURCE_FLOOR 10
#define MAGE_REPULSE_COST 10

typedef struct {
    int initialized;
    int mana;
    int concentration;
} mage_resources_t;

static inline void G_ValidateMageResources(mage_resources_t *resources)
{
    if (!resources->initialized) {
        resources->mana = resources->concentration = MAGE_RESOURCE_CAP;
        resources->initialized = 1;
    }
    resources->mana = Q_clip(resources->mana, 0, MAGE_RESOURCE_CAP);
    resources->concentration = Q_clip(resources->concentration, 0, MAGE_RESOURCE_CAP);
}
