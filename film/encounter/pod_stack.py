"""Three independent renders, a matched optical finish and the field mix."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,subprocess as sp,json
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'dive'))
import stack
from near_air import NearAir,composite,smooth
from surface_check import check_movie
out=base/'out'
root=out/'orca-pod'
frames=root/'frames'
track=json.loads((frames/'track.json').read_text())
assert len(track)==384
stack.poses=track
air=NearAir(track,1138,640)
near_full=NearAir(track,1920,1080)
cv.setNumThreads(4)
def read(path):
 im=cv.imread(str(path))
 if im is None:raise FileNotFoundError(path)
 return im

def optical(i):
 # Suppress the common volume behind solid geometry. This cache contains
 # refracted beams and breaker plumes only. Channels B,G,R are holdouts.
 a=read(root/f'cache/hold{i:04}.png')
 lead,second,front=cv.split(a)
 close=cv.GaussianBlur(cv.resize(front,(288,162)),(0,0),2.65)
 close=cv.resize(close,(1152,648)).astype('f')[:,:,None]/255
 animals=cv.GaussianBlur(np.maximum(lead,second*.72).astype('f'),(0,0),1.6)[:,:,None]/255
 glow=read(frames/f'mist{i:04}.jpg')
 glow=cv.GaussianBlur(glow,(0,0),1.5)
 glow=cv.resize(glow,(1152,648)).astype('f')
 haze=np.maximum(0,glow-[18.,14.,4.]).astype('f')
 haze*=np.array([.82,.88,.78],'f')*(1-.73*animals)*(1-.96*close)
 return close,animals,haze

def native(i,key,opt,cloud):
 close,animals,haze=opt
 blender=key=='blender'
 path=root/(f'blender-frames/{i:04}.jpg' if blender else f'ue/{i:04}.png')
 im=read(path)
 assert im.shape==(648,1152,3)
 if 120<=i<=236 and close.max()>.01:
  # Lens remains focused on the distant animal. Cycles already has aperture blur.
  soft=cv.GaussianBlur(cv.resize(im,(384,216),interpolation=cv.INTER_AREA),(0,0),4.8 if not blender else 3.,sigmaY=3.)
  im=im.astype('f')+(cv.resize(soft,(1152,648)).astype('f')-im)*np.minimum(close*5,1.)
 rgb=im.astype('f')
 if blender:
  rgb*=np.array([.70,.75,.70],'f')+.20*animals
 else:
  rgb*=np.array([.89,.97,.89],'f')+.12*animals
 rgb=rgb*(1-.30*close)+close*np.array([14,11,5],'f')
 rgb+=haze*np.maximum(.05,1-rgb/216.)
 p=cv.resize(rgb,(1138,640),interpolation=cv.INTER_AREA)
 if cloud is not None:p+=(np.array([244,222,149],'f')-p)*cloud
 p*=(1-.81*stack.r2[:,:,None])
 entry=1-smooth(3.43,4.24,i/24)
 if entry:
  p=cv.GaussianBlur(p,(0,0),entry*4+.01)
  p+=(np.array([162.,153.,111.],'f')-p)*(.59*entry)
 return np.clip(p,0,255).astype('uint8')

def finish(i,p,stamps):
 if stamps:
  alpha=1-.68*smooth(5.,7.,i/24)
  p=cv.addWeighted(composite(p,stamps),alpha,p,1-alpha,0)
 if i>=370:p=cv.convertScaleAbs(p,alpha=1-smooth(370.,384.,i))
 return p

def underwater(i):
 opt=optical(i)
 cloud=stack.project(i) if i<190 else None
 if cloud is not None:cloud=cv.resize(cloud,(1302,732))[46:686,82:1220,None]*(1-smooth(6,7.9,i/24))
 stamps=air.frame(i)
 panels=[native(i,key,opt,cloud) for key in ('ue','blender')]
 panels.append(cv.resize(read(frames/f'{i:04}.jpg'),(1138,640),interpolation=cv.INTER_AREA))
 return [finish(i,p,stamps) for p in panels]

def stack_frame(i):
 if i<81:return stack.stack(i)
 img=np.vstack([p[:,29:-29] for p in underwater(i)])
 return (stack.art+img*(1-stack.alpha)+.5).astype('uint8')

def clean_frame(i):
 if i>=81:return finish(i,read(frames/f'{i:04}.jpg'),near_full.frame(i))
 return web_open(i)

def verify(path,solo):
 check_movie(path,solo=solo)
 cap=cv.VideoCapture(str(path))
 assert cap.get(cv.CAP_PROP_FPS)==24
 last=None
 for i in range(384):
  ok,img=cap.read()
  assert ok and img.shape==((1080,1920,3) if solo else (1920,1080,3)),i
  small=cv.resize(img,(90,160),interpolation=cv.INTER_AREA)
  if last is not None and 81<i<378:
   for a,b in zip(np.array_split(small,1 if solo else 3),np.array_split(last,1 if solo else 3)):
    assert cv.absdiff(a,b).mean()>.018,('Still panel',i)
  last=small
  if not solo and i in (145,181,255,324):
   assert cv.absdiff(small,cv.resize(stack_frame(i),(90,160),interpolation=cv.INTER_AREA)).mean()<3
   cv.imwrite(str(root/f'stack{i:04}.jpg'),img,[cv.IMWRITE_JPEG_QUALITY,96])
 assert not cap.read()[0]
 cap.release()
 print('Verified 384 frames at 24 fps',path)

if __name__=='__main__':
 web_open=stack.web_movie()
 if '--proof' in sys.argv:
  ids=[int(n) for n in sys.argv[2:]]
  cv.imwrite(str(root/'proof.jpg'),np.hstack([cv.resize(stack_frame(i),(360,640),interpolation=cv.INTER_AREA) for i in ids]),[cv.IMWRITE_JPEG_QUALITY,96])
  sys.exit()
 solo='--solo' in sys.argv
 dest=out/('Any-Water-Orca-Pod-Three.mp4' if solo else 'Any-Water-Orca-Pod-Stack.mp4')
 tmp=dest.with_suffix('.candidate.mp4')
 render=clean_frame if solo else stack_frame
 with sp.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','bgr24','-s','1920x1080' if solo else '1080x1920','-framerate','24','-i','-','-i',str(out/'orca/Encounter.wav'),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','9','-preset','fast','-crf','15','-c:a','aac','-b:a','256k','-movflags','+faststart',str(tmp)],stdin=sp.PIPE) as proc:
  for i in range(384):
   proc.stdin.write(render(i).tobytes())
   if i%48==0:print('Edit',i,flush=True)
 assert proc.returncode==0
 verify(tmp,solo)
 tmp.replace(dest)
