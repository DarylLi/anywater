"""Build an editable Cycles shot from cached wave geometry and the camera path."""
import bpy as b, math, numpy as np, json, sys
from pathlib import Path
from mathutils import Matrix,Vector
base=Path(__file__).resolve().parents[1]/'out/submerge'
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=5
sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y=1536,864
sc.render.resolution_percentage=100
sc.render.fps=24
sc.frame_start=1
sc.frame_end=288
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.compression=10
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.75
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for device in prefs.devices: device.use=device.type=='OPTIX'
sc.cycles.device='GPU'
track=json.loads((base/'track.json').read_text())
def put(data):
 obj=b.data.objects.new(data.name,data)
 sc.collection.objects.link(obj)
 return obj
cam=put(b.data.cameras.new('Waterline • matched 24 fps'))
sc.camera=cam
cam.data.sensor_fit='HORIZONTAL'
cam.data.sensor_width=36
cam.data.clip_start=.036
cam.data.clip_end=1200
cam.rotation_mode='QUATERNION'
basis=Matrix.Rotation(math.pi/2,4,'X')
for frame,d in enumerate(track,1):
 cam.matrix_world=basis @ Matrix(np.array(d['matrix']).reshape(4,4).T)
 cam.data.lens=18/(16/9*math.tan(math.radians(d['fov'])/2))
 for prop in ('location','rotation_quaternion'):cam.keyframe_insert(data_path=prop,frame=frame)
 cam.data.keyframe_insert(data_path='lens',frame=frame)
axis=np.load(base/'axis.npy')
x,y=np.meshgrid(axis,axis+3)
n=len(axis)
me=b.data.meshes.new('FFT surface • 6.25 cm near field')
v=np.stack([x,y,np.zeros_like(x)],2).astype('f')
me.vertices.add(x.size)
me.vertices.foreach_set('co',v.ravel())
ids=np.arange(x.size,dtype=np.int32).reshape(n,n)[:-1,:-1].ravel()
loops=(ids[:,None]+np.array([0,1,n+1,n],np.int32)).ravel()
me.loops.add(len(loops));me.loops.foreach_set('vertex_index',loops)
me.polygons.add(len(ids));me.polygons.foreach_set('loop_start',np.arange(len(ids),dtype=np.int32)*4)
me.polygons.foreach_set('use_smooth',np.ones(len(ids),bool));me.update()
o=put(me)
cache=o.modifiers.new('288 FFT frames','MESH_CACHE')
cache.cache_format='MDD'
cache.filepath=str(base/'ocean.mdd')
cache.frame_start=1
cache.forward_axis='POS_Y'
cache.up_axis='POS_Z'
sky=b.data.images.load(str(base/'Sky.hdr'))
sky.pack()
def bind(target,source):
 if hasattr(source,'is_output'):tree.links.new(source,target)
 else:target.default_value=source
def node(tag,*values,**attrs):
 global row
 a=tree.nodes.new('ShaderNode'+tag)
 for key,value in attrs.items():setattr(a,key,value)
 for i,value in enumerate(values):
  if value is not None:bind(a.inputs[i],value)
 a.location=(row%9*255,-(row//9)*430)
 row+=1
 return a
def m(op,x,y=None):return node('Math',x,y,operation=op).outputs[0]
def vec(op,x,y=None,z=None):
 a=node('VectorMath',x,y,z,operation=op)
 return a.outputs[1 if op in ['DOT_PRODUCT','LENGTH'] else 0]
def scale(x,f):
 a=node('VectorMath',x,operation='SCALE')
 bind(a.inputs['Scale'],f)
 return a.outputs[0]
def mix(x,y,k):return vec('ADD',scale(x,m('SUBTRACT',1,k)),scale(y,k))
def env(direction):
 p=node('SeparateXYZ',direction)
 u=m('ADD',.5,m('MULTIPLY',m('ARCTAN2',p.outputs[0],p.outputs[1]),1/math.tau))
 v=m('ADD',.5,m('MULTIPLY',m('ARCSINE',p.outputs[2]),1/math.pi))
 uv=node('CombineXYZ',u,v,0).outputs[0]
 return node('TexImage',uv,image=sky,extension='EXTEND').outputs[0]
def timed():
 a=node('Value').outputs[0]
 a.driver_add('default_value').driver.expression='(frame-1)/24'
 return a
sc.world=b.data.worlds.new('Cloud canopy • deep water')
sc.world.use_nodes=True
tree=sc.world.node_tree
tree.nodes.clear()
row=0
d=node('TexCoord').outputs['Generated']
d=vec('NORMALIZE',d)
below=m('GREATER_THAN',timed(),3.35)
worldmix=mix(env(d),(.0009,.042,.068),below)
node('OutputWorld',node('Background',worldmix,1).outputs[0])
water=b.data.materials.new('Sea glass • air and water')
water.use_nodes=True
me.materials.append(water)
tree=water.node_tree
tree.nodes.clear()
row=0
g=node('NewGeometry')
ray=scale(g.outputs['Incoming'],-1.)
distance=node('CameraData').outputs['View Distance']
time=timed()
cap=node('TexNoise',noise_dimensions='4D')
bind(cap.inputs['Vector'],g.outputs['Position'])
bind(cap.inputs['W'],m('MULTIPLY',.64,time))
cap.inputs['Scale'].default_value=13
cap.inputs['Detail'].default_value=2.3
bump=node('Bump')
bump.inputs['Strength'].default_value=.43
bump.inputs['Distance'].default_value=.022
bind(bump.inputs['Height'],cap.outputs[0])
normal=bump.outputs[0]
sun=tuple(Vector((.27,1,.62)).normalized())
def glint(direction,source,strength):
 return m('EXPONENT',m('MULTIPLY',strength,m('SUBTRACT',vec('DOT_PRODUCT',direction,source),1)))
ref=vec('REFLECT',ray,normal)
skycolor=env(ref)
rim=glint(ref,tuple(Vector((-.26,1,.24)).normalized()),66)
warm=glint(ref,sun,42)
lights=vec('ADD',scale((.4,1.7,2.6),rim),scale((2.5,1.64,.79),warm))
fres=node('Fresnel',1.333,normal).outputs[0]
top=mix((.001,.024,.047),vec('ADD',skycolor,lights),fres)
top=mix(top,(.12,.21,.29),m('SUBTRACT',1,m('EXPONENT',m('MULTIPLY',distance,-.005))))
bend=node('VectorMath',ray,normal,operation='REFRACT')
bind(bend.inputs['Scale'],1.333)
bent=bend.outputs[0]
light=vec('MULTIPLY',env(bent),(3.7,5.2,4.6))
light=vec('ADD',light,scale((3.1,2.1,1.54),glint(bent,sun,92)))
passage=m('MULTIPLY',vec('LENGTH',bent),m('SUBTRACT',1,fres))
sub=mix((.0008,.013,.026),light,passage)
def transmission(k):return m('EXPONENT',m('MULTIPLY',distance,-k))
tr=node('CombineXYZ',transmission(.39),transmission(.126),transmission(.082)).outputs[0]
deep=(.0009,.042,.068)
sub=vec('ADD',vec('MULTIPLY',sub,tr),vec('MULTIPLY',deep,vec('SUBTRACT',(1,1,1),tr)))
shaft=glint(ray,tuple(Vector((.165,.615,.771)).normalized()),22)
sub=vec('ADD',sub,scale((.033,.095,.107),shaft))
result=mix(top,sub,g.outputs['Backfacing'])
node('OutputMaterial',node('Emission',result,1.).outputs[0])
out=base/'blender'
out.mkdir(exist_ok=True)
sc.render.filepath=str(out/'')
sc.frame_set(195)
b.ops.wm.save_as_mainfile(filepath=str(base/'Any-Water-Dive.blend'),relative_remap=True)
ids=[28,80,81,132,200,262]
if '--all' in sys.argv:ids+=list(range(288))
for i in ids:
 path=out/f'{i:04d}.png'
 if path.exists() and '--all' in sys.argv:continue
 sc.frame_set(i+1)
 sc.render.filepath=str(path)
 b.ops.render.render(write_still=True)
 print('DIVE_FRAME',i,flush=True)
