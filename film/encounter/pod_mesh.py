"""Geometry and swimming math for Blender and the Unreal point cache."""
from pathlib import Path
import json,struct
import numpy as np
here=Path(__file__).resolve().parent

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

def primitives():
 data=(here/'orca.glb').read_bytes()
 size=struct.unpack_from('<I',data,12)[0]
 doc=json.loads(data[20:20+size])
 def attr(i,n,dtype='<f4'):
  a=doc['accessors'][i]
  start=28+size+doc['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)
  count=a['count']*(1 if a['type']=='SCALAR' else n)
  return np.frombuffer(data,dtype,count=count,offset=start).reshape(-1,n)
 for obj in doc['nodes']:
  if 'mesh' not in obj:continue
  prim=doc['meshes'][obj['mesh']]['primitives'][0]
  a=prim['attributes']
  pos=attr(a['POSITION'],3)+obj.get('translation',[0,0,0])
  if prim['material']==2:pos[:,2]+=.01*np.sign(obj['translation'][2])
  yield pos,attr(prim['indices'],3,'<u2'),attr(a['TEXCOORD_0'],2),prim['material'],attr(a['NORMAL'],3)
