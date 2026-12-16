"""Build an editable Cycles encounter from the same shot, anatomy and pigment as WebGL."""
import bpy as b, numpy as np, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector

here=Path(__file__).resolve().parent
out=here.parents[1]/'out'
pod='--pod' in sys.argv
run=out/('orca-pod' if pod else 'orca-skin')
plates=run/'cycles'
plates.mkdir(exist_ok=True)
source=out/'submerge'
scene_path=run/('Orca-Pod.blend' if pod else 'Orca-Underwater.blend')
basis=Matrix.Rotation(math.pi/2,4,'X')

def open_scene(path):
 b.ops.wm.open_mainfile(filepath=str(path))
 prefs=b.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='OPTIX'
 prefs.get_devices()
 for dev in prefs.devices:dev.use=dev.type=='OPTIX'
 sc=b.context.scene
 sc.cycles.device='GPU'
 sc.render.use_persistent_data=True
 return sc

def put(data):
 obj=b.data.objects.new(data.name,data)
 sc.collection.objects.link(obj)
 return obj

def key(obj,i):
 for k in ('location','rotation_quaternion'):obj.keyframe_insert(data_path=k,frame=i+1)

def camera():
 cam=sc.camera
 cam.animation_data_clear()
 cam.data.animation_data_clear()
 track=json.loads((run/'frames/track.json').read_text())
 assert len(track)==384
 for i,d in enumerate(track):
  cam.matrix_world=basis@Matrix(np.array(d['matrix']).reshape(4,4).T)
  cam.data.lens=(18 if i<81 else 20.6)/(16/9*math.tan(math.radians(d['fov'])/2))
  key(cam,i)
  cam.data.keyframe_insert(data_path='lens',frame=i+1)
 sc.frame_end=len(track)
 ocean=next(o for o in sc.objects if o.type=='MESH')
 ocean.visible_shadow=False
 ocean.visible_diffuse=False
 ocean.visible_glossy=False
 cache=ocean.modifiers[0]
 cache.filepath=str(source/'ocean.mdd')
 # Keep the initial surface and gradually slow the submerged ceiling.
 cache.play_mode='CUSTOM'
 cache.time_mode='FRAME'
 for frame,offset in [(1,0),(82,81),(144,133),(384,287)]:
  cache.eval_frame=offset
  cache.keyframe_insert(data_path='eval_frame',frame=frame)

sys.path.insert(0,str(here))
from pod_mesh import swim,primitives

def anatomy():
 points,faces,uvs,mats=[],[],[],[]
 start=0
 for pos,idx,tex,part,_ in primitives():
  uv=tex[idx.ravel()].copy()
  uv[:,1]=1-uv[:,1]
  # Weld UV splits and preserve the UVs per loop.
  _,first,remap=np.unique(pos.round(5),axis=0,return_index=True,return_inverse=True)
  points.append(pos[first])
  faces.append(remap.ravel()[idx]+start)
  uvs.append(uv)
  mats.extend([0 if part==0 else 1 if part==2 else 2]*len(idx))
  start+=len(first)
 p=np.vstack(points)
 me=b.data.meshes.new('Orcinus orca • 7.16 m')
 me.from_pydata(p.tolist(),[],np.vstack(faces).tolist())
 me.update()
 me.uv_layers.new(name='Skin').data.foreach_set('uv',np.vstack(uvs).ravel())
 for mat in [coat(),detail('Cornea',.105),detail('Lip and blowhole',.42)]:me.materials.append(mat)
 me.polygons.foreach_set('material_index',np.array(mats,dtype=np.int32))
 me.polygons.foreach_set('use_smooth',np.ones(len(mats),bool))
 if pod:return animate_pod(me,p)
 animal=put(me)
 animal.rotation_mode='QUATERNION'
 poses=json.loads((run/'swim.json').read_text())
 for i,pose in enumerate(poses):
  animal.matrix_world=basis@Matrix(np.array(pose['matrix']).reshape(4,4).T)
  key(animal,i)
  if i%6:continue
  k=animal.shape_key_add(name='Stroke %03d'%i,from_mix=False)
  me.shape_keys.use_relative=False
  k.data.foreach_set('co',swim(p,pose,i/24).ravel())
  k.interpolation='KEY_CATMULL_ROM'
 k=animal.shape_key_add(name='Glide',from_mix=False)
 k.data.foreach_set('co',swim(p,poses[-1],383/24).ravel())
 k.interpolation='KEY_CATMULL_ROM'
 me.shape_keys.driver_add('eval_time').driver.expression='(frame-1)*10/6'
 mod=animal.modifiers.new('Smooth silhouette','SUBSURF')
 mod.levels=1
 mod.render_levels=1
 sc.camera.data.dof.use_dof=True
 sc.camera.data.dof.focus_object=animal
 sc.camera.data.dof.aperture_fstop=3.2
 return animal

def node(tag,x,y,label='',**params):
 n=tree.nodes.new('ShaderNode'+tag)
 n.location=(x,y)
 n.label=label
 for key,val in params.items():setattr(n,key,val)
 return n
def link(src,target):
 if hasattr(src,'is_output'):tree.links.new(src,target)
 else:target.default_value=src
def calc(op,a,c,x,y):
 n=node('Math',x,y,operation=op)
 link(a,n.inputs[0]);link(c,n.inputs[1])
 return n.outputs[0]
def light(name,xyz,energy,size,color):
 a=put(b.data.lights.new(name,'AREA'))
 a.location=xyz
 a.rotation_euler=(Vector((0,12,-6))-a.location).to_track_quat('-Z','Y').to_euler()
 a.data.energy=energy
 a.data.shape='DISK'
 a.data.size=size
 a.data.color=color
 return a

def ground():
 global tree
 light('Surface • softbox',(-3,8,.7),440,6,(.36,.81,1))
 light('Scattered skylight',(5,5,-3.8),175,5,(.42,.81,1))
 light('Sunward edge',(1,16,-.8),490,5.5,(.36,.86,1))
 # After entry a directional water column replaces the flat world colour.
 tree=sc.world.node_tree
 bg=next(n for n in tree.nodes if n.type=='BACKGROUND')
 old=bg.inputs[0].links[0].from_socket
 direction=node('TexCoord',-1100,620).outputs['Generated']
 z=node('SeparateXYZ',-880,620)
 link(direction,z.inputs[0])
 ramp=node('ValToRGB',-450,600,'Depth gradient')
 ramp.color_ramp.elements[0].color=(.0005,.004,.009,1)
 ramp.color_ramp.elements[1].color=(.006,.102,.135,1)
 link(calc('MULTIPLY_ADD',z.outputs[2],.78,-660,600),ramp.inputs[0])
 ramp.inputs[0].links[0].from_node.inputs[2].default_value=.41
 bgmix=node('MixRGB',-60,540)
 bgmix.inputs[0].driver_add('default_value').driver.expression='1 if frame>=82 else 0'
 link(old,bgmix.inputs[1]);link(ramp.outputs[0],bgmix.inputs[2]);link(bgmix.outputs[0],bg.inputs[0])
 bg.location=(200,500)
 next(n for n in tree.nodes if n.type=='OUTPUT_WORLD').location=(420,500)

def material(name):
 global tree
 mat=b.data.materials.new(name);mat.use_nodes=True
 tree=mat.node_tree
 tree.nodes.clear()
 bs=node('BsdfPrincipled',180,200,'Submerged surface')
 bs.inputs['IOR'].default_value=1.15
 bs.inputs['Specular IOR Level'].default_value=.46
 # Beer attenuation plus blue-green in-scattering on the viewing ray.
 dist=node('CameraData',100,-600)
 d=calc('MAXIMUM',0.,calc('SUBTRACT',dist.outputs['View Distance'],3.,330,-600),520,-600)
 tr=calc('EXPONENT',calc('MULTIPLY',d,-.114,720,-600),0,910,-600)
 fog=node('Emission',580,380,'Water column')
 fog.inputs[0].default_value=(.001,.033,.047,1)
 mix=node('MixShader',1160,210)
 link(tr,mix.inputs[0]);link(fog.outputs[0],mix.inputs[1]);link(bs.outputs[0],mix.inputs[2])
 link(mix.outputs[0],node('OutputMaterial',1390,210).inputs[0])
 return mat,bs
def detail(name,rough):
 mat,bs=material(name)
 bs.inputs['Base Color'].default_value=(.0014,.0023,.003,1)
 bs.inputs['Roughness'].default_value=rough
 bs.inputs['IOR'].default_value=1.45
 return mat
def coat():
 mat,bs=material('Orca • pigment, polished skin and healed rake marks')
 im=b.data.images.load(str(out/'orca-skin/pigment-roughness-height.png'))
 im.colorspace_settings.name='Non-Color'
 im.pack()
 tex=node('TexImage',-1450,260,'4K · pigment / roughness / relief',image=im)
 sep=node('SeparateColor',-1090,230,'Skin channels')
 link(tex.outputs[0],sep.inputs[0])
 pigment=calc('POWER',sep.outputs[0],2.08,-810,400)
 link(calc('ADD',sep.outputs[1],.072,-670,-30),bs.inputs['Roughness'])
 bump=node('Bump',-140,-290,'Skin relief')
 bump.inputs['Distance'].default_value=.008
 bump.inputs['Strength'].default_value=.68
 link(sep.outputs[2],bump.inputs['Height'])
 link(bump.outputs[0],bs.inputs['Normal'])
 pos=node('NewGeometry',-1520,930).outputs['Position']
 if pod:
  field_light(pos,bs,pigment)
  return mat
 caustic=node('TexVoronoi',-1220,930,'Moving shafts',feature='DISTANCE_TO_EDGE',voronoi_dimensions='4D')
 caustic.inputs['Scale'].default_value=1.22
 caustic.inputs['W'].driver_add('default_value').driver.expression='frame/125'
 link(pos,caustic.inputs['Vector'])
 streak=calc('POWER',calc('MAXIMUM',0,calc('SUBTRACT',1,calc('MULTIPLY',caustic.outputs[0],6.,-960,930),-760,930),-560,930),3.,-355,930)
 gain=calc('ADD',.92,calc('MULTIPLY',streak,.43,-140,930),70,930)
 link(calc('MULTIPLY',gain,pigment,-260,460),bs.inputs[0])
 link(calc('MULTIPLY',streak,.007,-200,680),bs.inputs['Emission Strength'])
 bs.inputs['Emission Color'].default_value=(.2,.74,1,1)
 return mat

def animate_pod(mesh,p):
 track=json.loads((run/'frames/track.json').read_text())
 for j,name in enumerate(('Lead','Companion','Near pass')):
  me=mesh.copy() if j<2 else mesh
  animal=put(me)
  animal.name=name
  animal.rotation_mode='QUATERNION'
  if j==0:hero=animal
  start,end,step=(120,236,2) if j==2 else (81,383,4)
  for i,hidden in [(start-1,True),(start,False),(end,False),(end+1,True)]:
   for attr in ['hide_render','hide_viewport']:
    setattr(animal,attr,hidden)
    animal.keyframe_insert(data_path=attr,frame=i+1)
  for i in range(start,end+1):
   pose=track[i]['animals'][j]
   animal.matrix_world=basis@Matrix(np.array(pose['matrix']).reshape(4,4).T)
   key(animal,i)
   animal.keyframe_insert(data_path='scale',frame=i+1)
   if (i-start)%step and i!=end:continue
   k=animal.shape_key_add(name='Stroke %03d'%i,from_mix=False)
   me.shape_keys.use_relative=False
   k.data.foreach_set('co',swim(p,pose,pose['time']).ravel())
   k.interpolation='KEY_CATMULL_ROM'
   me.shape_keys.eval_time=k.frame
   me.shape_keys.keyframe_insert(data_path='eval_time',frame=i+1)
  animal.modifiers.new('Smooth silhouette','SUBSURF').render_levels=1
 dof=sc.camera.data.dof
 dof.use_dof=True
 dof.focus_object=hero
 for frame,stop in [(1,4.),(131,4.),(155,.39),(207,.39),(230,4.)]:
  dof.aperture_fstop=stop
  dof.keyframe_insert(data_path='aperture_fstop',frame=frame)
 return hero

def field_light(pos,bs,pigment):
 # Project along the refracted beam in Blender Z-up coordinates.
 sep=node('SeparateXYZ',-2160,1570)
 link(pos,sep.inputs[0])
 x,y,z=sep.outputs
 uv=node('CombineXYZ',-1360,1410)
 for j,(axis,slope,sign,centre) in enumerate([(x,.412,1.,8.),(y,-.347,1.,-4.4)]):
  v=calc('ADD',axis,calc('MULTIPLY',slope,z,-1980,1690-j*220),-1800,1640-j*220)
  link(calc('DIVIDE',calc('ADD',v,centre,-1650,1640-j*220),14.,-1490,1640-j*220),uv.inputs[j])
 img=b.data.images.load(str(run/'frames/field0081.png'))
 img.source='SEQUENCE'
 img.colorspace_settings.name='Non-Color'
 tex=node('TexImage',-1130,1600,'Refracted energy at three depths',image=img,extension='CLIP')
 tex.image_user.frame_start=82
 tex.image_user.frame_offset=80
 tex.image_user.frame_duration=303
 tex.image_user.use_auto_refresh=True
 link(uv.outputs[0],tex.inputs[0])
 split=node('SeparateColor',-800,1570)
 link(tex.outputs[0],split.inputs[0])
 flux=split.outputs[0]
 for j in (1,2):
  mix=node('MixRGB',-480+210*j,1770)
  link(calc('DIVIDE',calc('ADD',z,1.31+1.38*(j-1),-800,1190-j*180),-1.38,-570,1190-j*180),mix.inputs[0])
  link(flux,mix.inputs[1]);link(split.outputs[j],mix.inputs[2])
  flux=mix.outputs[0]
 dot=node('VectorMath',-560,1280,operation='DOT_PRODUCT')
 link(pos.node.outputs['Normal'],dot.inputs[0])
 dot.inputs[1].default_value=(-.363,.306,.88)
 lit=calc('MAXIMUM',dot.outputs['Value'],0,-310,1190)
 streak=calc('MAXIMUM',calc('SUBTRACT',flux,.10,135,1540),0,310,1540)
 link(pigment,bs.inputs[0])
 link(calc('MULTIPLY',calc('MULTIPLY',lit,streak,490,1340),.48,690,1340),bs.inputs['Emission Strength'])
 bs.inputs['Emission Color'].default_value=(.46,.89,1,1)

def suspension():
 # Tiny flecks travel with the current. True scene depth supplies parallax and defocus.
 global tree
 rng=np.random.default_rng(1187)
 count=3400
 xyz=rng.uniform((-8,3.2,-10),(8,17,-.57),(count,1,3))
 radius=(.00085+.0046*rng.random((count,1,1))**3)
 unit=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)])
 verts=xyz+radius*unit
 face=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(0,5,2),(2,5,1),(1,5,3),(3,5,0)])
 faces=(face[None,:,:]+6*np.arange(count)[:,None,None]).reshape(-1,3)
 mesh=b.data.meshes.new('Suspension • drifting plankton')
 mesh.from_pydata(verts.reshape(-1,3).tolist(),[],faces.tolist())
 mesh.update()
 obj=put(mesh)
 obj.visible_shadow=False
 obj.visible_diffuse=False
 for i in (1,384):
  obj.location=(i*.0018,i*.0004,-i*.00056)
  obj.keyframe_insert(data_path='location',frame=i)
 mat=b.data.materials.new('Suspension • distant glints')
 mesh.materials.append(mat)
 mat.use_nodes=True
 tree=mat.node_tree
 tree.nodes.clear()
 c=node('CameraData',-780,160).outputs['View Distance']
 fade=calc('EXPONENT',calc('MULTIPLY',c,-.28,-560,180),0,-360,180)
 em=node('Emission',-100,60)
 em.inputs[0].default_value=(.16,.51,.59,1)
 link(fade,em.inputs[1])
 link(em.outputs[0],node('OutputMaterial',140,70).inputs[0])

if '--load' in sys.argv:sc=open_scene(scene_path)
else:
 sc=open_scene(source/'Any-Water-Dive.blend')
 camera();ground();animal=anatomy();suspension()
 sc.render.resolution_x,sc.render.resolution_y=(1152,648) if pod else (1920,1080)
 sc.cycles.samples=6 if pod else 16
 sc.cycles.use_denoising=True
 sc.cycles.max_bounces=2
 sc.cycles.use_adaptive_sampling=False
 sc.cycles.denoiser='OPTIX'
 sc.cycles.denoising_use_gpu=True
 sc.render.filepath=str(plates)+'/'
 sc.frame_set(256)
 sc.view_settings.exposure=.25
 sc.render.image_settings.file_format='PNG'
 b.context.view_layer.objects.active=animal
 animal.select_set(True)
 for area in b.context.screen.areas:
  if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
 b.ops.wm.save_as_mainfile(filepath=str(scene_path),relative_remap=True)

if '--load' not in sys.argv or '--pack' in sys.argv:
 # Carry the latest field mix when editing or scrubbing in Blender.
 # Render from the camera even when a sound strip is present.
 sc.render.use_sequencer=False
 editor=sc.sequence_editor_create()
 audio=editor.strips.get('Encounter • hydrophone')
 wav=out/'orca/Encounter.wav'
 if audio is None:
  audio=editor.strips.new_sound('Encounter • hydrophone',str(wav),channel=1,frame_start=1)
 elif not audio.sound.packed_file or audio.sound.packed_file.data!=wav.read_bytes():
  audio.sound=b.data.sounds.load(str(wav),check_existing=False)
 if not audio.sound.packed_file:audio.sound.pack()
 assert audio.sound.packed_file.data==wav.read_bytes()
 sc.render.filepath='//cycles/'
 cache=next(m for obj in sc.objects for m in obj.modifiers if m.type=='MESH_CACHE')
 cache.filepath=b.path.relpath(str(source/'ocean.mdd'))
 assert Path(b.path.abspath(cache.filepath)).is_file()
 b.ops.wm.save_as_mainfile(filepath=str(scene_path),relative_remap=False)
if '--preview' in sys.argv:
 sc.render.resolution_percentage=67
 sc.cycles.samples=4
if '--movie' in sys.argv:
 sc.cycles.samples=5
 sc.cycles.max_bounces=1
 sc.render.image_settings.file_format='JPEG'
 sc.render.image_settings.quality=98
 sc.render.resolution_percentage=100
 folder=run/'blender-frames'
 folder.mkdir(exist_ok=True)
 for i in (dict.fromkeys([181,255,145,324,*range(81,384)]) if pod else range(81,384)):
  path=folder/f'{i:04d}.jpg'
  if path.exists():continue
  sc.frame_set(i+1)
  sc.render.filepath=str(path)
  b.ops.render.render(write_still=True)
  print('ORCA',i,flush=True)
elif '--frames' in sys.argv:
 for i in map(int,sys.argv[sys.argv.index('--frames')+1:]):
  sc.frame_set(i+1)
  sc.render.filepath=str(plates/f'{i:04d}.png')
  b.ops.render.render(write_still=True)
  print('ORCA',i,flush=True)
