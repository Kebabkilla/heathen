"""Independent exploration extension: exact baseline, native route, real QBSP."""
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import test_encounter
import test_exterior_map
from test_prop_hulls import hulls

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'mygame/maps/tpp_exploration.map'


class ExplorationMapTests(unittest.TestCase):
    def test_baseline_brushes_and_encounter_entities_are_preserved_without_new_rules(self):
        data=SOURCE.read_bytes()
        baseline=(ROOT/'mygame/maps/tpp_encounter.map').read_bytes()
        old=test_exterior_map.world_brushes(baseline)
        new=test_exterior_map.world_brushes(data)
        self.assertEqual(new[:len(old)],old)
        self.assertEqual(len(new)-len(old),22)
        props=lambda s:[dict((k,v) for k,v,_,_ in pairs) for pairs,_ in hulls.entities(s)]
        self.assertEqual(props(data)[1:],props(baseline)[1:])
        self.assertEqual(hulls.bake(data)[1],5)
        # Only this variant widens the one native volume to cover the new stair.
        trigger=data[data.index(b'// Shared authored encounter:'):]
        self.assertIn(b'( 992 576 224 )',trigger)
        self.assertNotIn(b'( 768 ',trigger)
        trigger=trigger[:trigger.index(b'"classname" "monster_heathen_sentinel"')]
        trigger=trigger[:trigger.rfind(b'{')]
        volume=test_exterior_map.world_brushes(trigger)[0]
        self.assertEqual(len(volume),6)
        for x in (-512,576,896):
            self.assertTrue(all(sum(n*v for n,v in zip(face[:3],(x,512,152)))<=face[3]
                                for face in volume))
        self.assertNotIn('tpp_exploration',(ROOT/'mygame/heathen-test.cfg').read_text())
        materials={line.rsplit(b')',1)[1].split()[0] for line in data.splitlines() if line.startswith(b'(')}
        self.assertEqual(materials,{b'imported/dirt_2',b'heathen/rock',b'heathen/stone',
                                    b'heathen/wood',b'heathen/sky',b'heathen/blockout'})
        # New boxes have paired axial planes and nonzero convex interiors,
        # wholly within the old sealed perimeter.
        for brush in new[len(old):]:
            self.assertEqual(len(brush),6)
            for axis in range(3):
                distances=[]
                for sign in (-1,1):
                    normal=tuple(sign if i==axis else 0 for i in range(3))
                    faces=[f for f in brush if f[:3]==normal]
                    self.assertEqual(len(faces),1)
                    distances.append(faces[0][3])
                self.assertGreater(sum(distances),0)
            for face in brush:
                self.assertTrue(all(abs(v)<=1600 for v in face))

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_shared_movement_retains_original_loop(self):
        with patch.object(test_exterior_map,'SOURCE',SOURCE):
            test=test_exterior_map.ExteriorMapTests('test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival')
            test.test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival()

    @unittest.skipUnless(shutil.which('cc'),'Requires C compiler')
    def test_actual_native_shelter_rejoin_viewpoint_and_return_no_jumping(self):
        route=r'''
 // Additional route from arrival, without jump/crouch/noclip commands.
 walk(&player,&params,448,-832);walk(&player,&params,576,-256);
 walk(&player,&params,896,-224);walk(&player,&params,896,224);
 assert(fabsf(player.s.origin[2]*.125f-88)<.3f);
 // Standing hull is clear below shelter; roof blocks an upward point ray.
 vec3_t under={896,192,88.125f};t=collide(under,lo,hi,under,0);assert(!t.startsolid);
 vec3_t roof={896,192,400},zero={0};t=collide(under,zero,zero,roof,CONTENTS_SOLID);
 assert(t.fraction<1 && fabsf(t.endpos[2]-256)<.2f && t.plane.normal[2]<-.9f);
 walk(&player,&params,896,512);assert(fabsf(player.s.origin[2]*.125f-152)<.3f);
 assert(player.s.origin[0]*.125f<992 && player.s.origin[1]*.125f>448 && player.s.origin[1]*.125f<576);
 walk(&player,&params,720,512);
 // Continue into the original portion of the same shared trigger.
 assert(player.s.origin[0]*.125f>=-768 && player.s.origin[0]*.125f<=768);
 assert(player.s.origin[1]*.125f>=448 && player.s.origin[1]*.125f<=576);
 walk(&player,&params,896,544);walk(&player,&params,896,1152);
 assert(fabsf(player.s.origin[2]*.125f-280)<.3f);
 walk(&player,&params,896,544);
 // Horizontal waypoint arrival can precede landing off the last 16-unit step.
 for(int i=0;i<20;i++){player.cmd=(usercmd_t){.msec=16};PmoveNew(&player,&params);}
 assert(fabsf(player.s.origin[2]*.125f-152)<.3f);
 walk(&player,&params,720,512);walk(&player,&params,576,480);
 walk(&player,&params,576,-256);walk(&player,&params,448,-832);
 walk(&player,&params,256,-1216);walk(&player,&params,-96,-1216);
 assert(fabsf(player.s.origin[2]*.125f-24)<.3f);
'''
        with patch.object(test_exterior_map,'SOURCE',SOURCE):
            test=test_exterior_map.ExteriorMapTests('test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival')
            original=test.compile_run
            def extended(source,client=False):
                marker='vec3_t p={0,896,152.125f};trace_t t=collide(p,lo,hi,p,0);assert(!t.startsolid);'
                self.assertEqual(source.count(marker),1)
                original(source.replace(marker,marker+route),client)
            test.compile_run=extended
            test.test_actual_shared_pmove_walks_both_stair_routes_and_returns_to_arrival()

    @unittest.skipUnless(os.environ.get('HEATHEN_QBSP'),'Optional real ericw QBSP')
    def test_real_qbsp_seal_and_single_unchanged_encounter_with_optional_vis(self):
        with patch.object(test_encounter,'SOURCE',SOURCE):
            test=test_encounter.EncounterTests('test_real_qbsp_encounter_seal_trigger_model_and_guard')
            test.test_real_qbsp_encounter_seal_trigger_model_and_guard()


if __name__=='__main__':
    unittest.main()
