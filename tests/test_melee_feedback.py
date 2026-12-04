"""Cosmetic blade trails and server-confirmed hit flashes; no new hit authority."""
from pathlib import Path
import shutil
import unittest

from test_camera_shoulder import extract_function
import test_player_collision
import test_sentinel

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('cc'), 'Requires C compiler')
class MeleeFeedbackTests(unittest.TestCase):
    compile_run = test_player_collision.PlayerCollisionTests.compile_run

    def cosmetic_harness(self):
        source = '''#include "shared/shared.h"
#include "refresh/refresh.h"
#include <assert.h>
typedef struct {int modelindex,frame;} centity_state_t;
typedef struct {
 int melee_samples;int melee_times[6];vec3_t melee_tips[6],melee_mids[6];
 int64_t melee_flash_until;
} centity_t;
static struct {char gamedir[16];int time;struct {int models,max_models;} csr;
 const char *configstrings[4];} cl;
static int r_numentities,added;
static entity_t draws[128];
static bool valid_bounds=true;
static vec3_t model_mins={-3,-1,-6},model_maxs={3,1,34};
bool R_ModelBounds(qhandle_t model,vec3_t mins,vec3_t maxs) {
 assert(model==7);VectorCopy(model_mins,mins);VectorCopy(model_maxs,maxs);return valid_bounds;
}
void V_AddEntity(const entity_t *draw) {assert(added<128);draws[added++]=*draw;r_numentities++;}
static void setup(void) {
 memset(&cl,0,sizeof(cl));strcpy(cl.gamedir,"mygame");cl.csr.max_models=4;
 cl.configstrings[1]="models/heathen_sword/model.md2";
 cl.configstrings[2]="models/heathen_axe/model.md2";
 cl.configstrings[3]="models/heathen_shield/model.md2";
 added=r_numentities=0;valid_bounds=true;model_maxs[2]=34;
}
'''
        shared = (ROOT/'src/shared/shared.c').read_text()
        for signature in ('void AngleVectors(', 'int Q_strcasecmp('):
            source += extract_function(shared, signature)+'\n'
        entities = (ROOT/'src/client/entities.c').read_text()
        for signature in ('static void CL_AddMeleeSwoosh(', 'static void CL_AddMeleeHitFlash('):
            source += extract_function(entities, signature)+'\n'
        return source

    def test_final_blade_transform_fade_decimation_limits_and_recovery_cleanup(self):
        source = self.cosmetic_harness()+r'''
int main(void) {
 setup();entity_t draw={.model=7};VectorSet(draw.origin,10,20,30);
 VectorSet(draw.angles,80,45,0);centity_state_t state={.modelindex=1,.frame=1};
 centity_t cent={0};int budget=96;
 CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);
 assert(cent.melee_samples==1 && !added);
 vec3_t up,tip,mid;AngleVectors(draw.angles,NULL,NULL,up);
 VectorMA(draw.origin,34*.95f,up,tip);VectorMA(draw.origin,34*.45f,up,mid);
 assert(Distance(tip,cent.melee_tips[0])<.001f && Distance(mid,cent.melee_mids[0])<.001f);
 cl.time=16;draw.angles[YAW]+=10;CL_AddMeleeSwoosh(&draw,&state,&cent,1,.5f,&budget);
 assert(cent.melee_samples==2 && added==2 && budget==94);
 assert(draws[0].flags==(RF_BEAM|RF_TRANSLUCENT) && draws[0].skinnum==-1 && draws[0].frame==2);
 assert(Distance(draws[0].oldorigin,tip)<.001f && Distance(draws[1].oldorigin,mid)<.001f);
 assert(draws[0].alpha>0 && draws[0].alpha<.275f && draws[1].alpha==draws[0].alpha*.5f);
 assert(draw.model==7 && state.frame==1); // No model/state mutation.
 CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(cent.melee_samples==2);
 cl.time=20;draw.angles[YAW]+=1;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);
 assert(cent.melee_samples==2); // At most one new sample per 12 ms.
 for(int i=0;i<30;i++) {
  cl.time+=16;draw.angles[YAW]+=5;added=0;
  CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);
  assert(cent.melee_samples<=6 && added<=10 && budget>=0);
 }
 added=0;budget=1;cl.time+=16;draw.angles[YAW]+=5;
 CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(!added && budget==1);
 budget=96;r_numentities=MAX_ENTITIES-128;
 CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(!added);
 r_numentities=0;cl.time+=101;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);
 assert(cent.melee_samples==1); // Stale observation cannot bridge a gap.
 cl.time-=1000;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(cent.melee_samples==1);
 draw.origin[0]+=1000;cl.time+=16;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);
 assert(cent.melee_samples==1); // No teleport streak.
 state.frame=0;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(!cent.melee_samples);
 state.frame=2;CL_AddMeleeSwoosh(&draw,&state,&cent,1,1,&budget);assert(!cent.melee_samples);
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_sword_and_axe_only_no_shields_previews_invalid_bounds_or_hidden_owners(self):
        source = self.cosmetic_harness()+r'''
int main(void) {
 for(int failure=0;failure<10;failure++) {
  setup();centity_t cent={0};entity_t draw={.model=7};centity_state_t state={.modelindex=1,.frame=1};
  int owner=1,budget=96;float alpha=1;
  switch(failure) {
   case 0:state.modelindex=3;break;case 1:owner=0;break;case 2:owner=MAX_CLIENTS+1;break;
   case 3:valid_bounds=false;break;case 4:model_maxs[2]=NAN;break;case 5:draw.origin[0]=INFINITY;break;
   case 6:alpha=0;break;case 7:alpha=NAN;break;case 8:strcpy(cl.gamedir,"other");break;
   case 9:state.modelindex=4;break;
  }
  CL_AddMeleeSwoosh(&draw,&state,&cent,owner,alpha,&budget);
  assert(!cent.melee_samples && !added);
 }
 setup();centity_t cent={0};entity_t draw={.model=7};centity_state_t axe={.modelindex=2,.frame=1};int budget=96;
 CL_AddMeleeSwoosh(&draw,&axe,&cent,2,1,&budget);assert(cent.melee_samples==1);
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_brief_hit_flash_copies_draw_and_preserves_underlying_windup_shell(self):
        source = self.cosmetic_harness()+r'''
int main(void) {
 setup();entity_t draw={.model=7,.flags=RF_SHELL_RED,.frame=46,.alpha=1};
 centity_t cent={0};CL_AddMeleeHitFlash(&draw,&cent,1);assert(!added);
 cl.time=1000;cent.melee_flash_until=1150;CL_AddMeleeHitFlash(&draw,&cent,.5f);
 assert(added==1 && draws[0].alpha==.275f && draws[0].frame==46 && draws[0].model==7);
 assert(draws[0].flags==(RF_TRANSLUCENT|RF_SHELL_RED|RF_SHELL_GREEN|RF_SHELL_BLUE));
 assert(draw.flags==RF_SHELL_RED && draw.alpha==1); // No permanent fullbright/state override.
 cl.time=1100;CL_AddMeleeHitFlash(&draw,&cent,.5f);assert(added==2 && draws[1].alpha<draws[0].alpha);
 cl.time=1150;CL_AddMeleeHitFlash(&draw,&cent,1);assert(added==2);
 cl.time=999;CL_AddMeleeHitFlash(&draw,&cent,1);assert(added==2); // Time rewind guard.
 cl.time=1000;strcpy(cl.gamedir,"other");CL_AddMeleeHitFlash(&draw,&cent,1);assert(added==2);
 strcpy(cl.gamedir,"mygame");r_numentities=MAX_ENTITIES-64;
 CL_AddMeleeHitFlash(&draw,&cent,1);assert(added==2);
 return 0;
}
'''
        self.compile_run(source, client=True)

    def test_actual_server_damage_sets_event_only_on_hp_loss_not_block_miss_or_immune(self):
        source = test_sentinel.sentinel_harness().split('int main(void)')[0]
        source = source.replace('target->health -= damage;', 'if (!(target->flags & FL_GODMODE)) target->health -= damage;')
        source += r'''
int main(void) {
 _Static_assert(EV_LADDER_STEP==9 && EV_HEATHEN_MELEE_HIT==10,"Preserve existing event IDs");
 vec3_t eye={60,0,22},direction={-1,0,0};
 reset();edict_t *enemy=spawn();sword_contact=enemy;
 assert(G_MeleeTestStrike(&edicts[1],eye,direction)==1);
 assert(enemy->health==125 && enemy->s.event==EV_HEATHEN_MELEE_HIT && enemy_damage==1);
 assert(!enemy->s.renderfx && !enemy->s.effects); // Existing AI owns state shells.
 enemy->s.event=0;enemy->flags|=FL_GODMODE;
 G_MeleeTestStrike(&edicts[1],eye,direction);assert(enemy->health==125 && !enemy->s.event);
 enemy->flags&=~FL_GODMODE;enemy->classname="misc_heathen_dummy";enemy->s.angles[YAW]=0;guard.value=1;
 G_MeleeTestStrike(&edicts[1],eye,direction);assert(enemy->health==125 && !enemy->s.event);
 guard.value=0;sword_contact=NULL;G_MeleeTestStrike(&edicts[1],eye,direction);assert(!enemy->s.event);
 sword_contact=&edicts[2];G_MeleeTestStrike(&edicts[1],eye,direction);
 assert(edicts[2].health==100 && !edicts[2].s.event);
 sword_contact=enemy;enemy->health=25;G_MeleeTestStrike(&edicts[1],eye,direction);
 assert(!enemy->inuse && !enemy->s.event); // Freed/reused edict cannot inherit hit state.
 return 0;
}
'''
        self.compile_run(source)
        # Also execute the actual T_Damage integration harness with the event assertion.
        def compile_damage(code, client=False):
            code = code.replace('if(i<5)assert(e->health==125-25*i);',
                                'if(i<5){assert(e->health==125-25*i);assert(e->s.event==EV_HEATHEN_MELEE_HIT);}')
            self.compile_run(code)
        test = test_sentinel.SentinelTests('test_actual_game_damage_in_both_directions_and_free_only_enemy_death')
        test.compile_run = compile_damage
        test.test_actual_game_damage_in_both_directions_and_free_only_enemy_death()

    def test_actual_renderer_model_bounds_is_read_only_bounded_and_alias_only(self):
        source = '''#include "shared/shared.h"
#include <assert.h>
enum { MOD_ALIAS, MOD_SPRITE };
typedef struct {vec3_t bounds[2];} frame_t;
typedef struct {int type,numframes;frame_t *frames;} model_t;
static model_t r_models[2];static int r_numModels=2;
'''
        source += extract_function((ROOT/'src/refresh/models.c').read_text(), 'bool R_ModelBounds(')
        source += r'''
int main(void) {
 frame_t frame={.bounds={{-3,-1,-6},{3,1,34}}};
 r_models[0]=(model_t){.type=MOD_ALIAS,.numframes=1,.frames=&frame};
 r_models[1]=(model_t){.type=MOD_SPRITE,.numframes=1,.frames=&frame};
 vec3_t lo,hi;assert(R_ModelBounds(1,lo,hi));
 assert(VectorCompare(lo,frame.bounds[0]) && VectorCompare(hi,frame.bounds[1]));
 lo[0]=999;assert(frame.bounds[0][0]==-3);
 assert(!R_ModelBounds(0,lo,hi) && !R_ModelBounds(-1,lo,hi) && !R_ModelBounds(3,lo,hi));
 assert(!R_ModelBounds(2,lo,hi));r_models[0].frames=NULL;assert(!R_ModelBounds(1,lo,hi));
 return 0;
}
'''
        self.compile_run(source)

    def test_event_wiring_lifecycle_and_no_client_damage_paths(self):
        save = extract_function((ROOT/'src/game/g_save.c').read_text(), 'void ReadLevel(')
        self.assertIn('if (ent->s.event == EV_HEATHEN_MELEE_HIT)\n            ent->s.event = EV_NONE;', save)
        source = (ROOT/'src/client/entities.c').read_text()
        event = extract_function(source, 'static void parse_entity_event(')
        self.assertIn('case EV_HEATHEN_MELEE_HIT:', event)
        self.assertIn('cent->melee_flash_until = (int64_t)cl.time + 150;', event)
        for signature in ('entity_update_new(', 'entity_update_old('):
            function = extract_function(source, signature)
            self.assertIn('ent->melee_samples = 0;', function)
            self.assertIn('ent->melee_flash_until = 0;', function)
        for signature in ('static void CL_AddMeleeSwoosh(', 'static void CL_AddMeleeHitFlash('):
            function = extract_function(source, signature)
            for forbidden in ('gi.', 'T_Damage', 'CL_Trace', 'MSG_Write', 'CL_ForwardToServer'):
                self.assertNotIn(forbidden, function)
        held = extract_function(source, 'static int CL_SetupHeldSword(')
        self.assertIn('PlayerRollFrame', held)
        self.assertIn('!cl.thirdPersonView', held)
        bounds = extract_function((ROOT/'src/refresh/models.c').read_text(), 'bool R_ModelBounds(')
        self.assertIn('model->type != MOD_ALIAS', bounds)
        self.assertIn('model->frames[0].bounds[1]', bounds)


if __name__ == '__main__':
    unittest.main()
