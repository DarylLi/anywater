"""One continuous camera move, two eased traveling mattes, no time shifts."""
from pathlib import Path
import cv2 as cv,numpy as np,json,sys,subprocess as sp
base=Path(__file__).resolve().parent
out=base.parent/'out'
ue=out/'final_frames'
farm=bl=out/'frames'
graphics=base/'reveal'
H,W=1080,1920
cv.setNumThreads(6)
proof='--proof' in sys.argv
def frame(path):
 im=cv.imread(str(path))
 assert im is not None,path
 h,w=im.shape[:2];width=round(h*16/9)
 x=round((w-width)/2)
 return cv.resize(im[:,x:x+width],(W,H),interpolation=cv.INTER_CUBIC)
def apply(im,src,x,y,alpha=1.):
 h,w=src.shape[:2];dst=im[y:y+h,x:x+w]
 m=(src[:,:,3:].astype('f')*(alpha/255))
 dst[:]=np.clip(dst+(src[:,:,:3].astype('f')-dst)*m+.5,0,255).astype('uint8')
logos=[cv.imread(str(graphics/(k+'.png')),-1) for k in ['unreal','blender','web']]
Y,X=np.ogrid[:340,:710]
shade=(1-.67*np.exp(-((X-135)/355)**2-((Y-254)/157)**2)).astype('f')[:,:,None]
def panel(idx,i,opacity=1.):
 path=[ue/f'{i:04}.png',farm/f'{i+1:04}.png',out/'locked'/f'{i:04}.jpg'][idx]
 if proof and idx==1 and not path.exists():path=bl/f'{i+1:04}.png'
 im=frame(path)
 logo=logos[idx]
 if idx==1:
  x=W-93-logo.shape[1]
  im[-340:,-710:]=im[-340:,-710:]*(1+(shade[:,::-1]-1)*opacity)
 else:
  x=81;im[-340:,:710]=im[-340:,:710]*(1+(shade-1)*opacity)
 apply(im,logo,x,885,opacity)
 return im
def wipe(a,b,t,reverse):
 # Both plates have identical timing. Pause briefly on an even split.
 edge=round(t*(W+22)-11)
 if reverse:edge=W-edge
 edge=int(np.clip(edge,0,W))
 if reverse:a[:,edge:]=b[:,edge:]
 else:a[:,:edge]=b[:,:edge]
 if 0<edge<W:
  lo=max(0,edge-15);hi=min(W,edge+16)
  d=np.abs(np.arange(lo,hi)-edge)
  shadow=(1-.28*np.exp(-d*.22)).astype('f')
  glow=(.065*np.exp(-d*.45)).astype('f')
  a[:,lo:hi]=np.clip(a[:,lo:hi].astype('f')*shadow[None,:,None]+247*glow[None,:,None],0,255)
  a[:,edge-1:edge+2]=[220,242,252]
 return a
def ease(t):return .5-.5*np.cos(np.pi*min(1.,max(0.,t)))
def transition(i,center,left,right,reverse):
 t=.5*ease((i-center+37)/31)+.5*ease((i-center-6)/31)
 old=panel(left,i,ease((.716-t)/.146))
 new=panel(right,i,ease((t-.284)/.146))
 return wipe(old,new,t,reverse)
def composite(i):
 if i<106:im=panel(0,i)
 elif i<=180:im=transition(i,143,0,1,True)
 elif i<298:im=panel(1,i)
 elif i<=372:im=transition(i,335,1,2,False)
 else:im=panel(2,i)
 if i<70:apply(im,cv.imread(str(graphics/f'{i:03}.png'),-1),0,160)
 return im
if proof:
 ids=[24,94,143,335,423]
 cv.imwrite(str(out/'wipe-proof.jpg'),np.vstack([cv.resize(composite(i),(672,378),interpolation=cv.INTER_AREA) for i in ids]),[cv.IMWRITE_JPEG_QUALITY,96])
else:
 path=out/'Any-Water-X.mp4'
 cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','24','-i','-','-i',str(out/'Sound.wav'),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-profile:v','high','-level:v','4.1','-crf','15','-maxrate','21M','-bufsize','34M','-preset','fast','-g','48','-movflags','+faststart','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-metadata','title=Any Water | Unreal Engine, Blender, Three.js',str(path)]
 proc=sp.Popen(cmd,stdin=sp.PIPE)
 try:
  for i in range(480):proc.stdin.write(composite(i).tobytes())
 finally:proc.stdin.close()
 assert proc.wait()==0
 sp.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
 print(path,path.stat().st_size)
