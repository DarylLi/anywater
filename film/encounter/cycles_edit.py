"""Composite the underwater Cycles plates with the native Blender opening and field recordings."""
import sys, subprocess as sp
import numpy as np, cv2 as cv
if '--orca' not in sys.argv:sys.argv.append('--orca')
from edit import out,src,air,poses,W,H,r2,water,read,composite,smooth,encoder
from surface_check import KEYS,check_panel,require_pass
import stack

# Reproject the existing entry cloud on the extended camera track.
stack.poses=poses
destination=out/'Any-Water-Orca-Blender.mp4'
mask=(1-.81*r2)[:,:,None]
def plate(i):
 if i<81:return water(i,'blender')
 p=read(src/'blender-frames'/f'{i:04}.jpg')
 rgb=p.astype('f')
 t=i/24
 # Glow is seeded only by facets in the native Cycles render.
 hi=cv.resize(rgb[:,:,1],(320,180),interpolation=cv.INTER_AREA)
 m=np.asarray(poses[i]['matrix']).reshape(4,4)
 beam=m[:3,:3]@np.array([.169,.742,-.649])
 center=np.array([160.,90.])+beam[:2]*[1.,-1.]*103/(max(-beam[2],.1)*np.tan(np.deg2rad(poses[i]['fov'])*.5))
 acc=np.zeros_like(hi)
 br=smooth(112,216,hi)
 for f in np.linspace(0,.89,23):
  acc+=cv.warpAffine(br,cv.getRotationMatrix2D(tuple(center),0,1/(1-f)),(320,180))*(1.-f*.48)
 rgb+=cv.resize(acc,(W,H))[:,:,None]*np.array([4.1,4.4,3.4],'f')*np.maximum(0,1-rgb/260)
 if i<190:
  bubbles=stack.project(i)
  if bubbles is not None:
   # Account for the underwater lens magnification in Blender.
   fog=cv.resize(bubbles,(2198,1236))[78:78+H,139:139+W,None]
   rgb+=(np.array([244,222,149],'f')-rgb)*fog*(1-smooth(6,7.9,t))
 rgb*=mask
 entry=1-smooth(3.43,4.24,t)
 if entry:
  rgb=cv.GaussianBlur(rgb,(0,0),entry*6.75+.01)
  rgb+=(np.array([162.,153.,111.],'f')-rgb)*(.59*entry)
 p=np.clip(rgb,0,255).astype('uint8')
 stamps=air.frame(i)
 if stamps:
  close=composite(p,stamps)
  alpha=1-.63*smooth(5.,7.,t)
  p=cv.addWeighted(close,alpha,p,1-alpha,0)
 return cv.convertScaleAbs(p,alpha=1-smooth(370.,384.,i)) if i>=370 else p

def verify(path):
 cap=cv.VideoCapture(str(path))
 assert cap.get(cv.CAP_PROP_FPS)==24
 prev=None
 sheet=[]
 for i in range(384):
  ok,p=cap.read()
  assert ok and p.shape==(1080,1920,3),i
  if i in KEYS:
   require_pass(check_panel(cv.resize(p,(1138,640),interpolation=cv.INTER_AREA)[:,29:-29],'blender',i))
  small=cv.resize(p,(160,90),interpolation=cv.INTER_AREA)
  if 0<i<378:assert cv.absdiff(small,prev).mean()>.02,i
  prev=small
  if i in (185,210,235,255,285,310,350):
   ref=cv.resize(plate(i),(160,90),interpolation=cv.INTER_AREA)
   assert cv.absdiff(small,ref).mean()<3,i
  if i==255:
   gray=cv.cvtColor(p,cv.COLOR_BGR2GRAY).astype('f')
   flank=gray[416:500,945:1230]
   detail=abs(flank-cv.GaussianBlur(flank,(0,0),2.))
   if np.percentile(detail,99)<4 or gray[425:489,784:902].mean()<38:
    raise ValueError('Missing Cycles flank texture or saddle at frame 255')
   cv.imwrite(str(out/'Orca-Blender-Still.jpg'),p,[cv.IMWRITE_JPEG_QUALITY,97])
  if i in (21,94,150,215,255,296,333,364):
   sheet.append(cv.resize(p,(640,360),interpolation=cv.INTER_AREA))
 assert not cap.read()[0]
 cap.release()
 cv.imwrite(str(out/'Orca-Blender-Frames.jpg'),np.vstack([np.hstack(sheet[i:i+2]) for i in range(0,8,2)]),[cv.IMWRITE_JPEG_QUALITY,96])
 def audio(movie):
  return sp.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'])
 assert audio(path)==audio(out/'Any-Water-Orca-Skin-Encounter.mp4')
 print('384 Blender frames verified at 24 fps with original calls and checked crests.')

if __name__=='__main__':
 candidate=destination.with_suffix('.candidate.mp4')
 with encoder('Encounter',candidate) as proc:
  for i in range(384):
   proc.stdin.write(plate(i).tobytes())
   if i%48==0:print('Blender edit',i,flush=True)
 if proc.returncode:raise RuntimeError('Failed to encode Blender film')
 verify(candidate)
 candidate.replace(destination)
