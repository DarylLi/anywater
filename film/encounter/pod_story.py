"""AnyWater. Uninterrupted Blender shot, then a simultaneous three-render replay."""
from pod_stack import root,out,read,underwater,smooth,check_movie
import numpy as np,cv2 as cv,subprocess as sp,sys,functools
import time
W,H=2048,1716
art=root/'art'
def layer(name):
 p=cv.imread(str(art/(name+'.png')),-1)
 assert p.shape[2]==4
 return p
title,across,engines=[layer(s) for s in ('title','across','engines')]
labels=[layer('label'+str(i)) for i in range(3)]
def overlay(p,graphic,cx,cy,scale,alpha):
 if alpha<=0:return
 h,w=graphic.shape[:2]
 w,h=round(w*scale),round(h*scale)
 x,y=round(cx-w/2),round(cy-h/2)
 a=cv.resize(graphic,(w,h),interpolation=cv.INTER_AREA if scale<=1 else cv.INTER_CUBIC)
 x0,x1=max(0,x),min(p.shape[1],x+w)
 y0,y1=max(0,y),min(p.shape[0],y+h)
 a=a[y0-y:y1-y,x0-x:x1-x]
 roi=p[y0:y1,x0:x1]
 m=a[:,:,3:4].astype('f')*(alpha/255.)
 roi[:]=np.clip(roi*(1-m)+a[:,:,:3]*m+.5,0,255).astype('uint8')

def opening(p,i):
 t=i/24
 alpha=1-smooth(2.34,3.17,t)
 if alpha<=0:return p
 h,w=p.shape[:2]
 y=np.arange(h,dtype='f')/h
 shade=(.06+.74*np.exp(-((y-.5)/.283)**4))[:,None,None]*alpha
 p=(p*(1-shade)+np.array([22,13,4],'f')*shade).astype('uint8')
 k=w/2048
 push=(.965+.054*smooth(0.,3.22,t))*k
 overlay(p,title,w*.5,h*.5-178*k+14*(1-smooth(0,.57,t)),push,alpha*(.32+.68*smooth(0,.54,t)))
 overlay(p,across,w*.5,h*.5+69*k,push,alpha*smooth(.19,.67,t))
 overlay(p,engines,w*.5,h*.5+266*k,push,alpha*smooth(.3,.84,t))
 return p

def pan(i,keys):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if i<=b:return x+(y-x)*smooth(a,b,i)
 return keys[-1][1]

def fit(img,w,h,x=.5,y=.5):
 ih,iw=img.shape[:2]
 scale=max(w/iw,h/ih)
 sx=np.clip(iw*x-w/scale/2,0,max(0,iw-w/scale))
 sy=np.clip(ih*y-h/scale/2,0,max(0,ih-h/scale))
 mat=np.float32([[scale,0,-sx*scale],[0,scale,-sy*scale]])
 return cv.warpAffine(img,mat,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

@functools.lru_cache(None)
def shade(k):
 y,x=np.mgrid[:round(240*k),:round(570*k)].astype('f')
 return np.exp(-((x/k-138)/250)**2-((y/k-64)/99)**2)[:,:,None]
def badge(p,j,a,k):
 if a<=0:return
 g=shade(k)*(.62*a)
 roi=p[:g.shape[0],:g.shape[1]]
 roi[:]=roi*(1-g)
 overlay(p,labels[j],k*247,k*92,k*.77,a)

def surface(i,key):
 img=read(out/'submerge/crest'/key/f'{i:04d}.png')
 h,w=img.shape[:2]
 yy,xx=np.ogrid[:h,:w]
 v=(1-.32*(((xx+.5)/w-.5)**2+((yy+.5)/h-.5)**2)).astype('f')
 p=img*v[:,:,None]
 entry=smooth(3.15,3.36,i/24)
 if entry:
  p=cv.GaussianBlur(p,(0,0),entry*4*h/640+.01)
  p+=(np.array([162.,153.,111.],'f')-p)*(.59*entry)
 return np.clip(p,0,255).astype('uint8')

def hero(i,p):
 x=pan(i,[(0,.50),(108,.50),(157,.395),(194,.435),(248,.593),(274,.594),(303,.506),(361,.5)])
 img=fit(p,W,H,x)
 img=opening(img,i)
 badge(img,1,smooth(82,97,i)*(1-smooth(133,150,i)),1.06)
 return img

def replay(i,plates):
 h=H//3
 y=pan(i,[(0,.51),(42,.49),(76,.54),(110,.64),(152,.675),(181,.595),(207,.624),(255,.56),(289,.57),(337,.726),(383,.75)])
 rows=[]
 for j,p in enumerate(plates):
  img=fit(p,W,h,y=y)
  badge(img,j,smooth(-1,9,i)*(1-smooth(368,383,i)),1.)
  rows.append(img)
 return np.vstack(rows)

def proof(ids):
 top=[];bottom=[]
 for i in ids:
  plates=[surface(i,k) for k in ('ue16','blender','web')] if i<81 else underwater(i)
  a,b=hero(i,plates[1]),replay(i,plates)
  if i==37:cv.imwrite(str(root/'AnyWater-Title.jpg'),a,[cv.IMWRITE_JPEG_QUALITY,97])
  for row,p in ((top,a),(bottom,b)):row.append(cv.resize(p,(512,429),interpolation=cv.INTER_AREA))
 cv.imwrite(str(root/'story.jpg'),np.vstack([np.hstack(row) for row in (top,bottom)]),[cv.IMWRITE_JPEG_QUALITY,96])

def native_panels(i):
 if i>=81:
  if '--follow' in sys.argv:
   # Only consume complete frames from an in-flight Cycles job.
   start=time.monotonic()
   while True:
    frame=root/f'blender-frames/{i:04d}.jpg'
    if frame.exists() and frame.stat().st_size>1024 and frame.read_bytes()[-2:]==b'\xff\xd9':break
    if time.monotonic()-start>240:raise TimeoutError(frame)
    time.sleep(1.)
  return underwater(i)
 return [surface(i,k) for k in ('ue16','blender','web')]

def vertical(i,plates):
 # Same central crop and labels as the earlier comparison.
 panels=[]
 for j,p in enumerate(plates):
  img=cv.resize(p,(1138,640),interpolation=cv.INTER_AREA)[:,29:-29].copy()
  badge(img,j,1-smooth(368,383,i),.89)
  panels.append(img)
 return np.vstack(panels)

def pipe(path,w,h):
 return sp.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','bgr24','-s',f'{w}x{h}','-framerate','24','-i','-','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','4','-preset','fast','-crf','15','-an',str(path)],stdin=sp.PIPE)

def encode(*,render=native_panels,work=root,names=('Any-Water-Orca-Pod-Stack','AnyWater-Hero-and-Parity')):
 from contextlib import ExitStack
 paths=[work/(s+'.mp4') for s in ('hero','replay','parity')]
 with ExitStack() as contexts:
  writers=[contexts.enter_context(pipe(p,*size)) for p,size in zip(paths,[(W,H),(W,H),(1080,1920)])]
  for i in range(384):
   plates=render(i)
   imgs=hero(i,plates[1]),replay(i,plates),vertical(i,plates)
   for proc,img in zip(writers,imgs):proc.stdin.write(img.tobytes())
   if i in [37,145,181,184,255,324]:
    for name,img in zip(('hero','replay','stack'),imgs):
     cv.imwrite(str(work/f'{name}{i:04d}.jpg'),img,[cv.IMWRITE_JPEG_QUALITY,97])
   if i%12==0:print('Edit',i,flush=True)
 assert all(p.returncode==0 for p in writers)
 joins=work/'clips.txt'
 joins.write_text("file 'hero.mp4'\nfile 'replay.mp4'\n")
 for compare,name in [(True,names[0]),(False,names[1])]:
  dest=out/(name+'.mp4')
  tmp=dest.with_suffix('.candidate.mp4')
  video=['-i',str(paths[-1])] if compare else ['-f','concat','-safe','0','-i',str(joins)]
  sp.run(['ffmpeg','-y','-v','error',*video,'-stream_loop','0' if compare else '1','-i',str(out/'orca/Encounter.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(tmp)],check=True)
  verify(tmp,compare,work)
  tmp.replace(dest)

def verify(path,compare,work=root):
 if compare:check_movie(path)
 cap=cv.VideoCapture(str(path))
 size=(1080,1920) if compare else (W,H)
 count=384 if compare else 768
 assert cap.get(cv.CAP_PROP_FPS)==24
 prev=None
 for i in range(count):
  ok,p=cap.read()
  assert ok and p.shape[:2]==size[::-1],i
  frame=i%384
  small=cv.resize(p,(180,162),interpolation=cv.INTER_AREA)
  if 81<frame<378:
   for diff in np.array_split(cv.absdiff(small,prev),3 if compare or i>=384 else 1):
    assert diff.mean()>.015,('Frozen frame',i)
  if frame in (37,145,181,184,255,324):
   name='stack' if compare else 'hero' if i<384 else 'replay'
   ref=read(work/f'{name}{frame:04}.jpg')
   assert cv.absdiff(small,cv.resize(ref,(180,162),interpolation=cv.INTER_AREA)).mean()<3,(i,name)
  prev=small
 assert not cap.read()[0]
 cap.release()
 duration=sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=duration','-of','csv=p=0',str(path)])
 assert abs(float(duration)-count/24)<.05
 print('Verified',path,count,'frames with field mix',flush=True)

if __name__=='__main__':
 if '--proof' in sys.argv:proof([int(n) for n in sys.argv[2:]])
 else:encode()
