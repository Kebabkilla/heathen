/* Test-only native engine adapter. Never shipped/staged. GPL-2.0-or-later.
 * Seed supplies only in this fixture, then exercise real storage commands and
 * the complete engine WriteGame/WriteLevel/ReadGame/ReadLevel pipeline. */
#include "../src/game/g_local.h"
#include <dlfcn.h>
#include <assert.h>
static game_export_t *base,out;
static game_import_t eng;
static bool override;
static const char *action;
static int argc_test(void){return override?2:eng.argc();}
static char *argv_test(int i){return override?(char *)(i==0?"storage":i==1?action:""):eng.argv(i);}
static edict_t *find_chest(void){for(int i=5;i<base->num_edicts;i++){edict_t *e=(void *)((char *)base->edicts+i*base->edict_size);if(e->inuse && e->classname && !strcmp(e->classname,"misc_heathen_storage"))return e;}return NULL;}
static void sync_out(void){out.edicts=base->edicts;out.num_edicts=base->num_edicts;out.max_edicts=base->max_edicts;}
static void report(const char *label){edict_t *e=find_chest();eng.dprintf("STORAGE_TEST %s chest=%d carry=%d\n",label,e?e->count:-1,base->edicts[1].client?base->edicts[1].client->pers.healing_draughts:-1);}
static void spawn(const char *a,const char *b,const char *c){base->SpawnEntities(a,b,c);sync_out();report("fresh spawn");}
static void init(void){base->Init();sync_out();}
static void readgame(const char *p){base->ReadGame(p);sync_out();}
static void readlevel(const char *p){base->ReadLevel(p);sync_out();report("ReadLevel");}
static void writelevel(const char *p){report("WriteLevel");base->WriteLevel(p);}
static void frame(void){base->RunFrame();sync_out();}
static void command(void){
 const char *cmd=eng.argv(1);
 if(!strcmp(cmd,"storage_fixture_deposit") || !strcmp(cmd,"storage_fixture_take")){
  edict_t *e=find_chest(),*p=&base->edicts[1];assert(e && p->client);
  p->inuse=true;p->health=p->max_health=100;p->solid=SOLID_BBOX;p->viewheight=22;
  VectorCopy(e->s.origin,p->s.origin);p->s.origin[1]-=64;p->s.origin[2]+=24;
  VectorSet(p->mins,-12,-12,-24);VectorSet(p->maxs,12,12,32);
  p->client->pers.connected=true;p->client->ps.pmove.pm_type=PM_NORMAL;
  if(!strcmp(cmd,"storage_fixture_deposit"))p->client->pers.healing_draughts=2;
  eng.linkentity(p);action=!strcmp(cmd,"storage_fixture_deposit")?"deposit":"take";
  override=true;base->ClientCommand(p);override=false;
  eng.unlinkentity(p);p->inuse=false;report("transfer");return;
 }
 if(!strcmp(cmd,"storage_fixture_inspect")){report("inspect");return;}
 base->ServerCommand();
}
q_exported game_export_t *GetGameAPI(game_import_t *imports){
 eng=*imports;game_import_t gi=*imports;gi.argc=argc_test;gi.argv=argv_test;
 void *h=dlopen(getenv("HEATHEN_TEST_GAME"),RTLD_NOW|RTLD_LOCAL);if(!h){fprintf(stderr,"%s\n",dlerror());abort();}
 game_export_t *(*get)(game_import_t *)=dlsym(h,"GetGameAPI");assert(get);base=get(&gi);out=*base;
 out.Init=init;out.SpawnEntities=spawn;out.ReadGame=readgame;out.ReadLevel=readlevel;out.WriteLevel=writelevel;out.RunFrame=frame;out.ServerCommand=command;
 return &out;
}
