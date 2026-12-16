from pathlib import Path
def include(name):
    exec(Path(__file__).with_name(name+'.py').read_text(encoding='utf-8-sig'),globals())
include('waves');include('shader')
import sys
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene
scene.name='Drift   /   Blue hour'
scene.render.engine='CYCLES'
prefs=b.context.preferences.addons['cycles'].preferences
if '--optix' in sys.argv:prefs.compute_device_type='OPTIX'
if '--optix' in sys.argv:
    for d in prefs.get_devices_for_type('OPTIX'):d.use=d.type=='OPTIX'
s=scene;s.cycles.device='GPU' if '--optix' in sys.argv else 'CPU';s.cycles.samples=28;s.cycles.use_denoising=True;s.cycles.max_bounces=5
s.cycles.sample_clamp_indirect=3;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.024
s.render.resolution_x=2048;s.render.resolution_y=858;s.render.resolution_percentage=100
s.render.fps=24;s.frame_end=480;s.render.filepath='//frames/Sea_';s.render.use_persistent_data=True
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.76
atmosphere()
x=11+4*np.sinh(np.linspace(-4.78,4.78,1101));y=6*np.sinh(np.linspace(-1.55,4.42,901))
# Add intermediate samples at range without changing the central grid.
def refine(a,origin,steps):
    mid=(a[1:]+a[:-1])*.5
    more=[]
    for lo,hi,n in steps:
        mask=(np.abs(mid-origin)>=lo)&(np.abs(mid-origin)<hi)
        for j in range(1,n):
            more.append(a[:-1][mask]+j/n*np.diff(a)[mask])
    return np.sort(np.concatenate([a]+more))
x=refine(x,11,[(10,65,2)])
y=refine(y,0,[(17,41,2),(41,104,3),(104,190,2)])
print('Drift mesh',len(x),len(y),flush=True)
if '--scout' in sys.argv:x=x[::3];y=y[::3]
o=grid(x,y,'01   /   Ocean   •   append this surface');waves(o)
band(o,"Capillary",6,23,7,.18,1.32,-2.35,.55,14)
for m in o.modifiers:m.filepath="//cache/"+m.name
include('lift')
o.data.materials.append(surface())
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,size,col,target,ty='AREA'):
    data=b.data.lights.new(name,ty);data.energy=power;data.color=col
    if ty=='AREA':data.shape='DISK';data.size=size
    else:data.angle=size
    ob=b.data.objects.new(name,data);s.collection.objects.link(ob);ob.location=loc;aim(ob,target)
    return ob
light('Sky break',(-8,24,6),.89,.23,(.57,.795,1),(0,0,0),'SUN')
light('Harbor • sodium',(26,38,6),480,2.7,(1,.39,.14),(1,3,0))
light('Harbor • cyan',(6,27,5),382,4.3,(.18,.68,1),(-4,5,0))
light("Cloud fill",(12,-9,16),970,18,(.47,.7,1),(10,6,0))
light("Reflected sky",(11,42,13),1040,9,(.52,.81,1),(10,6,0))
light("Drift • cloud gap",(-15,107,8),1700,13,(.52,.76,1.0),(9,46,0))
sun=light('Daybreak • eastern gap',(46,100,4),.53,.066,(1,.46,.19),(0,0,0),'SUN')
sun.data.energy=.17;sun.data.keyframe_insert('energy',frame=1)
sun.data.energy=.30;sun.data.keyframe_insert('energy',frame=332)
sun.data.energy=.94;sun.data.keyframe_insert('energy',frame=480)
cam=b.data.cameras.new('Marine • scope');cam.lens=38;cam.clip_end=1000
camera=b.data.objects.new('03   /   Waterline',cam);s.collection.objects.link(camera);s.camera=camera
import json
from mathutils import Matrix
camera.rotation_mode='QUATERNION'
from math import radians,pi
cam.dof.use_dof=True;cam.dof.aperture_blades=9;cam.dof.aperture_ratio=1.2
for f,(x,y,h,heading,down,roll,lens,focus,stop) in enumerate(json.loads((root/'shot/track.json').read_text()),1):
    camera.location=(x,y,h)
    camera.rotation_quaternion=(Matrix.Rotation(radians(-heading),3,'Z') @ Matrix.Rotation(radians(90-down),3,'X') @ Matrix.Rotation(radians(-roll),3,'Z')).to_quaternion()
    cam.lens=lens;cam.dof.focus_distance=focus;cam.dof.aperture_fstop=stop
    camera.keyframe_insert('location',frame=f);camera.keyframe_insert('rotation_quaternion',frame=f)
    cam.keyframe_insert('lens',frame=f)
    cam.dof.keyframe_insert('focus_distance',frame=f);cam.dof.keyframe_insert('aperture_fstop',frame=f)
for f,name in [(1,'01   •   Surface'),(85,'02   •   Windward'),(227,'03   •   Drift'),(366,'04   •   Trough'),(428,'05   •   Daybreak')]:s.timeline_markers.new(name,frame=f)
include('spray')
coll=b.data.collections.new('Drift   /   Water and spindrift');s.collection.children.link(coll)
for part in (o,spr):
    coll.objects.link(part);s.collection.objects.unlink(part)
coll.asset_mark()
readme=b.data.texts.new('Start here')
readme.write("""DRIFT    /    Ocean study
Cycles   •   24 fps   •   001 – 480   •   metres
Render in camera view. Pick the ocean in Shading to change the material controls.
Append the Drift collection for waves, foam and spray. Lighting stays in the study.
The three Ocean modifiers and crest lift drive a twenty-second packed foam history and spray events.
After changing those waves, update the wave samples and run ride.py before build.py, or turn Wake memory to zero and hide Spindrift.
A separate mesh can use the surface with a foam attribute named foam. Use an Ocean modifier for displacement.
""")
s.frame_set(73);b.context.view_layer.objects.active=o;o.select_set(True)
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.region_3d.view_perspective='CAMERA';space.overlay.show_overlays=False
        space.clip_end=1200;space.shading.color_type='SINGLE';space.shading.single_color=(.117,.236,.29)
        space.shading.light='STUDIO';space.shading.show_cavity=True
b.context.preferences.filepaths.save_version=0
if '--scout' not in sys.argv:b.ops.wm.save_as_mainfile(filepath=str(out/'Drift.blend'),compress=True)
if '--scout' in sys.argv or '--test' in sys.argv:
    s.render.resolution_percentage=34 if '--scout' in sys.argv else 64
    s.cycles.samples=8 if '--scout' in sys.argv else 16
    frames=[480,1,109,383,42,92,144,224,288,330,400,438] if '--scout' in sys.argv else [480,84,366]
    for f in frames:
        s.frame_set(f);s.render.filepath=str(out/f'{f}.png');b.ops.render.render(write_still=True)
