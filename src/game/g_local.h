/*
Copyright (C) 1997-2001 Id Software, Inc.

This program is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 2 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License along
with this program; if not, write to the Free Software Foundation, Inc.,
51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
*/
// g_local.h -- local definitions for game module

#include "shared/shared.h"
#include "shared/player_pose.h"
#include "g_melee_weapon.h"
#include "g_mage_resources.h"
#include "shared/pose_wire.h"
#include "shared/list.h"
#include "shared/m_flash.h"

// define GAME_INCLUDE so that game.h does not define the
// short, server-visible gclient_t and edict_t structures,
// because we define the full size ones in this file
#define GAME_INCLUDE
#include "shared/game.h"

// features this game supports
#define G_FEATURES  (GMF_PROPERINUSE|GMF_WANT_ALL_DISCONNECTS|GMF_ENHANCED_SAVEGAMES)

// the "gameversion" client command will print this plus compile date
#define GAMEVERSION "baseq2"

// protocol bytes that can be directly added to messages
#define svc_muzzleflash     1
#define svc_muzzleflash2    2
#define svc_temp_entity     3
#define svc_layout          4
#define svc_inventory       5
#define svc_stufftext       11

//==================================================================

// view pitching times
#define DAMAGE_TIME     0.5f
#define FALL_TIME       0.3f

// edict->spawnflags
// these are set with checkboxes on each entity in the map editor
#define SPAWNFLAG_NOT_EASY          BIT(8)
#define SPAWNFLAG_NOT_MEDIUM        BIT(9)
#define SPAWNFLAG_NOT_HARD          BIT(10)
#define SPAWNFLAG_NOT_DEATHMATCH    BIT(11)
#define SPAWNFLAG_NOT_COOP          BIT(12)

// edict->flags
#define FL_FLY                  BIT(0)
#define FL_SWIM                 BIT(1)      // implied immunity to drowining
#define FL_IMMUNE_LASER         BIT(2)
#define FL_INWATER              BIT(3)
#define FL_GODMODE              BIT(4)
#define FL_NOTARGET             BIT(5)
#define FL_IMMUNE_SLIME         BIT(6)
#define FL_IMMUNE_LAVA          BIT(7)
#define FL_PARTIALGROUND        BIT(8)      // not all corners are valid
#define FL_WATERJUMP            BIT(9)      // player jumping out of water
#define FL_TEAMSLAVE            BIT(10)     // not the first on the team
#define FL_NO_KNOCKBACK         BIT(11)
#define FL_POWER_ARMOR          BIT(12)     // power armor (if any) is active
#define FL_RESPAWN              BIT(31)     // used for item respawning

#define FRAMETIME       0.1f

// memory tags to allow dynamic memory to be cleaned up
#define TAG_GAME    765     // clear when unloading the dll
#define TAG_LEVEL   766     // clear when loading a new level

#define MELEE_DISTANCE  80

#define BODY_QUEUE_SIZE     8

typedef enum {
    DAMAGE_NO,
    DAMAGE_YES,         // will take damage if hit
    DAMAGE_AIM          // auto targeting recognizes this
} damage_t;

typedef enum {
    WEAPON_READY,
    WEAPON_ACTIVATING,
    WEAPON_DROPPING,
    WEAPON_FIRING
} weaponstate_t;

typedef enum {
    AMMO_BULLETS,
    AMMO_SHELLS,
    AMMO_ROCKETS,
    AMMO_GRENADES,
    AMMO_CELLS,
    AMMO_SLUGS
} ammo_t;

//deadflag
#define DEAD_NO                 0
#define DEAD_DYING              1
#define DEAD_DEAD               2
#define DEAD_RESPAWNABLE        3

//range
#define RANGE_MELEE             0
#define RANGE_NEAR              1
#define RANGE_MID               2
#define RANGE_FAR               3

//gib types
#define GIB_ORGANIC             0
#define GIB_METALLIC            1

//monster ai flags
#define AI_STAND_GROUND         BIT(0)
#define AI_TEMP_STAND_GROUND    BIT(1)
#define AI_SOUND_TARGET         BIT(2)
#define AI_LOST_SIGHT           BIT(3)
#define AI_PURSUIT_LAST_SEEN    BIT(4)
#define AI_PURSUE_NEXT          BIT(5)
#define AI_PURSUE_TEMP          BIT(6)
#define AI_HOLD_FRAME           BIT(7)
#define AI_GOOD_GUY             BIT(8)
#define AI_BRUTAL               BIT(9)
#define AI_NOSTEP               BIT(10)
#define AI_DUCKED               BIT(11)
#define AI_COMBAT_POINT         BIT(12)
#define AI_MEDIC                BIT(13)
#define AI_RESURRECTING         BIT(14)

//monster attack state
#define AS_STRAIGHT             1
#define AS_SLIDING              2
#define AS_MELEE                3
#define AS_MISSILE              4

// armor types
#define ARMOR_NONE              0
#define ARMOR_JACKET            1
#define ARMOR_COMBAT            2
#define ARMOR_BODY              3
#define ARMOR_SHARD             4

// power armor types
#define POWER_ARMOR_NONE        0
#define POWER_ARMOR_SCREEN      1
#define POWER_ARMOR_SHIELD      2

// handedness values
#define RIGHT_HANDED            0
#define LEFT_HANDED             1
#define CENTER_HANDED           2

// game.serverflags values
#define SFL_CROSS_TRIGGER_1     BIT(0)
#define SFL_CROSS_TRIGGER_2     BIT(1)
#define SFL_CROSS_TRIGGER_3     BIT(2)
#define SFL_CROSS_TRIGGER_4     BIT(3)
#define SFL_CROSS_TRIGGER_5     BIT(4)
#define SFL_CROSS_TRIGGER_6     BIT(5)
#define SFL_CROSS_TRIGGER_7     BIT(6)
#define SFL_CROSS_TRIGGER_8     BIT(7)
#define SFL_CROSS_TRIGGER_MASK  MASK(8)

// noise types for PlayerNoise
#define PNOISE_SELF             0
#define PNOISE_WEAPON           1
#define PNOISE_IMPACT           2

// edict->movetype values
typedef enum {
    MOVETYPE_NONE,          // never moves
    MOVETYPE_NOCLIP,        // origin and angles change with no interaction
    MOVETYPE_PUSH,          // no clip to world, push on box contact
    MOVETYPE_STOP,          // no clip to world, stops on box contact

    MOVETYPE_WALK,          // gravity
    MOVETYPE_STEP,          // gravity, special edge handling
    MOVETYPE_FLY,
    MOVETYPE_TOSS,          // gravity
    MOVETYPE_FLYMISSILE,    // extra size to monsters
    MOVETYPE_BOUNCE
} movetype_t;

typedef struct {
    int     base_count;
    int     max_count;
    float   normal_protection;
    float   energy_protection;
    int     armor;
} gitem_armor_t;

// gitem_t->flags
#define IT_WEAPON       BIT(0)      // use makes active weapon
#define IT_AMMO         BIT(1)
#define IT_ARMOR        BIT(2)
#define IT_STAY_COOP    BIT(3)
#define IT_KEY          BIT(4)
#define IT_POWERUP      BIT(5)

// gitem_t->weapmodel for weapons indicates model index
#define WEAP_BLASTER            1
#define WEAP_SHOTGUN            2
#define WEAP_SUPERSHOTGUN       3
#define WEAP_MACHINEGUN         4
#define WEAP_CHAINGUN           5
#define WEAP_GRENADES           6
#define WEAP_GRENADELAUNCHER    7
#define WEAP_ROCKETLAUNCHER     8
#define WEAP_HYPERBLASTER       9
#define WEAP_RAILGUN            10
#define WEAP_BFG                11

typedef struct gitem_s {
    char        *classname; // spawning name
    bool        (*pickup)(struct edict_s *ent, struct edict_s *other);
    void        (*use)(struct edict_s *ent, const struct gitem_s *item);
    void        (*drop)(struct edict_s *ent, const struct gitem_s *item);
    void        (*weaponthink)(struct edict_s *ent);
    char        *pickup_sound;
    char        *world_model;
    int         world_model_flags;
    char        *view_model;

    // client side info
    char        *icon;
    char        *pickup_name;   // for printing on pickup
    int         count_width;    // number of digits to display by icon

    int         quantity;       // for ammo how much, for weapons how much is used per shot
    char        *ammo;          // for weapons
    int         flags;          // IT_* flags

    int         weapmodel;      // weapon model index (for weapons)

    const void  *info;
    int         tag;

    const char *const   *precaches;     // array of all models, sounds, and images this item will use
} gitem_t;

typedef struct precache_s {
    struct precache_s   *next;
    void                (*func)(void);
} precache_t;

// new game API can be used w/o protocol extensions,
// so this needs to be dynamic
#if USE_NEW_GAME_API
#define PM_TIME_SHIFT   (game.csr.extended ? 0 : 3)
#else
#define PM_TIME_SHIFT   3
#endif

//
// this structure is left intact through an entire game
// it should be initialized at dll load time, and read/written to
// the server.ssv file for savegames
//
typedef struct {
    char        helpmessage1[512];
    char        helpmessage2[512];
    int         helpchanged;    // flash F1 icon if non 0, play sound
                                // and increment only if 1, 2, or 3

    gclient_t   *clients;       // [maxclients]

    // can't store spawnpoint in level, because
    // it would get overwritten by the savegame restore
    char        spawnpoint[512];    // needed for coop respawns

    // store latched cvars here that we want to get at often
    int         maxclients;
    int         maxentities;

    // cross level triggers
    int         serverflags;

    // items
    int         num_items;

    bool        autosaved;

    cs_remap_t  csr;

    precache_t  *precaches;
} game_locals_t;

//
// this structure is cleared as each map is entered
// it is read/written to the level.sav file for savegames
//
typedef struct {
    int         framenum;
    float       time;

    char        level_name[MAX_QPATH];  // the descriptive name (Outer Base, etc)
    char        mapname[MAX_QPATH];     // the server name (base1, etc)
    char        nextmap[MAX_QPATH];     // go here when fraglimit is hit

    // intermission state
    int         intermission_framenum;  // time the intermission was started
    char        *changemap;
    int         exitintermission;
    vec3_t      intermission_origin;
    vec3_t      intermission_angle;

    edict_t     *sight_client;  // changed once each frame for coop games

    edict_t     *sight_entity;
    int         sight_entity_framenum;
    edict_t     *sound_entity;
    int         sound_entity_framenum;
    edict_t     *sound2_entity;
    int         sound2_entity_framenum;

    int         pic_health;

    int         total_secrets;
    int         found_secrets;

    int         total_goals;
    int         found_goals;

    int         total_monsters;
    int         killed_monsters;

    edict_t     *current_entity;    // entity running from G_RunFrame
    int         body_que;           // dead bodies

    int         power_cubes;        // ugly necessity for coop
} level_locals_t;

// spawn_temp_t is only used to hold entity field values that
// can be set from the editor, but aren't actually present
// in edict_t during gameplay
typedef struct {
    // world vars
    char        *sky;
    float       skyrotate;
    vec3_t      skyaxis;
    char        *nextmap;
    char        *musictrack;

    int         lip;
    int         distance;
    int         height;
    char        *noise;
    float       pausetime;
    char        *item;
    char        *gravity;

    float       crate_scale; // Compiler/map key; used only by the static crate spawn.
    int         crate_collision; // 0 entity box, 1 compiler-baked world brush.
    float       minyaw;
    float       maxyaw;
    float       minpitch;
    float       maxpitch;
} spawn_temp_t;

typedef struct {
    // fixed data
    vec3_t      start_origin;
    vec3_t      start_angles;
    vec3_t      end_origin;
    vec3_t      end_angles;

    int         sound_start;
    int         sound_middle;
    int         sound_end;

    float       accel;
    float       speed;
    float       decel;
    float       distance;

    float       wait;

    // state data
    int         state;
    vec3_t      dir;
    float       current_speed;
    float       move_speed;
    float       next_speed;
    float       remaining_distance;
    float       decel_distance;
    void        (*endfunc)(edict_t *);
} moveinfo_t;

typedef struct {
    void    (*aifunc)(edict_t *self, float dist);
    float   dist;
    void    (*thinkfunc)(edict_t *self);
} mframe_t;

typedef struct {
    int         firstframe;
    int         lastframe;
    const mframe_t  *frame;
    void        (*endfunc)(edict_t *self);
} mmove_t;

typedef struct {
    const mmove_t   *currentmove;
    int         aiflags;
    int         nextframe;
    float       scale;

    void        (*stand)(edict_t *self);
    void        (*idle)(edict_t *self);
    void        (*search)(edict_t *self);
    void        (*walk)(edict_t *self);
    void        (*run)(edict_t *self);
    void        (*dodge)(edict_t *self, edict_t *other, float eta);
    void        (*attack)(edict_t *self);
    void        (*melee)(edict_t *self);
    void        (*sight)(edict_t *self, edict_t *other);
    bool        (*checkattack)(edict_t *self);

    int         pause_framenum;
    int         attack_finished;

    vec3_t      saved_goal;
    int         search_framenum;
    int         trail_framenum;
    vec3_t      last_sighting;
    int         attack_state;
    int         lefty;
    int         idle_framenum;
    int         linkcount;

    int         power_armor_type;
    int         power_armor_power;
} monsterinfo_t;

extern  game_locals_t   game;

static inline float G_PlayerHalfWidth(void)
{
    return PM_PlayerHalfWidth(game.csr.extended);
}

extern  level_locals_t  level;
extern  game_import_t   gi;
extern  game_export_t   globals;
extern  spawn_temp_t    st;

extern  int sm_meat_index;

//extern  int jacket_armor_index;
//extern  int combat_armor_index;
//extern  int body_armor_index;

// means of death
#define MOD_UNKNOWN         0
#define MOD_BLASTER         1
#define MOD_SHOTGUN         2
#define MOD_SSHOTGUN        3
#define MOD_MACHINEGUN      4
#define MOD_CHAINGUN        5
#define MOD_GRENADE         6
#define MOD_G_SPLASH        7
#define MOD_ROCKET          8
#define MOD_R_SPLASH        9
#define MOD_HYPERBLASTER    10
#define MOD_RAILGUN         11
#define MOD_BFG_LASER       12
#define MOD_BFG_BLAST       13
#define MOD_BFG_EFFECT      14
#define MOD_HANDGRENADE     15
#define MOD_HG_SPLASH       16
#define MOD_WATER           17
#define MOD_SLIME           18
#define MOD_LAVA            19
#define MOD_CRUSH           20
#define MOD_TELEFRAG        21
#define MOD_FALLING         22
#define MOD_SUICIDE         23
#define MOD_HELD_GRENADE    24
#define MOD_EXPLOSIVE       25
#define MOD_BARREL          26
#define MOD_BOMB            27
#define MOD_EXIT            28
#define MOD_SPLASH          29
#define MOD_TARGET_LASER    30
#define MOD_TRIGGER_HURT    31
#define MOD_HIT             32
#define MOD_TARGET_BLASTER  33
#define MOD_FRIENDLY_FIRE   BIT(31)

extern  int meansOfDeath;

extern  edict_t         *g_edicts;

#define FOFS(x) offsetof(edict_t, x)
#define STOFS(x) offsetof(spawn_temp_t, x)
#define LLOFS(x) offsetof(level_locals_t, x)
#define GLOFS(x) offsetof(game_locals_t, x)
#define CLOFS(x) offsetof(gclient_t, x)

#define random()    frand()
#define crandom()   crand()

extern  cvar_t  *maxentities;
extern  cvar_t  *deathmatch;
extern  cvar_t  *coop;
extern  cvar_t  *dmflags;
extern  cvar_t  *skill;
extern  cvar_t  *fraglimit;
extern  cvar_t  *timelimit;
extern  cvar_t  *password;
extern  cvar_t  *spectator_password;
extern  cvar_t  *needpass;
extern  cvar_t  *g_select_empty;
extern  cvar_t  *dedicated;
extern  cvar_t  *aimfix;

extern  cvar_t  *filterban;

extern  cvar_t  *sv_gravity;
extern  cvar_t  *sv_maxvelocity;

extern  cvar_t  *gun_x, *gun_y, *gun_z;
extern  cvar_t  *sv_rollspeed;
extern  cvar_t  *sv_rollangle;

extern  cvar_t  *run_pitch;
extern  cvar_t  *run_roll;
extern  cvar_t  *bob_up;
extern  cvar_t  *bob_pitch;
extern  cvar_t  *bob_roll;

extern  cvar_t  *sv_cheats;
extern  cvar_t  *g_aimcheck;
extern  cvar_t  *g_cameraaimcheck;
extern  cvar_t  *g_meleetest;
extern  cvar_t  *g_meleetestguard;
extern  cvar_t  *g_meleetestpush;
extern  cvar_t  *g_meleetestalternate;
extern  cvar_t  *g_swordpreview;
extern  cvar_t  *g_swordequip;
extern  cvar_t  *g_sentinels;
extern  cvar_t  *g_progression;
extern  cvar_t  *g_rogueevade;
extern  cvar_t  *g_combatdefaults;
extern  cvar_t  *g_magerepulse;
extern  cvar_t  *g_lootbags;
extern  cvar_t  *g_meleearcdebug;

int G_MeleeTestStrike(edict_t *ent, const vec3_t eye, const vec3_t forward);
void G_MeleeTestTarget(edict_t *ent, bool clear);
void G_ClearMeleeTestTargets(edict_t *ent);
void G_UpdateMeleeDummies(void);
void G_ClearSwordPreview(edict_t *ent);
void G_SwordPreview(edict_t *ent);
void G_ClearSwordEquipment(edict_t *ent);
void G_UpdateSwordEquipment(edict_t *ent);
bool G_SwordWeaponOverride(const edict_t *ent);
void G_SelectSword(edict_t *ent, int selection);
typedef enum { SWORD_DEFENSE_NONE, SWORD_DEFENSE_BLOCK, SWORD_DEFENSE_PARRY } sword_defense_t;
typedef struct {
    bool held;
    bool parry_live;
    int raised_frame;
    int ready_frame;
    int evade_frame;
    int evade_until;
    int evade_ready_frame;
    int roll_until;
    float roll_yaw;
    int input_forward;
    int input_side;
    int repulse_ready_frame;
    bool dodge_initialized;
    int dodge_charges;
    int dodge_recharge_frame;
    bool bash_attack_released;
    int bash_window_until;
    int bash_hold_frame;
    int bash_until;
} sword_guard_t;

void G_RecordSwordGuard(edict_t *ent);
void G_ClearSwordGuard(edict_t *ent);
bool G_RogueEvading(const edict_t *ent);
void G_UpdateClassDefense(edict_t *ent);
bool G_RogueRolling(const edict_t *ent);
bool G_RepelSentinel(edict_t *ent);
sword_defense_t G_CheckSwordGuard(edict_t *ent, const vec3_t attacker);
void G_DropSentinelLoot(edict_t *target);
void G_UpdateSupplies(void);
void G_SuppliesCommand(edict_t *ent);
void G_StorageCommand(edict_t *ent);
void G_SetWorldFlag(edict_t *self, edict_t *other, edict_t *activator);
void G_CheckWorldFlag(edict_t *self, edict_t *other, edict_t *activator);
void SP_target_heathen_flag(edict_t *ent);
void SP_target_heathen_gate(edict_t *ent);
void G_ReadNoteCommand(edict_t *ent);
void G_ActivateActionCommand(edict_t *ent);
void SP_misc_heathen_action(edict_t *ent);
void SP_misc_heathen_storage(edict_t *ent);
void SP_misc_heathen_note(edict_t *ent);
void G_UpdateSentinels(void);
void G_ResetSentinel(edict_t *ent);
void G_ClearSentinels(edict_t *ent);
void G_SentinelEncounter(edict_t *ent, bool clear);
// Authored sentinel is hidden/nonsolid until a target activates it.
#define SF_SENTINEL_DORMANT 1
void G_ActivateSentinel(edict_t *self, edict_t *other, edict_t *activator);
void SP_monster_heathen_sentinel(edict_t *ent);
void G_StartSwordPractice(edict_t *ent);
void G_StopSwordPractice(edict_t *ent);
void G_UpdateSwordPractice(edict_t *ent);
bool G_StartMeleeTest(edict_t *ent, const vec3_t forward);
void G_UpdateMeleeTest(edict_t *ent);
void G_CancelMeleeTest(edict_t *ent);
void SP_misc_heathen_dummy(edict_t *ent);
// Reserved compiler-output stamp; never set manually in source maps.
#define SF_CRATE_BAKED_HULL 1
void SP_misc_heathen_crate(edict_t *ent);
void G_RestoreCrateScale(edict_t *ent);
extern  cvar_t  *g_posecheck;
extern  cvar_t  *g_posebroadcast;
extern  cvar_t  *maxclients;
extern  cvar_t  *maxspectators;

extern  cvar_t  *flood_msgs;
extern  cvar_t  *flood_persecond;
extern  cvar_t  *flood_waitdelay;

extern  cvar_t  *sv_maplist;

extern  cvar_t  *sv_features;

#define world   (&g_edicts[0])

// item spawnflags
#define ITEM_TRIGGER_SPAWN      BIT(0)
#define ITEM_NO_TOUCH           BIT(1)
// 6 bits reserved for editor flags
// 8 bits used as power cube id bits for coop games
#define DROPPED_ITEM            BIT(16)
#define DROPPED_PLAYER_ITEM     BIT(17)
#define ITEM_TARGETS_USED       BIT(18)

//
// fields are needed for spawning from the entity string
// and saving / loading games
//
typedef enum {
    F_BAD,
    F_BYTE,
    F_SHORT,
    F_INT,
    F_BOOL,
    F_FLOAT,
    F_LSTRING,          // string on disk, pointer in memory, TAG_LEVEL
    F_GSTRING,          // string on disk, pointer in memory, TAG_GAME
    F_ZSTRING,          // string on disk, string in memory
    F_VECTOR,
    F_ANGLEHACK,
    F_EDICT,            // index on disk, pointer in memory
    F_ITEM,             // index on disk, pointer in memory
    F_CLIENT,           // index on disk, pointer in memory
    F_FUNCTION,
    F_POINTER,
    F_IGNORE
} fieldtype_t;

extern const gitem_t    itemlist[];

//
// g_cmds.c
//
void Cmd_Help_f(edict_t *ent);
void Cmd_Score_f(edict_t *ent);
void ClientCommand(edict_t *ent);

//
// g_items.c
//
void PrecacheItem(const gitem_t *it);
void InitItems(void);
void SetItemNames(void);
const gitem_t *FindItem(const char *pickup_name);
const gitem_t *FindItemByClassname(const char *classname);
#define ITEM_INDEX(x) ((x)-itemlist)
edict_t *Drop_Item(edict_t *ent, const gitem_t *item);
void SetRespawn(edict_t *ent, float delay);
void ChangeWeapon(edict_t *ent);
void SpawnItem(edict_t *ent, const gitem_t *item);
void Think_Weapon(edict_t *ent);
int ArmorIndex(edict_t *ent);
int PowerArmorType(edict_t *ent);
const gitem_t *GetItemByIndex(int index);
bool Add_Ammo(edict_t *ent, const gitem_t *item, int count);
void Touch_Item(edict_t *ent, edict_t *other, cplane_t *plane, csurface_t *surf);

//
// g_utils.c
//
bool    KillBox(edict_t *ent);
void    G_ProjectSource(const vec3_t point, const vec3_t distance, const vec3_t forward, const vec3_t right, vec3_t result);
edict_t *G_Find(edict_t *from, int fieldofs, char *match);
edict_t *findradius(edict_t *from, vec3_t org, float rad);
edict_t *G_PickTarget(char *targetname);
void    G_UseTargets(edict_t *ent, edict_t *activator);
void    G_SetMovedir(vec3_t angles, vec3_t movedir);

void    G_InitEdict(edict_t *e);
edict_t *G_Spawn(void);
void    G_FreeEdict(edict_t *e);

void    G_TouchTriggers(edict_t *ent);

char    *G_CopyString(char *in);

float vectoyaw(vec3_t vec);
void vectoangles(vec3_t vec, vec3_t angles);

//
// g_combat.c
//
bool OnSameTeam(edict_t *ent1, edict_t *ent2);
bool CanDamage(edict_t *targ, edict_t *inflictor);
void T_Damage(edict_t *targ, edict_t *inflictor, edict_t *attacker, const vec3_t dir, vec3_t point, const vec3_t normal, int damage, int knockback, int dflags, int mod);
void T_RadiusDamage(edict_t *inflictor, edict_t *attacker, float damage, edict_t *ignore, float radius, int mod);

// damage flags
#define DAMAGE_RADIUS           BIT(0)  // damage was indirect
#define DAMAGE_NO_ARMOR         BIT(1)  // armour does not protect from this damage
#define DAMAGE_ENERGY           BIT(2)  // damage is from an energy based weapon
#define DAMAGE_NO_KNOCKBACK     BIT(3)  // do not affect velocity, just view angles
#define DAMAGE_BULLET           BIT(4)  // damage is from a bullet (used for ricochets)
#define DAMAGE_NO_PROTECTION    BIT(5)  // armor, shields, invulnerability, and godmode have no effect

#define DEFAULT_BULLET_HSPREAD  300
#define DEFAULT_BULLET_VSPREAD  500
#define DEFAULT_SHOTGUN_HSPREAD 1000
#define DEFAULT_SHOTGUN_VSPREAD 500
#define DEFAULT_DEATHMATCH_SHOTGUN_COUNT    12
#define DEFAULT_SHOTGUN_COUNT   12
#define DEFAULT_SSHOTGUN_COUNT  20

//
// g_monster.c
//
void monster_fire_bullet(edict_t *self, vec3_t start, vec3_t dir, int damage, int kick, int hspread, int vspread, int flashtype);
void monster_fire_shotgun(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int kick, int hspread, int vspread, int count, int flashtype);
void monster_fire_blaster(edict_t *self, vec3_t start, vec3_t dir, int damage, int speed, int flashtype, int effect);
void monster_fire_grenade(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int speed, int flashtype);
void monster_fire_rocket(edict_t *self, vec3_t start, vec3_t dir, int damage, int speed, int flashtype);
void monster_fire_railgun(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int kick, int flashtype);
void monster_fire_bfg(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int speed, int kick, float damage_radius, int flashtype);
void M_droptofloor(edict_t *ent);
void monster_think(edict_t *self);
void walkmonster_start(edict_t *self);
void swimmonster_start(edict_t *self);
void flymonster_start(edict_t *self);
void AttackFinished(edict_t *self, float time);
void monster_death_use(edict_t *self);
void M_CatagorizePosition(edict_t *ent);
bool M_CheckAttack(edict_t *self);
void M_FlyCheck(edict_t *self);
void M_CheckGround(edict_t *ent);

//
// g_misc.c
//
void ThrowHead(edict_t *self, char *gibname, int damage, int type);
void ThrowClientHead(edict_t *self, int damage);
void ThrowGib(edict_t *self, char *gibname, int damage, int type);
void BecomeExplosion1(edict_t *self);

#define CLOCK_MESSAGE_SIZE  16
void func_clock_think(edict_t *self);
void func_clock_use(edict_t *self, edict_t *other, edict_t *activator);

//
// g_ai.c
//
void AI_SetSightClient(void);

void ai_stand(edict_t *self, float dist);
void ai_move(edict_t *self, float dist);
void ai_walk(edict_t *self, float dist);
void ai_turn(edict_t *self, float dist);
void ai_run(edict_t *self, float dist);
void ai_charge(edict_t *self, float dist);
int range(edict_t *self, edict_t *other);

bool FindTarget(edict_t *self);
void FoundTarget(edict_t *self);
bool infront(edict_t *self, edict_t *other);
bool visible(edict_t *self, edict_t *other);
bool FacingIdeal(edict_t *self);

//
// g_weapon.c
//
void ThrowDebris(edict_t *self, char *modelname, float speed, vec3_t origin);
bool fire_hit(edict_t *self, vec3_t aim, int damage, int kick);
void fire_bullet(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int kick, int hspread, int vspread, int mod);
void fire_shotgun(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int kick, int hspread, int vspread, int count, int mod);
void fire_blaster(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int speed, int effect, bool hyper);
void fire_grenade(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int speed, float timer, float damage_radius);
void fire_grenade2(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int speed, float timer, float damage_radius, bool held);
void fire_rocket(edict_t *self, vec3_t start, vec3_t dir, int damage, int speed, float damage_radius, int radius_damage);
void fire_rail(edict_t *self, vec3_t start, vec3_t aimdir, int damage, int kick);
void fire_bfg(edict_t *self, vec3_t start, vec3_t dir, int damage, int speed, float damage_radius);

//
// p_trail.c
//
void PlayerTrail_Init(void);
void PlayerTrail_Add(vec3_t spot);
void PlayerTrail_New(vec3_t spot);
edict_t *PlayerTrail_PickFirst(edict_t *self);
edict_t *PlayerTrail_PickNext(edict_t *self);
edict_t *PlayerTrail_LastSpot(void);

//
// p_client.c
//
void respawn(edict_t *self);
void InitBodyQue(void);
void ClientBeginServerFrame(edict_t *ent);
void ClientBegin(edict_t *ent);
qboolean ClientConnect(edict_t *ent, char *userinfo);
void ClientDisconnect(edict_t *ent);
void ClientThink(edict_t *ent, usercmd_t *ucmd);
void ClientUserinfoChanged(edict_t *ent, char *userinfo);
void SaveClientData(void);
void FetchClientEntData(edict_t *ent);
void player_pain(edict_t *self, edict_t *other, float kick, int damage);
void player_die(edict_t *self, edict_t *inflictor, edict_t *attacker, int damage, vec3_t point);

//
// g_svcmds.c
//
void ServerCommand(void);
bool SV_FilterPacket(char *from);

//
// p_view.c
//
void ClientEndServerFrame(edict_t *ent);

//
// p_hud.c
//
void MoveClientToIntermission(edict_t *client);
void BeginIntermission(edict_t *targ);
void G_SetStats(edict_t *ent);
void G_SetSpectatorStats(edict_t *ent);
void G_CheckChaseStats(edict_t *ent);
void ValidateSelectedItem(edict_t *ent);
void DeathmatchScoreboardMessage(edict_t *client, edict_t *killer);

//
// p_weapon.c
//
void PlayerNoise(edict_t *who, vec3_t where, int type);

//
// m_move.c
//
bool M_CheckBottom(edict_t *ent);
bool M_walkmove(edict_t *ent, float yaw, float dist);
void M_MoveToGoal(edict_t *ent, float dist);
void M_ChangeYaw(edict_t *ent);

//
// g_phys.c
//
void G_RunEntity(edict_t *ent);

//
// g_chase.c
//
void UpdateChaseCam(edict_t *ent);
void ChaseNext(edict_t *ent);
void ChasePrev(edict_t *ent);
void GetChaseTarget(edict_t *ent);

//
// g_spawn.c
//
void G_AddPrecache(void (*func)(void));
void G_RefreshPrecaches(void);
void ED_CallSpawn(edict_t *ent);
void SpawnEntities(const char *mapname, const char *entities, const char *spawnpoint);

//
// g_save.c
//
void WriteGame(const char *filename, qboolean autosave);
void ReadGame(const char *filename);
void WriteLevel(const char *filename);
void ReadLevel(const char *filename);

//============================================================================

// client_t->anim_priority
#define ANIM_BASIC      0       // stand / run
#define ANIM_WAVE       1
#define ANIM_JUMP       2
#define ANIM_PAIN       3
#define ANIM_ATTACK     4
#define ANIM_DEATH      5
#define ANIM_REVERSE    6

#define HEATHEN_DRAUGHT_CAP 9

#define CHARACTER_MAX_LEVEL 10
#define CHARACTER_MAX_XP 4500
typedef struct {
    int class_id; // 1 Warrior, 2 Rogue, 3 Mage; no userinfo authority.
    int xp;       // Cumulative prototype level only; no temporary stat ranks.
} heathen_character_t;

void G_ValidateCharacter(heathen_character_t *character);
int G_CharacterLevel(const heathen_character_t *character);
void G_UpdateCharacter(edict_t *ent);
void G_UpdateMageResources(edict_t *ent);
void G_CharacterCommand(edict_t *ent);
void G_CharacterKilled(edict_t *target, edict_t *attacker);

// client data that stays across multiple level loads
typedef struct {
    char        userinfo[MAX_INFO_STRING];
    char        netname[16];
    int         hand;

    heathen_character_t character; // Host-save/session persistence, not an account.
    mage_resources_t mage_resources;
    int healing_draughts; // Separate bounded inventory; not stock ammo/item slots.

    bool        connected;  // a loadgame will leave valid entities that
                            // just don't have a connection yet

    // values saved and restored from edicts when changing levels
    int         health;
    int         max_health;
    int         savedFlags;

    int         selected_item;
    int         inventory[MAX_ITEMS];

    // ammo capacities
    int         max_bullets;
    int         max_shells;
    int         max_rockets;
    int         max_grenades;
    int         max_cells;
    int         max_slugs;

    const gitem_t   *weapon;
    const gitem_t   *lastweapon;

    int         power_cubes;    // used for tracking the cubes in coop games
    int         score;          // for calculating total unit score in coop games

    int         game_helpchanged;
    int         helpchanged;

    bool        spectator;      // client is a spectator
} client_persistant_t;

// client data that stays across deathmatch respawns
typedef struct {
    client_persistant_t coop_respawn;   // what to set client->pers to on a respawn
    int         enterframe;         // level.framenum the client entered the game
    int         score;              // frags, etc
    vec3_t      cmd_angles;         // angles sent over in the last command

    bool        spectator;          // client is a spectator
} client_respawn_t;

// this structure is cleared on each PutClientInServer(),
// except for 'client->pers'
// Transient server pose baseline; deliberately not a snapshot/savegame field.
// This does not replace s.angles (aim-facing) or the current animation contract.
typedef struct {
    bool        valid;
    bool        moving;
    bool        grounded;
    bool        crouched;
    float       aim_yaw;
    float       lower_yaw;
    float       speed;
    int         bank;
    int         frame;
    int         spawn_frame;
    vec3_t      origin;
} server_pose_t;

// Private server-tick training attack. Slot IDs are conservative per-swing
// deduplication: even a replacement dummy in the same slot is not hit twice.
typedef struct {
    bool        active;
    bool        defense_cancelled; // Animation only: movement/attack lock remains.
    int         weapon_selection; // Accepted definition, immutable during the swing.
    int         start_frame;
    int         last_frame;
    int         spawn_frame;
    vec3_t      direction;
    vec3_t      origin;
    int         hit_numbers[9];
    int         hit_count; // Unique contacts, including blocks.
    int         blocked_count;
    bool        alternating; // Snapshotted at request, not a network aim field.
    bool        reverse;
} melee_test_attack_t;

// Existing dummy style field marks runtime practice fixtures for load cleanup.
#define SWORD_PRACTICE_STYLE 0x4850

typedef struct {
    bool active;
    bool waiting;
    bool blocked_notice;
    int retry_frame;
    int spawn_frame;
    vec3_t anchor;
    float yaw;
} sword_practice_t;

struct gclient_s {
    // known to server
    player_state_t  ps;             // communicated by server to clients
    int             ping;

    // private to game
    client_persistant_t pers;
    client_respawn_t    resp;
    pmove_state_t       old_pmove;  // for detecting out-of-pmove changes

    bool        showscores;         // set layout stat
    bool        showinventory;      // set layout stat
    bool        showhelp;
    bool        showhelpicon;

    int         ammo_index;

    int         buttons;
    int         oldbuttons;
    int         latched_buttons;

    bool        weapon_thunk;

    const gitem_t   *newweapon;

    // sum up damage over an entire frame, so
    // shotgun blasts give a single big kick
    int         damage_armor;       // damage absorbed by armor
    int         damage_parmor;      // damage absorbed by power armor
    int         damage_blood;       // damage taken out of health
    int         damage_knockback;   // impact damage
    vec3_t      damage_from;        // origin for vector calculation

    float       killer_yaw;         // when dead, look at killer

    weaponstate_t   weaponstate;
    vec3_t      kick_angles;    // weapon kicks
    vec3_t      kick_origin;
    float       v_dmg_roll, v_dmg_pitch, v_dmg_time;    // damage kicks
    float       fall_time, fall_value;      // for view drop on fall
    float       damage_alpha;
    float       bonus_alpha;
    vec3_t      damage_blend;
    vec3_t      v_angle;            // aiming direction
    float       bobtime;            // so off-ground doesn't change it
    vec3_t      oldviewangles;
    vec3_t      oldvelocity;

    int         next_drown_framenum;
    int         old_waterlevel;
    int         breather_sound;

    int         machinegun_shots;   // for weapon raising

    // animation vars
    int         anim_end;
    int         anim_priority;
    bool        anim_duck;
    bool        anim_run;

    // powerup timers
    int         quad_framenum;
    int         invincible_framenum;
    int         breather_framenum;
    int         enviro_framenum;

    bool        grenade_blew_up;
    int         grenade_framenum;
    int         silencer_shots;
    int         weapon_sound;

    int         pickup_msg_framenum;

#define FLOOD_MSGS  10

    float       flood_locktill;             // locked from talking
    float       flood_when[FLOOD_MSGS];     // when messages were said
    int         flood_whenhead;             // head pointer for when said

    int         respawn_framenum;   // can respawn when time > this

    edict_t     *chase_target;      // player we are chasing
    bool        update_chase;       // need to update chase info?

    bool sword_initialized; // Explicit equipment choice suppresses auto-equip.
    // Free, deliberately unsaved gameplay selections, not final skill ownership.
    struct {
        int defender;   // 0 block only, 1 Parry, 2 Parry + Shield Bash.
        int acrobatics; // 0 locked, 1..3 charge/i-frame test tiers.
    } skill_trial;
    sword_guard_t sword_guard; // Transient usercmd-driven frontal defense.
    sword_practice_t sword_practice; // Transient session, never serialized.
    int mage_resource_tick; // Transient server-frame schedule, never offline catch-up.
    sword_equipment_t sword_selection; // Transient override, not inventory.
    melee_test_attack_t melee_attack;
    bool        melee_next_reverse; // Completed timed sweeps alternate when opted in.
    bool        melee_swung; // Temporary dummy-only test cooldown, never saved.
    int         melee_swing_frame;
    bool        cameraaim_reported; // Diagnostic cooldown only, never saved.
    int         cameraaim_report_frame;
    bool        pose_subscribed; // Private updated-client capability, never saved.
    server_pose_t pose;
    bool        pose_reported;
    int         pose_report_frame;
};

// Central-update AI, deliberately transient: loads restart in a safe idle.
#define SENTINEL_RUNTIME_STYLE 0x4853
typedef enum { SENTINEL_IDLE, SENTINEL_WINDUP, SENTINEL_RECOVER, SENTINEL_STAGGER } sentinel_phase_t;
typedef struct {
    sentinel_phase_t phase;
    int phase_frame;
    int last_frame;
    int target_spawn;
    int owner_spawn;
    vec3_t home;
    vec3_t direction;
} sentinel_state_t;

struct edict_s {
    entity_state_t  s;
    struct gclient_s    *client;    // NULL if not a player
                                    // the server expects the first part
                                    // of gclient_s to be a player_state_t
                                    // but the rest of it is opaque

    qboolean    inuse;
    int         linkcount;

    // FIXME: move these fields to a server private sv_entity_t
    list_t      area;               // linked to a division node or leaf

    int         num_clusters;       // if -1, use headnode instead
    int         clusternums[MAX_ENT_CLUSTERS];
    int         headnode;           // unused if num_clusters != -1
    int         areanum, areanum2;

    //================================

    int         svflags;
    vec3_t      mins, maxs;
    vec3_t      absmin, absmax, size;
    solid_t     solid;
    int         clipmask;
    edict_t     *owner;

    //================================

    entity_state_extension_t    x;

    // DO NOT MODIFY ANYTHING ABOVE THIS, THE SERVER
    // EXPECTS THE FIELDS IN THAT ORDER!

    //================================
    int         movetype;
    int         flags;

    char        *model;
    float       freetime;           // sv.time when the object was freed

    //
    // only used locally in game, not by server
    //
    char        *message;
    char        *classname;
    int         spawnflags;

    int         timestamp;

    float       angle;          // set in qe3, -1 = up, -2 = down
    char        *target;
    char        *targetname;
    char        *killtarget;
    char        *team;
    char        *pathtarget;
    char        *deathtarget;
    char        *combattarget;
    edict_t     *target_ent;

    float       speed, accel, decel;
    vec3_t      movedir;
    vec3_t      pos1, pos2;

    vec3_t      velocity;
    vec3_t      avelocity;
    int         mass;
    int         air_finished_framenum;
    float       gravity;        // per entity gravity multiplier (1.0 is normal)
                                // use for lowgrav artifact, flares

    edict_t     *goalentity;
    edict_t     *movetarget;
    float       yaw_speed;
    float       ideal_yaw;

    int         nextthink;
    void        (*prethink)(edict_t *ent);
    void        (*think)(edict_t *self);
    void        (*blocked)(edict_t *self, edict_t *other);         // move to moveinfo?
    void        (*touch)(edict_t *self, edict_t *other, cplane_t *plane, csurface_t *surf);
    void        (*use)(edict_t *self, edict_t *other, edict_t *activator);
    void        (*pain)(edict_t *self, edict_t *other, float kick, int damage);
    void        (*die)(edict_t *self, edict_t *inflictor, edict_t *attacker, int damage, vec3_t point);

    int         touch_debounce_framenum;        // are all these legit?  do we need more/less of them?
    int         pain_debounce_framenum;
    int         damage_debounce_framenum;
    int         fly_sound_debounce_framenum;    // move to clientinfo
    int         last_move_framenum;

    sentinel_state_t sentinel;
    int         health;
    int         max_health;
    int         gib_health;
    int         deadflag;
    int         show_hostile;

    int         powerarmor_framenum;

    char        *map;           // target_changelevel

    int         viewheight;     // height above origin where eyesight is determined
    int         takedamage;
    int         dmg;
    int         radius_dmg;
    float       dmg_radius;
    int         sounds;         // make this a spawntemp var?
    int         count;

    edict_t     *chain;
    edict_t     *enemy;
    edict_t     *oldenemy;
    edict_t     *activator;
    edict_t     *groundentity;
    int         groundentity_linkcount;
    edict_t     *teamchain;
    edict_t     *teammaster;

    edict_t     *mynoise;       // can go in client only
    edict_t     *mynoise2;

    int         noise_index;
    int         noise_index2;
    float       volume;
    float       attenuation;

    // timing variables
    float       wait;
    float       delay;          // before firing targets
    float       random;

    int         last_sound_framenum;

    int         watertype;
    int         waterlevel;

    vec3_t      move_origin;
    vec3_t      move_angles;

    // move this to clientinfo?
    int         light_level;

    int         style;          // also used as areaportal number

    const gitem_t   *item;      // for bonus items

    // common data blocks
    moveinfo_t      moveinfo;
    monsterinfo_t   monsterinfo;
};

// Also used before relinking a player restored from an older save. Only XY
// changes: preserve standing/crouched/dead height, viewheight and pmove state.
static inline void G_SetPlayerHorizontalBounds(edict_t *ent)
{
    float half_width = G_PlayerHalfWidth();

    ent->mins[0] = ent->mins[1] = -half_width;
    ent->maxs[0] = ent->maxs[1] = half_width;
}
