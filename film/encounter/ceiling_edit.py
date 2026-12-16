"""Finish three full HD renders. Shafts and the entire water interface are native.
The optical pass uses only independent bubble particles, lens and display transforms.
"""
import cv2 as cv,numpy as np,time,sys
from pod_stack import out,root as pod,stack,air,near_full,track,finish,smooth,read
from pod_story import vertical,encode,surface
root=out/'underface'
names=('AnyWater-Underside-Stack','AnyWater-Underside-Hero')
# The old pod was projected with a 20.6/18 lens. Reproject only the masks
# and sub-surface particles. These are not lighting or surface colour.
def lens_grid(width,height):
 y,x=np.mgrid[:height,:width].astype('f')
 x=(x+.5)/width-.5
 y=(y+.5)/height-.5
 r=1+.55*(x*x+y*y-.36)
 u,v=x*r,y*r
 return u,v,(1-1.02*(u*u+v*v))[:,:,None]

W,H=1138,640
u,v,vig=lens_grid(W,H)

def use_full_hd():
 global W,H,u,v,vig,air
 W,H=1920,1080
 u,v,vig=lens_grid(W,H)
 air=near_full

def sample(im,mag=1):
 h,w=im.shape[:2]
 return cv.remap(im,(.5+u*mag)*w-.5,(.5+v*mag)*h-.5,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE if mag==1 else cv.BORDER_CONSTANT)
def optics(i):
 if W==1920:
  cache=out/'release-work/optics'
  held=sample(read(cache/f'hold{i}.png')).astype('f')/255.
  plume=sample(read(cache/f'air{i}.png'))
 else:
  held=sample(read(pod/f'cache/hold{i:04}.png'),20.6/18).astype('f')/255.
  plume=sample(read(root/f'sim/air{i}.jpg'),20.6/18)
 mask=cv.GaussianBlur(held[:,:,2],(0,0),8.2*H/640)[:,:,None]
 body=cv.GaussianBlur(np.maximum(held[:,:,0],held[:,:,1]),(0,0),1.35*H/640)[:,:,None]
 plume=cv.GaussianBlur(plume,(0,0),.75 if W==1920 else .7).astype('f')*(1-body)*(1-mask)
 cloud=stack.project(i) if i<190 else None
 if cloud is not None:cloud=sample(cloud)[:,:,None]*(1-smooth(6,7.9,i/24))
 # Project the refracted sun into the current camera.
 m=np.array(track[i]['matrix']).reshape(4,4)
 beam=m[:3,:3]@np.array([-.363,.88,-.306])
 uv=beam[:2]*[1,-1]/(max(-beam[2],.001)*np.tan(np.deg2rad(track[i]['fov'])*.5))
 return mask,body,plume,cloud,uv

def lens(i,p,blender,common):
 mask,body,plume,cloud,uv=common
 # For delivery sample the original full-size plates directly.
 if p.shape[:2]!=(H,W):p=cv.resize(p,(W,H),interpolation=cv.INTER_AREA)
 rgb=sample(p).astype('f')
 if mask.max()>.01:
  soft=cv.GaussianBlur(cv.resize(rgb,(384,216),interpolation=cv.INTER_AREA),(0,0),3.6 if blender else 4.7,sigmaY=3.)
  rgb+=(cv.resize(soft,(W,H))-rgb)*np.minimum(mask*4.,1.)
  rgb=rgb*(1.-.26*mask)+mask*np.array([19.,13.,6.],'f')
 # A small amount of water between the eye and the skin catches scattered
 # skylight. Keep the native specular response on the animals.
 rgb+=np.array([9.,8.,3.],'f')*body*(1-mask)
 rgb+=plume
 if cloud is not None:rgb+=(np.array([244,222,149],'f')-rgb)*cloud
 small=cv.resize(rgb,(285,160),interpolation=cv.INTER_AREA)
 halo=cv.resize(cv.GaussianBlur(small,(0,0),3.2),(W,H))
 bloom=np.maximum(0.,halo-117.)*.49
 if abs(.5*uv[1])<1.25:
  center=(142.5+80*uv[0],80+80*uv[1])
  lit=smooth(148.,224.,small[:,:,1])
  acc=np.zeros_like(lit)
  for t in np.linspace(0,.935,26,endpoint=False):
   acc+=cv.warpAffine(lit,cv.getRotationMatrix2D(center,0.,1./(1.-t)),(285,160))*(1-.42*t)
  veil=np.clip((acc-1.25)/12,0,1)*(1-smooth(.52,1.25,abs(.5*uv[1])))
  bloom+=cv.resize(veil,(W,H))[:,:,None]*np.array([120,130,107],'f')
 rgb=np.clip((rgb-61.2)*1.12+57.12,0,255)
 rgb+=bloom*(1.-.86*rgb/255)
 rgb*=np.array([1.06,1.105,.825],'f')
 entry=1-smooth(3.43,4.24,i/24)
 if entry:
  rgb=cv.GaussianBlur(rgb,(0,0),entry*4*H/640+.01)
  rgb+=(np.array([158.,150.,102.],'f')+halo*.14-rgb)*(.54*entry)
 return np.clip(rgb*vig,0,255).astype('uint8')

def render(i):
 if i<81:return [surface(i,k) for k in ('ue16','blender','web')]
 proof='--preview' in sys.argv
 blender=root/'cycles'/(('test' if proof else '')+f'{i:04}.jpg')
 ue=root/('testue' if proof else 'ue')/f'{i:04}.png'
 if '--follow' in sys.argv:
  start=time.monotonic()
  while not (blender.exists() and blender.stat().st_size>1024 and blender.read_bytes()[-2:]==b'\xff\xd9' and ue.exists() and ue.stat().st_size>0):
   if time.monotonic()-start>360:raise TimeoutError(f'Waiting for frame {i}')
   time.sleep(1)
 common=optics(i)
 stamps=air.frame(i)
 sources=[read(ue),read(blender),read(pod/f'frames/{i:04}.jpg')]
 if not proof:assert all(s.shape==(1080,1920,3) for s in sources)
 imgs=[lens(i,sources[k],k==1,common) for k in range(2)]
 imgs.append(sources[2] if sources[2].shape[:2]==(H,W) else cv.resize(sources[2],(W,H),interpolation=cv.INTER_AREA))
 return [finish(i,p,stamps) for p in imgs]

if __name__=='__main__':
 if '--proof' in sys.argv:
  frames=[int(n) for n in sys.argv[sys.argv.index('--proof')+1:]]
  shots=[cv.resize(vertical(i,render(i)),(396,704),interpolation=cv.INTER_AREA) for i in frames]
  cv.imwrite(str(root/'proof.jpg'),np.hstack(shots),[cv.IMWRITE_JPEG_QUALITY,97])
 else:encode(render=render,work=root,names=names)
