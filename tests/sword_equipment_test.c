/* Actual equipment module/selection/weapon interception via preview harness.
 * GPL-2.0-or-later. */
static cvar_t equip_gate, defaults_gate;
cvar_t *g_combatdefaults=&defaults_gate;
cvar_t *g_swordequip=&equip_gate;
static int stock_thinks, changes;
static bool is_quad;
static byte is_silenced;
static void stock_think(edict_t *ent) {stock_thinks++;}
void ChangeWeapon(edict_t *ent) {changes++;ent->client->pers.weapon=NULL;}
static const gitem_t stock_weapon={.view_model="models/weapons/v_blaster/tris.md2",.weaponthink=stock_think};
/* THINK_WEAPON */
static int equipment_model(const char *name) {
    if(!strcmp(name,"models/heathen_sword/model.md2"))return 77;
    assert(!strcmp(name,stock_weapon.view_model));return 88;
}
static void prepare(void) {
    reset();equip_gate.value=1;defaults_gate.value=0;gi.modelindex=equipment_model;
    clients[0].pers.weapon=clients[1].pers.weapon=&stock_weapon;
    clients[0].ps.gunindex=clients[1].ps.gunindex=88;
    edicts[1].s.modelindex2=edicts[2].s.modelindex2=MODELINDEX_PLAYER;
}
static void choose(const char *name) {args=2;argument=name;Cmd_SwordSelect_f(&edicts[1]);}
int main(void) {
    prepare();equip_gate.value=0;choose("sword");assert(!spawns && !clients[0].sword_selection);
    prepare();args=1;Cmd_SwordSelect_f(&edicts[1]);assert(!spawns);
    choose("models/evil.md2");assert(!spawns);
    choose("unarmed extra");assert(!spawns);
    for(int reason=0;reason<6;reason++) {
        prepare();
        if(reason==0)clients[0].resp.spectator=true;
        if(reason==1)edicts[1].health=0;
        if(reason==2)clients[0].pers.connected=false;
        if(reason==3)clients[0].melee_attack.active=true;
        if(reason==4)clients[0].grenade_framenum=1;
        if(reason==5)clients[0].weaponstate=WEAPON_FIRING;
        choose("sword");assert(!spawns && !clients[0].sword_selection);
    }
    prepare();choose("sword");assert(spawns==1 && links==1 && !traces);
    assert(clients[0].sword_selection==1 && clients[0].ps.gunindex==0 && edicts[1].s.modelindex2==0);
    assert(clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]==HEATHEN_EQUIP_SWORD);
    assert(clients[0].pers.weapon==&stock_weapon && G_SwordWeaponOverride(&edicts[1]));
    clients[0].latched_buttons=BUTTON_ATTACK;Think_Weapon(&edicts[1]);
    assert(!stock_thinks && !(clients[0].latched_buttons & BUTTON_ATTACK));
    edict_t *held=&edicts[11];assert(held->inuse && held->solid==SOLID_NOT && !held->takedamage);
    assert(held->activator==&edicts[1] && held->s.modelindex==77 && held->s.skinnum==1);
    assert(held->s.origin[0]==5 && held->s.origin[1]==-13 && held->s.origin[2]==-8);
    choose("sword");G_UpdateSwordEquipment(&edicts[1]);assert(spawns==1); // Idempotent selection/update.
    clients[1].sword_selection=1;G_UpdateSwordEquipment(&edicts[2]);assert(spawns==2 && edicts[12].activator==&edicts[2]);
    // Current hand anchor follows aim, never lower-body s.angles.
    clients[0].v_angle[YAW]=90;edicts[1].s.angles[YAW]=180;edicts[1].s.origin[0]=100;
    G_UpdateSwordEquipment(&edicts[1]);
    assert(fabsf(held->s.origin[0]-113)<.001f && fabsf(held->s.origin[1]-5)<.001f);
    assert(held->s.angles[YAW]==90 && edicts[1].s.angles[YAW]==180);
    clients[0].ps.pmove.pm_flags=PMF_DUCKED;G_UpdateSwordEquipment(&edicts[1]);assert(held->s.origin[2]==-16);
    for(int angle=90;angle<=270;angle+=180) {
        clients[0].v_angle[PITCH]=angle;G_UpdateSwordEquipment(&edicts[1]);
        float pitch=angle==90 ? 30 : -30;
        assert(fabsf(held->s.angles[PITCH]-pitch)<.001f);
        assert(fabsf(held->s.origin[2]-(-5*sinf(DEG2RAD(pitch))-16*cosf(DEG2RAD(pitch))))<.001f);
    }
    clients[0].v_angle[PITCH]=0;
    clients[0].sword_guard.held=true;G_UpdateSwordEquipment(&edicts[1]);
    assert(held->s.frame==2 && held->s.angles[PITCH]==35 && held->s.angles[ROLL]==-40);
    clients[0].sword_guard.held=false;
    // Visible swing is committed to attack direction; cannot steer damage/aim.
    clients[0].melee_attack.active=true;clients[0].melee_attack.start_frame=10;
    VectorSet(clients[0].melee_attack.direction,1,0,0);
    level.framenum=12;G_UpdateSwordEquipment(&edicts[1]);
    assert(held->s.angles[PITCH]==80 && held->s.angles[YAW]==-33.75f);
    assert(fabsf(held->s.origin[0]-113)<.001f && fabsf(held->s.origin[1]-5)<.001f && clients[0].v_angle[YAW]==90);
    assert(held->s.frame==1);
    clients[0].melee_attack.reverse=true;G_UpdateSwordEquipment(&edicts[1]);assert(held->s.angles[YAW]==33.75f);
    VectorSet(clients[0].melee_attack.direction,.70710678f,0,.70710678f);
    G_UpdateSwordEquipment(&edicts[1]);assert(fabsf(held->s.angles[PITCH]-35)<.001f);
    clients[0].v_angle[PITCH]=60;level.framenum=18;G_UpdateSwordEquipment(&edicts[1]);
    assert(fabsf(held->s.angles[PITCH]-20)<.001f); // Recovery returns to pitched idle.
    clients[0].v_angle[PITCH]=0;
    clients[0].melee_attack.active=false;choose("unarmed");
    assert(frees==1 && clients[0].sword_selection==2 && clients[0].ps.gunindex==0);
    assert(clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]==HEATHEN_EQUIP_UNARMED && edicts[12].inuse);
    Think_Weapon(&edicts[1]);assert(!stock_thinks);
    choose("stock");assert(!clients[0].sword_selection && clients[0].ps.gunindex==88 && edicts[1].s.modelindex2==MODELINDEX_PLAYER);
    assert(!clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT] && !G_SwordWeaponOverride(&edicts[1]));
    Think_Weapon(&edicts[1]);assert(stock_thinks==1);
    // Host disable, invalid origins/life and actual disconnect clear only ours.
    choose("sword");equip_gate.value=0;G_UpdateSwordEquipment(&edicts[1]);assert(!edicts[11].inuse && clients[0].ps.gunindex==88);
    equip_gate.value=1;choose("sword");edicts[1].health=0;G_UpdateSwordEquipment(&edicts[1]);
    assert(!clients[0].sword_selection && !edicts[11].inuse && !clients[0].ps.gunindex);
    edicts[1].health=100;choose("sword");edicts[1].s.origin[0]=NAN;G_UpdateSwordEquipment(&edicts[1]);
    assert(!clients[0].sword_selection && !edicts[11].inuse);
    edicts[1].s.origin[0]=0;choose("sword");ClientDisconnect(&edicts[1]);
    assert(!clients[0].sword_selection && !edicts[11].inuse && edicts[12].inuse);
    // Saved stat marker restores stock without persisting selection or a child pointer.
    prepare();clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;clients[0].ps.gunindex=0;
    G_ClearSwordEquipment(&edicts[1]);assert(clients[0].ps.gunindex==88 && !clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]);
    // A spectator may inherit the chased player's stat; don't replace its
    // chase viewmodel just because that player's Sword marker was copied.
    prepare();clients[0].resp.spectator=true;clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]=HEATHEN_EQUIP_SWORD;
    clients[0].ps.gunindex=99;G_UpdateSwordEquipment(&edicts[1]);
    assert(clients[0].ps.gunindex==99 && !clients[0].ps.stats[STAT_HEATHEN_EQUIPMENT]);
    return 0;
}
