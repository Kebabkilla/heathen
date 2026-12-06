"""Read-only sandbox/runtime inventory; no save files, asset changes or network.

Run with python -B to suppress Python bytecode files. This is diagnostic only:
configs are not executed and no live renderer, gameplay or provenance is proved.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from import_texture import read_import
from prop_hulls import entities, bake

ROOT = Path(__file__).resolve().parents[1]
MAX_MAP = 32 * 1024 * 1024
MAX_BINARY = 128 * 1024 * 1024


def digest(path, limit=MAX_BINARY):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        return None
    if path.stat().st_size > limit:
        raise RuntimeError('File too large to inspect: ' + path.name)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def comparison(a, b):
    left, right = digest(a), digest(b)
    if left is None or right is None:
        return 'missing file; not comparable'
    return 'match' if left == right else 'different'


def parse_map(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_MAP:
        raise RuntimeError('Sandbox source missing, linked or larger than 32 MiB')
    data = path.read_bytes()
    parsed = []
    for pairs, _ in entities(data):
        if len(parsed) >= 8192:
            raise RuntimeError('Too many map entities')
        keys = {}
        for key, value, _, _ in pairs:
            if key in keys and key in (b'classname', b'targetname', b'target', b'spawnflags', b'wait'):
                raise RuntimeError('Duplicate entity property: ' + key.decode('ascii', 'replace'))
            keys[key] = value
        parsed.append(keys)
    if not parsed or parsed[0].get(b'classname') != b'worldspawn':
        raise RuntimeError('Expected first worldspawn')
    materials = sorted({x.decode('ascii') for x in re.findall(
        rb'\)\s+(imported/[a-z][a-z0-9_]{0,21})\s+', data)})
    if len(materials) > 128:
        raise RuntimeError('Too many imported material names')
    guards = [p for p in parsed if p.get(b'classname') == b'monster_heathen_sentinel']
    triggers = [p for p in parsed if p.get(b'classname') == b'trigger_multiple']
    targetnames = {p.get(b'targetname') for p in guards if p.get(b'targetname')}
    warnings = []
    dormant_named = 0
    for guard in guards:
        try:
            flags = int(guard.get(b'spawnflags', b'0'))
        except ValueError:
            raise RuntimeError('Sentinel has invalid spawnflags') from None
        if flags & 1 and not guard.get(b'targetname'):
            warnings.append('Dormant sentinel has no targetname')
        elif flags & 1:
            dormant_named += 1
    for trigger in triggers:
        target = trigger.get(b'target', b'')
        if target and target not in targetnames:
            warnings.append('A trigger target has no matching sentinel (it may intentionally target something else)')
        if target in targetnames and not trigger.get(b'wait'):
            warnings.append('A sentinel trigger has no explicit wait; runtime default is 0.2 seconds')
    notes = [p for p in parsed if p.get(b'classname') == b'misc_heathen_note']
    actions = [p for p in parsed if p.get(b'classname') == b'misc_heathen_action']
    # This is a source-only approximation; compile/spawn processing and live
    # visibility, target use callbacks and conditions are not established here.
    all_names = {p.get(b'targetname', b'').lower() for p in parsed if p.get(b'targetname')}
    for note in notes:
        text = note.get(b'message', b'')
        if not text or len(text) > 160 or any(c < 32 or c > 126 for c in text) or b'\\n' in text:
            warnings.append('A note may have invalid message text (requires 1-160 printable ASCII characters)')
    for action in actions:
        target = action.get(b'target', b'')
        if not target:
            warnings.append('An interaction marker has no target and will be removed at spawn')
        elif target.lower() not in all_names:
            warnings.append('An interaction target has no matching targetname in the source map; it is consumed on dispatch')
        if b'message' in action or b'killtarget' in action:
            warnings.append('An interaction marker has an unsupported message or killtarget property')
        for key in (b'delay', b'count'):
            if key not in action:
                continue
            try:
                value = float(action[key]) if key == b'delay' else int(action[key])
                valid = math.isfinite(value) and value == 0
            except (ValueError, OverflowError):
                valid = False
            if not valid:
                warnings.append('An interaction has a nonzero or invalid delay/count; check its spawn properties')
        if target and target.lower() in {name.lower() for name in targetnames}:
            warnings.append('An interaction targets a sentinel; one-shot dispatch cannot retry a failed activation')
    _, hull_count = bake(data)
    sky = parsed[0].get(b'sky', b'').decode('utf-8', 'replace')
    return {'source_sha256': hashlib.sha256(data).hexdigest(), 'worldspawn_sky': sky,
            'materials': materials, 'sentinels': len(guards), 'named_dormant_sentinels': dormant_named,
            'trigger_multiple': len(triggers),
            'linked_sentinel_targets': sum(bool(t.get(b'target') in targetnames) for t in triggers),
            'storage': sum(p.get(b'classname') == b'misc_heathen_storage' for p in parsed),
            'readable_notes': len(notes), 'one_shot_interactions': len(actions),
            'compiled_crate_hulls': hull_count, 'warnings': warnings}


def lighting_receipt(path, source_hash):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 64 * 1024:
        return {'status': 'missing or invalid receipt; previous lighting not established'}
    try:
        r = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(r, dict) or r.get('schema') != 1 or not re.fullmatch(r'[a-f0-9]{64}', r.get('map_sha256', '')):
            raise ValueError('bad receipt')
        lighting = r.get('lighting')
        if lighting is None:
            preset = 'no builder --daylight preset recorded; map light keys may still apply'
        elif isinstance(lighting, dict) and lighting.get('preset') == 'daylight-v1':
            preset = 'daylight-v1 recorded; exact light args not revalidated here'
        else:
            preset = 'unknown lighting metadata; inspect receipt manually'
        return {'source_matches_receipt': r['map_sha256'] == source_hash, 'preset': preset}
    except (OSError, ValueError, TypeError, UnicodeError):
        return {'status': 'invalid receipt; previous lighting not established'}


def audit(root, runtime_name):
    root = Path(root).resolve()
    if not re.fullmatch(r'build-runtime(?:-[A-Za-z0-9_-]+)?', runtime_name):
        raise RuntimeError('Invalid runtime basename')
    runtime = root / runtime_name
    if not runtime.is_dir() or runtime.is_symlink():
        raise RuntimeError('Existing runtime directory not found or linked')
    result = parse_map(root/'mygame/maps/tpp_sandbox.map')
    result['lighting_receipt'] = lighting_receipt(root/'build-maps/tpp_sandbox/build-success.json',
                                                   result['source_sha256'])
    result['runtime_comparisons'] = {}
    for label, a, b in (
        ('engine', root/'build/q2pro.exe', runtime/'q2pro.exe'),
        ('game DLL', root/'build/gamex86_64.dll', runtime/'mygame/gamex86_64.dll'),
        ('menu', root/'mygame/q2pro.menu', runtime/'mygame/q2pro.menu'),
        ('sandbox BSP', root/'build-maps/tpp_sandbox/tpp_sandbox.bsp', runtime/'mygame/maps/tpp_sandbox.bsp')):
        result['runtime_comparisons'][label] = comparison(a, b)
    result['material_status'] = {}
    for material in result['materials']:
        name = material.split('/', 1)[1]
        try:
            _, files = read_import(root/'mygame/textures/imported', name)
            same = {}
            for ext in ('wal', 'tga'):
                filename = name+'.'+ext
                staged = runtime/'mygame/textures/imported'/filename
                actual = digest(staged, 32*1024*1024)
                same[ext] = ('missing' if actual is None else
                             'match' if actual == hashlib.sha256(files[filename]).hexdigest() else 'different')
            result['material_status'][material] = {'source': 'valid registered import', 'runtime': same}
        except (OSError, RuntimeError, ValueError, TypeError, KeyError) as error:
            result['material_status'][material] = {'source': 'not verified: '+str(error)}
    result['launcher'] = 'present' if (runtime/'launch-advanced-sky.cmd').is_file() else 'missing'
    result['note'] = ('File inspection only; does not execute configs, prove active sky or live behavior, '
                      'validate BSP receipt hashes, inspect saves, or change files. Interaction links do not prove target behavior.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', default='build-runtime-sky-fix-v2', help='Existing runtime basename')
    args = parser.parse_args()
    try:
        report = audit(ROOT, args.runtime)
    except (OSError, RuntimeError, ValueError, TypeError) as error:
        print('SANDBOX AUDIT ERROR:', error, file=sys.stderr)
        return 1
    print('READ-ONLY SANDBOX AUDIT - no files changed')
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
