"""Build appendable Blender collections and a still for each profile. Run in Blender 5.2."""
import json,sys,bpy as b,numpy as np
from pathlib import Path
home=Path(__file__).resolve().parent
source=home
profiles=json.loads((home.parent/'profiles.json').read_text(encoding='utf-8-sig'))
def read(name):return (source/'scripts'/(name+'.py')).read_text(encoding='utf-8-sig')
def include(name):exec(read(name),globals())
def tune(obj,p):
    for layer in obj.modifiers:
        if layer.type!='OCEAN':continue
        layer.wave_scale*=p['swell' if layer.name=='Swell' else 'chop']
        layer.choppiness*=p['pinch']
        layer.driver_add('time').driver.expression='8.0+(frame-1)*'+str(p['rate']/24.)
for title,preset in profiles.items():
    chosen=[v for v in sys.argv[sys.argv.index('--')+1:] if not v.startswith('--')] if '--' in sys.argv else []
    if chosen and title not in chosen:continue
    b.ops.wm.read_factory_settings(use_empty=True)
    include('waves');include('shader')
    out=home.parent/'out'/title;out.mkdir(exist_ok=True)
    if preset['spray']>0 and title!='Squall' and '--cached' not in sys.argv:
        # Re-evaluate pressure, foam decay and ballistic launch at the new wave settings.
        code=read('bake').split('import struct,zlib')[1].replace('def quant(a):','tune(o,preset)\ndef quant(a):')
        code=code.replace('count=min(4450,len(xs)*6)','count=int(preset["spray"]*min(4450,len(xs)*6))')
        code=code.replace('energy>.76','energy>.57').replace('z>.48','z>.3')
        exec('import struct,zlib'+code,globals())
    b.ops.wm.open_mainfile(filepath=str(home.parent/'out'/'Drift.blend'))
    scene=s=b.context.scene
    coll=next(c for c in b.data.collections if c.name.startswith('Drift'))
    coll.name='Any Water   /   '+title
    o,spr=sorted(coll.objects,key=lambda a:a.name)
    tune(o,preset)
    mat=o.data.materials[0]
    gn=next(n for n in mat.node_tree.nodes if n.type=='GROUP')
    gn.inputs['Whitecaps'].default_value=preset['foam']
    gn.inputs['Wind ripples'].default_value=.76*preset['ripples']
    if title!='Squall':
        b.data.objects.remove(spr,do_unlink=True)
        atlas=next(n for n in gn.node_tree.nodes if n.type=='TEX_IMAGE')
        atlas.image=None;gn.inputs['Wake memory'].default_value=0.
        if preset['spray']>0:
            atlas.image=b.data.images.load(str(out/'Wake.png'))
            atlas.image.colorspace_settings.name='Non-Color';atlas.image.pack()
            gn.inputs['Wake memory'].default_value=1.
            include('shader');include('spray')
            coll.objects.link(spr);s.collection.objects.unlink(spr)
            print('spray events',len(drops),flush=True)
        b.data.orphans_purge(do_recursive=True)
    # Separate fixed viewpoint for inspecting the differences between sea states.
    cam=s.camera;cam.animation_data_clear();cam.data.animation_data_clear()
    cam.location=(9.,0.,2.25);cam.rotation_mode='XYZ';cam.rotation_euler=(1.433,0,-.29);cam.data.lens=32
    s.frame_set(121);s.name='Any Water   /   '+title
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(out/(title+'.blend')),compress=True)
    prefs=b.context.preferences.addons['cycles'].preferences;
    if '--optix' in sys.argv:prefs.compute_device_type='OPTIX'
    if '--optix' in sys.argv:
        for gpu in prefs.get_devices_for_type('OPTIX'):gpu.use=gpu.type=='OPTIX'
    s.cycles.device='GPU' if '--optix' in sys.argv else 'CPU';s.cycles.samples=10;s.render.resolution_percentage=40
    s.render.filepath=str(out/'sample.png');b.ops.render.render(write_still=True)
    print('BUILT',title,flush=True)
