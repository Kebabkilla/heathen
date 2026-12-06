"""Install one receipt-verified BSP into an existing local runtime, atomically.

No art/config/EXE/DLL copying or runtime regeneration. Quit the game first.
--check validates without writing. Only stdlib; no downloads or prompts.
"""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

from build_test_map import validate_map_name, verify_map_build

ROOT = Path(__file__).resolve().parents[1]


def plain_path(root, path):
    """Refuse symlink/junction redirects, including a dangling destination link."""
    for component in (path, *path.parents):
        if component == root:
            break
        if component.is_symlink() or component.resolve() != component:
            raise RuntimeError('Refusing linked map/runtime path: ' + str(component))
    return path


def install_map(root=ROOT, runtime_name='build-runtime-sky-fix-v2', map_name='tpp_test',
                daylight=False, check=False, show_map_command=True):
    root = Path(root).resolve()
    map_name = validate_map_name(map_name)
    if not isinstance(runtime_name, str) or not re.fullmatch(r'build-runtime(?:-[A-Za-z0-9_-]+)?', runtime_name):
        raise RuntimeError('Runtime name must be build-runtime or build-runtime-<letters/digits/dashes>')
    runtime = plain_path(root, root/runtime_name)
    maps = plain_path(root, runtime/'mygame/maps')
    if not maps.is_dir():
        raise RuntimeError('Existing runtime maps folder not found; nothing created: ' + str(maps))
    for path in (runtime/'q2pro.exe', runtime/'mygame/gamex86_64.dll'):
        if not plain_path(root, path).is_file():
            raise RuntimeError('Existing runtime EXE/DLL not found: ' + str(path))
    source = root/'mygame/maps'/(map_name+'.map')
    work = root/'build-maps'/map_name
    for path in (source, work/'build-success.json', work/(map_name+'.bsp')):
        plain_path(root, path)
    destination = plain_path(root, maps/(map_name+'.bsp'))
    if destination.exists() and not destination.is_file():
        raise RuntimeError('Map destination is not a regular file: ' + str(destination))
    data = verify_map_build(root, map_name, daylight)
    if check:
        print('READY (check only; no files changed):', destination)
        return destination
    if destination.is_file() and destination.read_bytes() == data:
        print('UNCHANGED (already matches verified build):', destination)
        return destination
    # A same-directory temporary + replace keeps the previous BSP intact on
    # write/replace failure (e.g. Windows sharing lock). No delete-first copy.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix='.'+map_name+'-', suffix='.tmp',
                                         dir=maps, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Recheck redirects before publishing. This is a local developer tool,
        # not protection against a hostile concurrent filesystem administrator.
        plain_path(root, destination)
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print('INSTALLED (verified map only):', destination)
    if show_map_command:
        print('In the game console: map', map_name)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', default='build-runtime-sky-fix-v2',
                        help='Existing runtime basename inside the repository')
    parser.add_argument('--map', dest='map_name', required=True,
                        help='Successfully compiled map basename (no extension/path)')
    parser.add_argument('--daylight', action='store_true', help='Require the current daylight-v1 receipt')
    parser.add_argument('--check', action='store_true', help='Read-only validation; do not install')
    args = parser.parse_args()
    try:
        install_map(runtime_name=args.runtime, map_name=args.map_name,
                    daylight=args.daylight, check=args.check)
    except (OSError, RuntimeError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
