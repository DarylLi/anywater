"""Build the two audience cuts directly from the approved crest and HD dive plates."""
from contextlib import ExitStack
import json,shutil,subprocess as sp,sys
import cv2 as cv
import numpy as np
import ceiling_edit as shot
from pod_story import opening,badge,overlay,labels,fit,pan,smooth
from pod_stack import out

work=out/'release-work'
dest=out/'AnyWater-Final'
work.mkdir(exist_ok=True)
dest.mkdir(exist_ok=True)
formats={'16x9':1920,'Square':1080}
# The square follows the lead's eye through the close pass, then settles
# back on the wake. The same tilt is used for all three comparison bands.
eye=[(0,.535),(75,.5),(110,.529),(147,.46),(178,.38),(191,.404),(252,.645),(274,.647),(310,.548),(350,.466),(383,.458)]
tilt=[(0,.47),(30,.427),(50,.405),(74,.50),(88,.55),(120,.644),(151,.646),
      (181,.596),(205,.636),(218,.612),(236,.572),(265,.557),(284,.559),
      (295,.581),(308,.626),(324,.69),(342,.73),(359,.76),(383,.78)]
def hero(i,p,width):
 if width==1920:
  img=cv.resize(p,(1920,1080),interpolation=cv.INTER_AREA) if p.shape[1]!=1920 else p.copy()
 else:img=fit(p,1080,1080,x=pan(i,eye))
 img=opening(img,i)
 badge(img,1,smooth(82,97,i)*(1-smooth(133,150,i)),.97 if width==1920 else .83)
 return img

def rail(img,engine,fade):
 # Feather from the live water to an ink-blue margin for a large wordmark.
 # The clean picture stays wide enough to see both animals through the turn.
 h,w=img.shape[:2]
 left=1920-w
 rail=np.empty((h,1920,3),np.uint8)
 rail[:,left:]=img
 low=cv.GaussianBlur(cv.resize(img[:,:110],(24,60),interpolation=cv.INTER_AREA),(0,0),4.6)
 side=cv.resize(low,(left+138,h),interpolation=cv.INTER_CUBIC).astype('f')
 x=np.arange(left+138,dtype='f')[None,:,None]
 side=side*(.065+.49*smooth(84,left+142,x))+np.array([19,11,4],'f')*fade
 t=smooth(left,left+138,x[:,left:])
 side[:,left:]+=(img[:,:138]-side[:,left:])*t
 rail[:,:left+138]=np.clip(side,0,255).astype('uint8')
 overlay(rail,labels[engine],351,h/2,1.01,fade)
 return rail

def replay(i,frames,width):
 y=pan(i,tilt)
 fade=smooth(-2,8,i)*(1-smooth(369,383,i))
 rows=[]
 for j,p in enumerate(frames):
  # Resize before the moving crop for proper area filtering of foam.
  w=1200 if width==1920 else 1080
  h=int(round(w*9/16))
  b=cv.resize(p,(w,h),interpolation=cv.INTER_AREA)
  cy=float(np.clip(y*h,180,h-180))
  row=cv.getRectSubPix(b,(w,360),((w-1)*.5,cy-.5))
  if width==1920:row=rail(row,j,fade)
  else:badge(row,j,fade,.74)
  rows.append(row)
 return np.vstack(rows)

def proof(ids):
 sets={w:[] for w in formats.values()}
 for i in ids:
  plates=shot.render(i)
  for width in sets:
   a=hero(i,plates[1],width)
   b=replay(i,plates,width)
   sets[width].append(cv.resize(np.hstack((a,b)),(width*2//3,360),interpolation=cv.INTER_AREA))
 for w,images in sets.items():
  cv.imwrite(str(work/f'proof{w}.jpg'),np.vstack(images),[cv.IMWRITE_JPEG_QUALITY,96])

def send(path,w):
 return sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','bgr24',
  '-s',f'{w}x1080','-framerate','24','-i','-','-vf','scale=out_color_matrix=bt709,format=yuv420p',
  '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264',
  '-threads','5','-preset','slow','-crf','15','-profile:v','high','-level:v','4.1',
  '-refs','4','-g','48','-an',str(path)],stdin=sp.PIPE)

def encode():
 with ExitStack() as ec:
  pipes={(name,k):ec.enter_context(send(work/f'{name}-{k}.mp4',w))
         for name,w in formats.items() for k in ('hero','replay')}
  refs={key:[] for key in pipes}
  for i in range(384):
   p=shot.render(i)
   for name,w in formats.items():
    for k,img in [('hero',hero(i,p[1],w)),('replay',replay(i,p,w))]:
     assert img.shape==(1080,w,3) and img.dtype==np.uint8
     pipes[name,k].stdin.write(img.tobytes())
     refs[name,k].append(cv.resize(img,(w//10,108),interpolation=cv.INTER_AREA))
     if i==37 and k=='hero':
      assert cv.imwrite(str(work/f'AnyWater-{name}-Cover.jpg'),img,[cv.IMWRITE_JPEG_QUALITY,96])
   if (i+1)%24==0:print('Frames',i+1,'of 384',flush=True)
 if any(pipe.returncode for pipe in pipes.values()):raise RuntimeError('Video encode failed')
 for name in formats:
  np.save(work/f'{name}.npy',np.stack(refs[name,'hero']+refs[name,'replay']))

def mux():
 mix=work/'mix.m4a'
 sp.run(['ffmpeg','-v','error','-y','-stream_loop','1','-i',str(out/'orca/Encounter.wav'),
  '-af','aresample=96000,volume=3.7dB,alimiter=limit=0.80:level=0:attack=5:release=80:latency=1,aresample=48000',
  '-ar','48000','-c:a','aac','-b:a','256k',str(mix)],check=True)
 for name in formats:
  joins=work/f'{name}.txt'
  joins.write_text(f"file '{name}-hero.mp4'\nfile '{name}-replay.mp4'\n",encoding='ascii')
  sp.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(joins),'-i',str(mix),
   '-map','0:v:0','-map','1:a:0','-c','copy','-metadata','title=AnyWater','-movflags','+faststart',
   str(work/f'AnyWater-{name}.mp4')],check=True)

def verify(name,w):
 src=work/f'AnyWater-{name}.mp4'
 with src.open('rb') as f:
  head=f.read(1024*1024)
 assert 0<head.find(b'moov')<head.find(b'mdat')
 info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(src)]))
 video,audio=info['streams']
 assert (video['codec_name'],video['width'],video['height'],video['pix_fmt'])==('h264',w,1080,'yuv420p')
 assert (video['color_space'],video['avg_frame_rate'],int(video['nb_frames']))==('bt709','24/1',768)
 assert (audio['codec_name'],audio['channels'],audio['sample_rate'])==('aac',2,'48000')
 assert all(abs(float(t['duration'])-32)<.001 and float(t['start_time'])==0 for t in (video,audio))
 sp.run(['ffmpeg','-v','error','-xerror','-i',str(src),'-map','0:a','-f','null','-'],check=True)
 # Compare every decoded frame against a small reference made before compression.
 refs=np.load(work/f'{name}.npy',mmap_mode='r')
 assert refs.shape==(768,108,w//10,3)
 errors=[]
 motion=[]
 with sp.Popen(['ffmpeg','-v','error','-xerror','-i',str(src),'-an','-vf',
                'scale=in_color_matrix=bt709,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE) as pipe:
  for i,ref in enumerate(refs):
   frame=np.frombuffer(pipe.stdout.read(w*1080*3),np.uint8).reshape(1080,w,3)
   small=cv.resize(frame,(w//10,108),interpolation=cv.INTER_AREA)
   errors.append(cv.absdiff(small,ref).mean())
   if 0<i%384<374:
    change=cv.absdiff(small,prev)
    motion.extend(row.mean() for row in np.array_split(change,3 if i>=384 else 1))
   prev=small
  assert not pipe.stdout.read(1)
 assert pipe.returncode==0
 print(name, '768 frames, max error', round(max(errors),3),'minimum motion',round(min(motion),3))
 assert max(errors)<3.5 and min(motion)>.015

def deliver():
 for name,w in formats.items():verify(name,w)
 for name in formats:
  for ext in ('-Cover.jpg','.mp4'):
   path=work/f'AnyWater-{name}{ext}'
   staged=dest/(path.name+'.tmp')
   shutil.copyfile(path,staged)
   staged.replace(dest/path.name)

if __name__=='__main__':
 shot.use_full_hd()
 if '--proof' in sys.argv:proof([int(n) for n in sys.argv[2:]])
 else:
  if '--deliver' not in sys.argv:
   if '--mux' not in sys.argv:encode()
   mux()
  deliver()
