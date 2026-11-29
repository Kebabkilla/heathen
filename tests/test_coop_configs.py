"""Validate the config execution plan, not real networking or engine execution."""

from pathlib import Path
import shlex
import unittest

GAME = Path(__file__).resolve().parents[1] / 'mygame'


def commands(filename, stack=()):
    if filename in stack:
        raise AssertionError('Recursive exec in test config')
    if filename not in ('heathen-test.cfg', 'heathen-client-test.cfg', 'heathen-join-test.cfg'):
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
