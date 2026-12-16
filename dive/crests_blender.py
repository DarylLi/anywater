"""Run in Blender with the matched Drift blend loaded. Do not overwrite the asset."""
import bpy as b
from mathutils import Matrix
from pathlib import Path
from math import radians
import sys
root=Path(__file__).resolve().parents[1]
exec((root/'dive/crests.py').read_text(encoding='utf-8-sig'))
track=surface_track(root)
out=root/'out/submerge/crest/blender'
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
ocean=next(o for o in s.objects if o.name.startswith('01   /   Ocean'))
spray=next(o for o in s.objects if o.name.startswith('02   /   Spindrift'))
bands={m.name for m in ocean.modifiers if m.type=='OCEAN' and m.show_render}
if not {'Swell','Wind','Capillary'} <= bands or not any(
        m.name.startswith('Crest lift') and m.show_render for m in ocean.modifiers):
    raise RuntimeError('Drift ocean layers or nonlinear crest lift missing')
if spray.hide_render or not len(spray.data.vertices) or not any(m.show_render for m in spray.modifiers):
    raise RuntimeError('Drift ballistic spray disabled')
nodes=ocean.active_material.node_tree.nodes
surface=next(n for n in nodes if n.type=='GROUP' and n.inputs.get('Whitecaps'))
for control in ('Whitecaps','Foam threads','Wake memory','Wind ripples','Distant foam'):
    if surface.inputs[control].default_value<=0:
        raise RuntimeError('Inactive Drift control '+control)
if '--check-only' in sys.argv:
    print('DRIFT_SCENE_OK')
    sys.exit(0)
s.render.resolution_x=2304
s.render.resolution_y=1296
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.use_persistent_data=True
s.cycles.samples=20
if '--optix' in sys.argv:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    for d in prefs.get_devices_for_type('OPTIX'):d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
cam=s.camera
cam.animation_data_clear()
cam.data.animation_data_clear()
cam.data.sensor_fit='HORIZONTAL'
cam.data.clip_start=.015
for i,(x,y,z,h,down,bank,lens) in enumerate(track):
    cam.location=(x,y,z)
    cam.rotation_quaternion=(Matrix.Rotation(radians(-h),3,'Z') @ Matrix.Rotation(radians(90-down),3,'X') @ Matrix.Rotation(radians(-bank),3,'Z')).to_quaternion()
    cam.data.lens=lens
    cam.data.dof.focus_distance=max(.42,8*(1-(i/81)**4))
    cam.data.dof.aperture_fstop=8
    cam.keyframe_insert('location',frame=i+1)
    cam.keyframe_insert('rotation_quaternion',frame=i+1)
    cam.data.keyframe_insert('lens',frame=i+1)
    cam.data.dof.keyframe_insert('focus_distance',frame=i+1)
s.frame_end=len(track)
s.frame_set(1)
s.render.filepath=str(out/'####')
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out.parent/'Dive-Crests.blend'),compress=True)
for i in dict.fromkeys([0,24,53,70,77,80,*range(len(track))]):
    path=out/f'{i:04d}.png'
    if path.exists():continue
    s.frame_set(i+1)
    s.render.filepath=str(path)
    b.ops.render.render(write_still=True)
    print('CREST_FRAME',i,flush=True)
