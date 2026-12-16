"""Build an editable Cycles encounter from the same shot, anatomy and pigment as WebGL."""
import bpy as b, numpy as np, json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector

here=Path(__file__).resolve().parent
out=here.parents[1]/'out'
run=out/'orca-skin'
plates=run/'cycles'
plates.mkdir(exist_ok=True)
source=out/'submerge'
scene_path=run/'Orca-Underwater.blend'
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

def swim(p,pose,t):
 x,h,z=p.T
 u=np.clip((x+3.64249)/7.16146,0,1)
 j=np.minimum((64*u).astype(int),63)
 bones=np.array(pose['bones'])
 bx,by,r,w=(bones[j]+(bones[j+1]-bones[j])*(64*u-j)[:,None]).T
 def smooth(a,b,v):
  k=np.clip((v-a)/(b-a),0,1)
  return k*k*(3-2*k)
 swing=smooth(.72,1.26,abs(z))*smooth(.55,.72,u)*(-.18+.21*np.sin(.62*t*1.74+.32*np.sign(z)))
 flex=(1-smooth(.035,.119,u))*abs(z)*.129*np.sin(t*1.74-4.7)
 taper=1-.35*np.exp(-((x+2.51)*1.54)**2)
 y=h*taper+swing*.59+flex
 dorsal=smooth(.73,1.97,h)**2
 xx=bx-y*np.sin(r)-.31*(1-smooth(-3.3,-1.35,x))-.12*dorsal
 zz=z*(1.16+(taper-1.16)*smooth(-3.18,-2.92,x))+w+.127*dorsal
 return np.stack([xx,by+y*np.cos(r),zz],axis=1).astype('f')

def anatomy():
 data=(here/'orca.glb').read_bytes()
 size=struct.unpack_from('<I',data,12)[0]
 doc=json.loads(data[20:20+size])
 def attr(i,n,dtype='<f4'):
  a=doc['accessors'][i]
  start=28+size+doc['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)
  count=a['count']*(1 if a['type']=='SCALAR' else n)
  return np.frombuffer(data,dtype,count=count,offset=start).reshape(-1,n)
 points,faces,uvs,mats=[],[],[],[]
 start=0
 for obj in doc['nodes']:
  if 'mesh' not in obj:continue
  prim=doc['meshes'][obj['mesh']]['primitives'][0]
  a=prim['attributes']
  pos=attr(a['POSITION'],3)+obj.get('translation',[0,0,0])
  if prim['material']==2:pos[:,2]+=.01*np.sign(obj['translation'][2])
  idx=attr(prim['indices'],3,'<u2')
  uv=attr(a['TEXCOORD_0'],2)[idx.ravel()].copy()
  uv[:,1]=1-uv[:,1]
  # Weld UV splits and preserve the UVs per loop.
  _,first,remap=np.unique(pos.round(5),axis=0,return_index=True,return_inverse=True)
  points.append(pos[first])
  faces.append(remap.ravel()[idx]+start)
  uvs.append(uv)
  mats.extend([0 if prim['material']==0 else 1 if prim['material']==2 else 2]*len(idx))
  start+=len(first)
 p=np.vstack(points)
 me=b.data.meshes.new('Orcinus orca • 7.16 m')
 me.from_pydata(p.tolist(),[],np.vstack(faces).tolist())
 me.update()
 me.uv_layers.new(name='Skin').data.foreach_set('uv',np.vstack(uvs).ravel())
 for mat in [coat(),detail('Cornea',.105),detail('Lip and blowhole',.42)]:me.materials.append(mat)
 me.polygons.foreach_set('material_index',np.array(mats,dtype=np.int32))
 me.polygons.foreach_set('use_smooth',np.ones(len(mats),bool))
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
 im=b.data.images.load(str(run/'pigment-roughness-height.png'))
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
 sc.render.resolution_x,sc.render.resolution_y=1920,1080
 sc.cycles.samples=16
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
 for i in range(81,384):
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
