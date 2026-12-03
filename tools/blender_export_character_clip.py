"""Run this Text Editor script in Blender for the local 24 FPS clip pilot.

GPL-2.0-or-later. Download blender_export_character.py into the same external
folder as this file. The helper only reads the rig/mesh and restores scene time;
it never inserts keys, edits geometry, saves .blend, or uploads third-party art.
"""
import importlib.util
from pathlib import Path


def export_clip():
    import bpy
    # Blender can set __file__ to an embedded .blend/Text path, not the external
    # script path. Use the explicitly opened Text datablock's filepath instead.
    text = getattr(bpy.context.space_data, 'text', None)
    if text is None or not text.filepath:
        raise RuntimeError('Use Text > Open on the downloaded clip script; do not paste into an unnamed Text')
    path = Path(bpy.path.abspath(text.filepath)).with_name('blender_export_character.py')
    if not path.is_file() or path.is_symlink():
        raise RuntimeError('Download the updated blender_export_character.py beside this clip script first')
    spec = importlib.util.spec_from_file_location('heathen_local_character_export', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, 'export_character_clip'):
        raise RuntimeError('Helper is the old pose-only version; download the updated helper')
    return module.export_character_clip()


if __name__ == '__main__':
    export_clip()
