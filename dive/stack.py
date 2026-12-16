"""Match the lens and project the same 3D bubble paths into the two native renders."""
import numpy as np,cv2 as cv,json,subprocess as sp,sys
from pathlib import Path
from near_air import NearAir, composite
cv.setNumThreads(5)
base=Path(__file__).resolve().parents[1]
out=base/'out'
src=out/'submerge'
poses=json.loads((src/'track.json').read_text())
labels=cv.imread(str(base/'film/trio-labels.png'),-1)
assert labels.shape==(1920,1080,4)
alpha=labels[:,:,3:4].astype('f')/255
art=labels[:,:,:3]*alpha
# Work to the same central crop in each panel.
W,H=1138,640
Y,X=np.mgrid[0:H,0:W].astype('f')
u=(X+.5)/W-.5;v=(Y+.5)/H-.5
r2=u*u+v*v
mask=1.-1.02*r2
gridX=(u*(1.+.55*(r2-.36))+.5)*W-.5
gridY=(v*(1.+.55*(r2-.36))+.5)*H-.5
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0.,1.)
 return q*q*(3.-2.*q)
seed=751
def random01():
 global seed
 seed=(1664525*seed+1013904223)%4294967296
 return seed/4294967296
x,y,z=np.array([random01() for i in range(32000*3)],dtype='f').reshape(-1,3).T
size=((z*179.6+x*56.9)%1)**4
def project(i):
 t=i/24
 data=poses[i]
 if data['depth']<=0:return None
 age=t-3.35
 pos=np.stack([14*x-7+.11*np.sin(y*12+.8*t),6*y-6.5+.065*t,12*z-9+.11*np.sin(z*12+.8*t)],1)
 rad=(.075+1.46*y*y)*(.85+.21*age)
 a=x*np.pi*2
 trail=np.arange(len(x))<13900
 pos[trail]=np.stack([np.cos(a)*rad+.056*np.sin(4.6*age+12*z)-.08*age,-.11-z*z*1.83+age*(.115+size*.33),np.sin(a)*rad-1.75+.056*np.sin(2.8*age+12*y)+age*.11],1)[trail]
 pockets=np.arange(len(x))>27300
 h=-5.9+5.2*z
 pos[pockets]=np.stack([np.where(x>.5,1.32,-1.48)+.45*np.cos(37*x)*y+.19*np.sin(1.9*h+.9*t+z),h+(.11+.24*size)*age,np.where(x>.5,-7.7,-5.9)+.47*np.sin(39*y)+.19*np.sin(1.3*h+.9*t+z)],1)[pockets]
 eye=np.asarray(data['eye'],dtype='f')
 view=(pos-eye)@np.array(data['matrix'],dtype='f').reshape(4,4)[:3,:3].T
 distance=np.linalg.norm(view,axis=1)
 valid=(view[:,2]<-.09)&(distance<10)&(pos[:,1]<-.12)
 view=view[valid]
 focal=.5*H/np.tan(np.deg2rad(data['fov'])*.5)
 xy=(view[:,:2]*np.array([focal,-focal])/(-view[:,2:3])+[W/2,H/2]).astype(np.int32)
 strength=np.where(trail,.68*smooth(-.31,.08,age)*(1-smooth(2.6,5.8,age))*(1-smooth(-.45,.05,pos[:,1])),np.where(pockets,.57,.27))
 strength*=smooth(.045,.23,distance)*(1-smooth(3.,10.,distance))*smooth(-.048,.055,data['depth'])
 diam=np.clip(.68*np.where(trail,1.5+6*size,1.6+5.2*size)[valid]/np.maximum(.18,-view[:,2]),1.,23.)
 opacity=strength[valid]
 vis=(xy[:,0]>0)&(xy[:,0]<W)&(xy[:,1]>0)&(xy[:,1]<H)&(opacity>.01)
 alpha=np.zeros((H,W),'f')
 for (px,py),d,o in zip(xy[vis],diam[vis],opacity[vis]):
  if d<1.7:alpha[py,px]=o*.44
  else:
   cv.circle(alpha,(int(px),int(py)),max(1,round(d*.5)),float(o)*.55,1)
   if d>=4:alpha[max(0,py-int(.32*d)),px]=o
 return cv.GaussianBlur(alpha,(3,3),.65)[:,:,None]
near=NearAir(poses,W,H)
def read_frame(i,n,w,h):
 file=src/n/(f'{i:04d}.'+('jpg' if n=='web' else 'png'))
 if poses[i]['depth']<=0:
  file=src/'crest'/('ue16' if n=='ue' else n)/f'{i:04d}.png'
 p=cv.imread(str(file))
 if p is None:raise FileNotFoundError(file)
 if p.shape[1]*9!=p.shape[0]*16:raise ValueError(f'Incorrect aspect ratio in {file}')
 return cv.resize(p,(w,h),interpolation=cv.INTER_AREA)

def panel(i,n,bubbles,stamps):
 img=read_frame(i,n,W,H)
 if n=='web' and poses[i]['depth']>0:return composite(img,stamps)[:,29:-29]
 depth=poses[i]['depth']
 t=i/24
 entry=smooth(3.15,3.36,t)*(1-smooth(3.43,4.24,t))
 rgb=img.astype('f')
 if depth>0:
  if bubbles is not None:rgb+=(np.array([244,222,149],'f')-rgb)*bubbles
  rgb=cv.remap(rgb,gridX,gridY,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
  if n=='blender':
   rgb*=np.array([1.01,.97,.89],'f')
  else:
   rgb*=np.array([1.07,1.02,1.12],'f')
  rgb*=mask[:,:,None]
  # Forward glow derived from this renderer's own bright facets.
  hi=cv.resize(rgb[:,:,1],(285,160),interpolation=cv.INTER_AREA)
  m=np.asarray(poses[i]['matrix']).reshape(4,4)
  beam=m[:3,:3]@np.array([.169,.742,-.649])
  center=np.array([142.5,80])+beam[:2]*[1,-1]*80/(max(-beam[2],.1)*np.tan(np.deg2rad(poses[i]['fov'])*.5))
  acc=np.zeros_like(hi)
  br=smooth(133,235,hi)
  for f in np.linspace(0,.89,23):
   acc+=cv.warpAffine(br,cv.getRotationMatrix2D(tuple(center),0,1/(1-f)),(285,160))*(1.-f*.48)
  rgb+=cv.resize(acc,(W,H))[:,:,None]*np.array([4.5,5.,4.1],'f')*np.maximum(0,1-rgb/260)
 else:rgb*=(1.-.32*r2)[:,:,None]
 if entry:
  rgb=cv.GaussianBlur(rgb,(0,0),entry*4+.01)
  rgb+=(np.array([162.,153.,111.],'f')-rgb)*(.59*entry)
 return composite(np.clip(rgb,0,255).astype('uint8'),stamps)[:,29:-29]
def stack(i):
 bubbles=project(i)
 stamps=near.frame(i)
 img=np.vstack([panel(i,key,bubbles,stamps) for key in ('ue','blender','web')])
 return (art+img*(1-alpha)+.5).astype('uint8')

def web_movie():
 w,h=1920,1080
 near_full=NearAir(poses,w,h)
 yy,xx=np.mgrid[:h,:w].astype('f')
 vignette=(1-.32*(((xx+.5)/w-.5)**2+((yy+.5)/h-.5)**2))[:,:,None]
 def web_frame(i):
  p=read_frame(i,'web',w,h)
  if poses[i]['depth']>0:return composite(p,near_full.frame(i))
  rgb=p*vignette
  entry=smooth(3.15,3.36,i/24)
  if entry:
   rgb=cv.GaussianBlur(rgb,(0,0),entry*4*h/H+.01)
   rgb+=(np.array([162.,153.,111.],'f')-rgb)*(.59*entry)
  return np.clip(rgb,0,255).astype('uint8')
 return web_frame

def encode(solo=False):
 from surface_check import KEYS, check_alignment, check_frame, check_panel, require_pass, check_movie
 from verify import check_video, check_track, check_web_track
 sys.path.insert(0,str(base/'film'))
 from field_audio import mix_dive, check_audio
 check_track()
 check_web_track()
 sound=mix_dive()
 render=web_movie() if solo else stack
 w,h=(1920,1080) if solo else (1080,1920)
 for i in KEYS:
  if solo:
   small=cv.resize(render(i),(W,H),interpolation=cv.INTER_AREA)
   require_pass(check_panel(small[:,29:-29],'web',i))
  else:require_pass(check_frame(render(i),i))
 path=out/('Any-Water-Dive-Three-Field.mp4' if solo else 'Any-Water-Dive-Matched-Field.mp4')
 candidate=path.with_suffix('.candidate.mp4')
 settings=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','bgr24','-s',f'{w}x{h}','-framerate','24','-i','-','-i',str(sound),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','fast','-crf','15','-c:a','aac','-b:a','256k','-movflags','+faststart',str(candidate)]
 with sp.Popen(settings,stdin=sp.PIPE) as proc:
  for i in range(288):
   frame=render(i)
   if not solo:require_pass(check_alignment(frame,i))
   proc.stdin.write(frame.tobytes())
   if i%48==0:print('FRAME',i,flush=True)
 if proc.returncode:
  raise RuntimeError(f'ffmpeg returned {proc.returncode}')
 check_audio(candidate,sound)
 check_movie(candidate,solo=solo)
 check_video(candidate,w,h,1 if solo else 3)
 candidate.replace(path)
 print('Saved',path)

if __name__=='__main__':
 if '--proof' in sys.argv:
  frames=[cv.resize(stack(i),(324,576),interpolation=cv.INTER_AREA) for i in (0,70,94,159)]
  cv.imwrite(str(src/'crest/trio-proof.jpg'),np.hstack(frames),[cv.IMWRITE_JPEG_QUALITY,95])
 else:
  encode('--three' in sys.argv)
