"""Build the submerged surface directly in Cycles. Animation inputs are scalar data,
never rendered frames. All optical terms depend on the current view and hit position.
"""
import bpy as b
import numpy as np
from pathlib import Path
import math,sys

out=Path(__file__).resolve().parents[2]/'out'
root=out/'underface'
fields=root/'fields'
folder=root/'cycles'
folder.mkdir(exist_ok=True)
path=root/'AnyWater-Underside.blend'
b.ops.wm.open_mainfile(filepath=str(path if '--load' in sys.argv else out/'orca-pod/Orca-Pod.blend'))
sc=b.context.scene
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
sc.cycles.device='GPU'
sc.render.use_persistent_data=True

# Small shader graph vocabulary. Scalar/vector types map to native Blender nodes.
def socket(a):return a.s if isinstance(a,F) else a
def link(src,dst):
 a=socket(src)
 if isinstance(a,b.types.NodeSocket):tree.links.new(a,dst)
 else:dst.default_value=a
def node(tag,*args,**props):
 n=tree.nodes.new('ShaderNode'+tag)
 for key,val in props.items():setattr(n,key,val)
 for j,v in enumerate(args):link(v,n.inputs[j])
 return n
def layout(group):
 columns={}
 for n in group.nodes:
  col=1+max((columns.get(l.from_node,0) for i in n.inputs for l in i.links),default=-1)
  columns[n]=col
 rows={}
 for n,c in columns.items():
  y=rows.get(c,0)
  n.location=(c*245-3000,-y)
  rows[c]=y+(430 if n.type in ['TEX_IMAGE','GROUP'] else 245)

class F:
 def __init__(self,s):self.s=s
 def __add__(a,b):return op('ADD',a,b)
 def __sub__(a,b):return op('SUBTRACT',a,b)
 def __mul__(a,b):return op('MULTIPLY',a,b)
 def __truediv__(a,b):return op('DIVIDE',a,b)
 def __rsub__(a,b):return op('SUBTRACT',b,a)
 def __neg__(a):return a*(-1.)
 def __pow__(a,b):return op('POWER',a,b)
 __radd__=__add__
 __rmul__=__mul__
def op(name,*args):return F(node('Math',*args,operation=name).outputs[0])
def mad(a,b,c):return op('MULTIPLY_ADD',a,b,c)
def sat(a):return F(node('Clamp',a).outputs[0])
def pos(a):return op('MAXIMUM',0.,a)
def exp(a):return op('EXPONENT',a)
def smooth(a,b,x):
 u=sat((x-a)/(b-a))
 return u*u*mad(-2.,u,3.)
def combo(x,y,z=0):return node('CombineXYZ',x,y,z).outputs[0]
def split(v):return [F(k) for k in node('SeparateXYZ',v).outputs]
def vec(name,*args):return node('VectorMath',*args,operation=name).outputs[0]
def scale(a,x):
 v=node('VectorMath',a,operation='SCALE')
 link(x,v.inputs['Scale'])
 return v.outputs[0]
def dot(a,b):return F(node('VectorMath',a,b,operation='DOT_PRODUCT').outputs['Value'])
def norm(a):return vec('NORMALIZE',a)
def add(a,*args):
 for v in args:a=vec('ADD',a,v)
 return a
def mul(a,b):return vec('MULTIPLY',a,b)
def blend(a,b,t):return add(a,scale(vec('SUBTRACT',b,a),t))
def unit(v):return tuple(np.array(v)/np.linalg.norm(v))
def image(name,coord,label='',seq=True):
 file=fields/(name+'0081.png' if seq else name)
 im=b.data.images.load(str(file),check_existing=True)
 if seq:im.source='SEQUENCE'
 im.colorspace_settings.name='Non-Color'
 n=node('TexImage',coord,image=im,label=label or name)
 if seq:
  n.image_user.frame_start=82
  n.image_user.frame_offset=80
  n.image_user.frame_duration=303
  n.image_user.use_auto_refresh=True
 return n.outputs[0]
def noise(x,y):
 def axis(a):
  u=op('FRACT',a)
  return (op('FLOOR',a)+u*u*mad(-2,u,3)+512.5)/1024
 return split(image('lattice.png',combo(axis(x),axis(y)),'Cubic lattice',False))[0]

def march():
 # A reusable quadrature sample. The shaders use a 32 m receiver field at -2.8 m.
 global tree
 outer=tree
 tree=b.data.node_groups.new('Water • scatter along the visible ray','ShaderNodeTree')
 for k in ['Origin X','Origin Y','Origin Z','Ray X','Ray Y','Ray Z','Distance']:
  tree.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocketFloat')
 tree.interface.new_socket(name='Light',in_out='OUTPUT',socket_type='NodeSocketFloat')
 x,y,z,dx,dy,dz,t=[F(s) for s in list(tree.nodes.new('NodeGroupInput').outputs)[:7]]
 h=mad(t,dy,y)
 u=mad(t,dx,x)+.412*(2.8+h)
 v=mad(t,dz,z)+.347*(2.8+h)
 def flux(a,b,lod):
  r,g,blue=split(image('Flux',combo(a/32+.5,b/32+.5),'Wave focus'))
  return 5*(r+(g-r)*sat(lod)+(blue-g)*sat(lod-1))
 beam=flux(u,v,.07+.046*t)
 edge=op('MAXIMUM',op('ABSOLUTE',u),op('ABSOLUTE',v))
 visibility=beam+(.63-beam)*smooth(.38*32,16,edge)
 gate=flux(u+.12*v,.19*v-6.,-.12+.042*t)
 lanes=.24+1.19*smooth(.18,1.42,gate)
 scatter=exp(-.118*t+.89*op('MINIMUM',h,0.))
 value=(.08+visibility*lanes)*scatter
 link(value,tree.nodes.new('NodeGroupOutput').inputs[0])
 layout(tree)
 g=tree
 tree=outer
 return g

def water():
 global tree
 mat=b.data.materials.new('AnyWater • refracted sea • 32 samples')
 mat.use_nodes=True
 mat.cycles.emission_sampling='NONE'
 tree=mat.node_tree
 tree.nodes.clear()
 geo=node('NewGeometry')
 ray=scale(geo.outputs['Incoming'],-1.)
 # Convert Z-up Blender to ocean coordinates (X right, Y up, -Z forward).
 a,d,h=split(ray)
 ray=combo(a,h,-d)
 dist=F(node('CameraData').outputs['View Distance'])
 wx,wy,wz=split(geo.outputs['Position'])
 origin=(wx-dist*a,wz-dist*h,dist*d-wy)
 x,z,_=split(node('TexCoord').outputs['UV'])
 time=node('Value').outputs[0]
 time.driver_add('default_value').driver.expression='(frame-1)/24'
 sec=F(time)
 t=64.1+sec*.78
 slick=smooth(.3,.7,noise(x*.006+t*.01,z*.006+t*.01))
 grad=[]
 fold=[]
 for j,(period,gain) in enumerate([(600,1.),(85,1.),(12,.92*(.75+.25*slick)),(2.1,.63*(.4+.6*slick))]):
  u,v,w=split(image('Band%d_'%j,combo(x/period,z/period),'Slope and compression • %g m'%period))
  amp=gain*(.2 if j==3 else 2.5)
  grad.append(((u-.5)*amp,(v-.5)*amp))
  if j<3:fold.append(w*2)
 foam=sat((2.33-sum(fold))*2.05)
 px,pz=7.5*x-.84*t,11.4*z-1.45*t
 q=noise(.57*px,.57*pz)
 fx=noise(px+3*q,pz+3*q)-.5
 fz=noise(pz*1.57+2.3*q,px*1.57+2.3*q)-.5
 fx2=fx+.57*(noise(4*px+fx,4*pz+fz)-.5)
 fz2=fz+.57*(noise(2.8*pz+q,2.8*px+q)-.5)
 n=norm(combo(-sum(g[0] for g in grad)-.19*fx2,1,-sum(g[1] for g in grad)-.19*fz2))
 ci=sat(dot(ray,n))
 eta=1.333
 k=1.-eta*eta*(1-ci*ci)
 ct=op('SQRT',op('MAXIMUM',k,.00001))
 rs=(eta*ci-ct)/(eta*ci+ct)
 rp=(ci-eta*ct)/(ci+eta*ct)
 width=.012+.105*smooth(1.,17.,dist)
 transmission=smooth(-width,width,k)*(1-.5*(rs*rs+rp*rp))
 bent=norm(add(scale(ray,eta),scale(n,ct-eta*ci)))
 bx,by,bz=split(bent)
 sky=image('Sky.hdr',combo(op('ARCTAN2',bx,-bz)*.15915494+.5,op('ARCSINE',sat(by))*.31830988+.5),'Refracted sky',False)
 ang=pos(1-dot(bent,unit((-.7,1.12,-.59))))
 light=add(mul(sky,(5.6,6.4,5.15)),scale((2.76,1.29,1.06),10*exp(-515*ang)+1.35*exp(-75*ang)))
 mirror=vec('REFLECT',ray,n)
 def lobe(v,d,p):return pos(dot(v,unit(d)))**p
 sun=lobe(ray,(-.42,.24,-.87),6)
 reflected=blend((.002,.012,.023),(.024,.06,.082),smooth(-.97,.14,split(mirror)[1]))
 reflected=add(reflected,scale((.28,.53,.55),((1-ci)**3+.12)*(.09+.35*sun)))
 underside=add(blend(reflected,mul(light,(1.07,1.,.96)),transmission),
  scale((.28,.4,.42),lobe(mirror,(-.39,-.45,-.83),22)*(.17+.83*sun)))
 lace=noise(x*6+.18*fx2,z*6+.18*fz2)+.54*noise(x*21+.1*t,z*21+.1*t)+.32*noise(x*64,z*64)
 white=0
 for ex,ez,start in [(1.2,-12.7,3.19),(-7.2,-15.3,5.25),(3.38,-13.85,7.05),(-6.7,-14.1,9.14),(7.05,-14.65,11.7)]:
  age=sec-start
  offset=combo((x-ex+.14*age)*1.25,(z-ez)*.69)
  head=1-smooth(.15,1.1,op('SQRT',dot(offset,offset))+.56*(lace-.91))
  white+=head*smooth(0,.52,age)*(1-smooth(1.12,3.75,age))
 froth=smooth(.26,.82,foam+white+.69*(lace-.91))
 underside=blend(underside,scale((.61,.84,.91),.21+.93*lace),froth)
 underside=add(underside,scale((.54,.75,.81),lobe(mirror,(-.38,-.19,-.91),85)*(.44+1.3*sun)),
               scale((.026,.065,.078),pos(lace-.39)*smooth(.15,.58,foam)))
 length=op('MINIMUM',dist,29.)
 group=march()
 samples=[]
 for j in range(32):
  step=node('Group',node_tree=group,label='Water column %02d'%(j+1))
  for value,inp in zip([*origin,a,h,-d,length*((j+.5)/32)],step.inputs):link(value,inp)
  samples.append(F(step.outputs[0]))
 while len(samples)>1:samples=[u+v for u,v in zip(samples[::2],samples[1::2])]
 shafts=samples[0]*(.015+.174*lobe(ray,(-.56,.34,-.87),5))*length/32
 trans=combo(*[exp(-j*length) for j in (.298,.109,.082)])
 deep=blend((.0004,.004,.011),(.005,.036,.077),smooth(-.51,.31,h))
 rgb=add(add(mul(scale(underside,1-smooth(14,29,dist)),trans),mul(deep,vec('SUBTRACT',(1,1,1),trans))),
         scale((.51,.73,.84),shafts))
 toned=combo(*[(pos(channel)/(pos(channel)+.63))**1.18 for channel in split(rgb)])
 link(node('Emission',toned,1.).outputs[0],node('OutputMaterial').inputs[0])
 layout(tree)
 return mat


def install():
 ocean=next(o for o in sc.objects if any(m.type=='MESH_CACHE' for m in o.modifiers))
 cache=ocean.modifiers[0]
 cache.filepath=str(fields/'Ocean.mdd')
 cache.play_mode='SCENE'
 cache.frame_start=82
 data=ocean.data
 idx=np.empty(len(data.loops),'i')
 data.loops.foreach_get('vertex_index',idx)
 points=np.empty((len(data.vertices),3),'f')
 data.vertices.foreach_get('co',points.ravel())
 uv=data.uv_layers.new(name='Undisturbed XZ')
 uv.data.foreach_set('uv',(points[idx,:2]*np.float32([1,-1])).ravel())
 uv.active_render=True
 mat=water()
 ocean.data.materials[0]=mat
 b.ops.mesh.primitive_cube_add(size=150)
 sky=b.context.object
 sky.name='Open water • beyond 29 m'
 sky.visible_shadow=sky.visible_diffuse=sky.visible_glossy=False
 sky.data.materials.append(mat)
 sc.camera.data.sensor_width=41.2
 sc.world.cycles.sampling_method='NONE'
 sc.view_settings.view_transform='Standard'
 sc.view_settings.look='None'
 sc.view_settings.exposure=0.
 sc.frame_start=82
 sc.frame_end=384
 sc.frame_set(146)
 sc.render.filepath='//cycles/'
 sc.render.resolution_x,sc.render.resolution_y=1920,1080
 sc.cycles.samples=7
 sc.cycles.max_bounces=1
 sc.cycles.use_denoising=True
 sc.cycles.denoiser='OPTIX'
 sc.cycles.denoising_use_gpu=True
 sc.render.image_settings.file_format='JPEG'
 sc.render.image_settings.quality=99
 print('Saving Cycles node graph',flush=True)
 b.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=True)
if '--load' not in sys.argv:install()
if '--preview' in sys.argv:
 sc.render.resolution_percentage=60
 sc.cycles.samples=3
order=[145,255,324,181,105,365]
if '--all' in sys.argv:order=list(dict.fromkeys(order+list(range(81,384))))
if '--frames' in sys.argv:order=list(map(int,sys.argv[sys.argv.index('--frames')+1:]))
for i in order:
 target=folder/(('test' if '--preview' in sys.argv else '')+f'{i:04}.jpg')
 if '--all' in sys.argv and target.exists():continue
 sc.frame_set(i+1)
 sc.render.filepath=str(target)
 b.ops.render.render(write_still=True)
 print('UNDER',i,flush=True)
