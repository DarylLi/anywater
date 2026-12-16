"""Save an independent, relocatable copy of the underwater scene. Run inside Blender."""
from pathlib import Path
import sys
import bpy

dest = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
scene = bpy.context.scene
assert (scene.frame_start, scene.frame_end) == (82, 384)
assert bpy.app.version >= (5, 2, 0)
assert dest != Path(bpy.data.filepath).resolve()
for image in bpy.data.images:
    if image.source not in {'FILE', 'SEQUENCE'}:
        continue
    name = Path(bpy.path.abspath(image.filepath)).name
    if image.packed_file:
        image.filepath_raw = '//packed/' + name
        continue
    assert (dest.parent / 'fields' / name).is_file(), name
    image.filepath_raw = '//fields/' + name
for sound in bpy.data.sounds:
    assert sound.packed_file
    sound.filepath = '//packed/' + Path(sound.filepath).name
for obj in scene.objects:
    for mod in obj.modifiers:
        if mod.type == 'MESH_CACHE':
            assert (dest.parent / 'fields/Ocean.mdd').is_file()
            mod.filepath = '//fields/Ocean.mdd'
scene.render.filepath = '//renders/'
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.denoising_use_gpu = False
scene.frame_set(146)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
bpy.context.preferences.filepaths.save_version = 0
assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
