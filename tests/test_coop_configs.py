"""Validate the config execution plan, not real networking or engine execution."""

from pathlib import Path
import shlex
import unittest

GAME = Path(__file__).resolve().parents[1] / 'mygame'


def commands(filename, stack=()):
    if filename in stack:
        raise AssertionError('Recursive exec in test config')
    if filename not in ('heathen-test.cfg', 'heathen-client-test.cfg', 'heathen-join-test.cfg',
                        'heathen-perf-on.cfg', 'heathen-perf-off.cfg', 'heathen-ground-preview.cfg'):
        raise AssertionError('Unexpected config dependency: ' + filename)
    result = []
    for line in (GAME / filename).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        args = shlex.split(line)
        if args[0] == 'exec':
            result.extend(commands(args[1], stack + (filename,)))
        else:
            result.append(args)
    return result


class CoopConfigTests(unittest.TestCase):
    def test_performance_display_is_opt_in_and_presentation_only(self):
        on = commands('heathen-perf-on.cfg')
        off = commands('heathen-perf-off.cfg')
        expected = {'r_fps', 'cl_fps', 'cl_ping', 'cl_lag'}
        self.assertEqual({c[1] for c in on if c[0] == 'draw'}, expected)
        self.assertEqual({c[1] for c in off if c[0] == 'undraw'}, expected)
        self.assertNotIn(['undraw', 'all'], off)
        for plan in (on, off):
            self.assertTrue(all(c[0] in ('set', 'draw', 'undraw', 'echo') for c in plan))
            self.assertEqual({c[1] for c in plan if c[0] == 'set'},
                             {'scr_draw2d', 'scr_lag_draw'})
        self.assertIn(['set', 'scr_draw2d', '1'], on)
        self.assertIn(['set', 'scr_lag_draw', '1'], on)
        self.assertIn(['set', 'scr_draw2d', '0'], off)
        self.assertIn(['set', 'scr_lag_draw', '0'], off)
        for filename in ('heathen-test.cfg', 'heathen-join-test.cfg'):
            plan = commands(filename)
            self.assertFalse([c for c in plan if c[0] in ('draw', 'undraw')])
            self.assertIn(['set', 'scr_draw2d', '0'], plan)
        # These names must be actual engine macros, not guessed cvar names.
        source = (GAME.parent / 'src/client/main.c').read_text()
        for name in expected:
            self.assertIn('Cmd_AddMacro("' + name + '"', source)

    def test_accepted_ground_preset_defaults_in_both_launch_plans_only(self):
        preset = commands('heathen-ground-preview.cfg')
        self.assertTrue(all(c[0] in ('set', 'echo') for c in preset))
        expected = {
            'gl_heathen_ground': '1',
            'gl_heathen_groundtexture': 'imported/earth_base_v1 imported/dirt_2',
            'gl_heathen_groundscale': '0.75',
            'gl_heathen_groundmacro': '0.12',
        }
        self.assertEqual({c[1]:c[2] for c in preset if c[0]=='set'},expected)
        for filename in ('heathen-test.cfg', 'heathen-join-test.cfg'):
            plan = commands(filename)
            for name,value in expected.items():
                self.assertIn(['set',name,value],plan)
                self.assertLess(plan.index(['set',name,value]),len(plan)-1)
            self.assertEqual(sum(c==['set','gl_heathen_ground','1'] for c in plan),1)

    def test_host_starts_one_map_and_guest_only_connects(self):
        host = commands('heathen-test.cfg')
        guest = commands('heathen-join-test.cfg')
        self.assertEqual([c for c in host if c[0] == 'map'], [['map', 'tpp_test']])
        self.assertFalse([c for c in host if c[0] == 'connect'])
        self.assertEqual([c for c in guest if c[0] == 'connect'],
                         [['connect', '127.0.0.1:27910']])
        self.assertFalse([c for c in guest if c[0] in ('map', 'gamemap', 'demomap')])
        host_settings = {c[1]: c[2] for c in host if c[0] == 'set'}
        guest_settings = {c[1]: c[2] for c in guest if c[0] == 'set'}
        for name, value in [('coop', '1'), ('deathmatch', '0'), ('cheats', '0'),
                            ('maxclients', '4'), ('public', '0')]:
            self.assertEqual(host_settings[name], value)
            self.assertNotIn(name, guest_settings)
        self.assertNotEqual(host_settings['name'], guest_settings['name'])
        for settings in (host_settings, guest_settings):
            self.assertEqual(settings['cl_predict'], '1')
            self.assertEqual(settings['allow_download'], '0')
            self.assertFalse([key for key in settings if key.startswith('cl_thirdperson')])
        shared = commands('heathen-client-test.cfg')
        self.assertFalse([c for c in shared if c[0] in ('map', 'connect')])
        self.assertEqual(host[-1], ['map', 'tpp_test'])
        self.assertEqual(guest[-1], ['connect', '127.0.0.1:27910'])


if __name__ == '__main__':
    unittest.main()
