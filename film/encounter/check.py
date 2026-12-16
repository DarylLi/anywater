"""Check the two new edits, the opening, wipe positions and both soundtracks."""
from pathlib import Path
import json,subprocess as sp,sys
import cv2 as cv,numpy as np
here=Path(__file__).resolve().parent
root=here.parents[1]
out=root/'out'
lighting='--light' in sys.argv
orca=lighting or '--orca' in sys.argv
prefix='Orca-Light-' if lighting else 'Orca-Skin-' if orca else ''
sounddir=out/('orca' if orca else 'beluga')
src=out/('orca-light' if lighting else 'orca-skin') if orca else sounddir
sys.path.insert(0,str(root/'dive'))
from surface_check import check_movie
from scipy.io.wavfile import read
check_movie(out/f'Any-Water-{prefix}Encounter.mp4',solo=True)

if orca:
 # Check the call stem separately. Breaking surf and bubbles retain their treble.
 rate,calls=read(sounddir/'Orca-Calls.wav')
 assert rate==48000 and calls.shape==(16*rate,2)
 for start,end in [(4.24,8.05),(8.05,12.2),(12.2,16)]:
  x=calls[round(start*rate):round(end*rate)].mean(1)/32768
  hz=np.fft.rfftfreq(len(x),1/rate)
  power=abs(np.fft.rfft(x))**2
  if np.max(abs(x))<.03 or power[(hz>=135)&(hz<=380)].sum()<.9*power.sum():
   raise ValueError(f'Check low orca call at {start} s')

def check_skin(frame):
 # Broadside at 10.625 s. Inspect the encoded film independently of the render
 # cache, so rerendering with a flat material cannot update its own baseline.
 luma=cv.cvtColor(frame,cv.COLOR_BGR2GRAY).astype('f')
 flank=luma[420:495,958:1246]
 relief=cv.absdiff(flank,cv.GaussianBlur(flank,(0,0),2.))
 saddle=luma[414:470,780:890]
 eye=luma[415:431,1491:1515]
 if np.percentile(relief,99)<3.5 or saddle.mean()<42 or eye.max()<55:
  raise ValueError(f'Check orca flank, saddle and eye at frame 255: {np.percentile(relief,99):.2f}, {saddle.mean():.2f}, {eye.max()}')

def check_shallows(frame,i):
 # In the new shot the shoulder sits lower in frame than in the original.
 gray=cv.cvtColor(frame,cv.COLOR_BGR2GRAY).astype('f')
 if i==145:
  shafts=gray[330:670,440:1260]
  assert shafts.mean()>66 and shafts.std()>10,'Missing shafts'
 if i==173:
  near=gray[541:807,160:1290]
  fine=cv.absdiff(near,cv.GaussianBlur(near,(0,0),1.2))
  assert near.std()>35 and np.percentile(fine,99)<8,'Check near defocus'
 if i==255:
  back=gray[535:608,970:1245]
  relief=cv.absdiff(back,cv.GaussianBlur(back,(0,0),3.))
  assert back.std()>12 and np.percentile(relief,97)>7,'Check wave caustics'

def check(name,n):
 path=out/f'Any-Water-{prefix}{name}.mp4'
 streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
 video,sound=streams
 assert (video['codec_name'],video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==('h264',1920,1080,'24/1',n)
 assert sound['codec_name']=='aac' and sound['channels']==2
 rate,wave=read(sounddir/f'{name}.wav')
 decoded=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-f','f32le','-']),'<f4').reshape(-1,2)
 assert len(wave)==n*rate//24 and len(wave)<=len(decoded)<len(wave)+1024
 score=np.corrcoef(wave.ravel(),decoded[:len(wave)].ravel())[0,1]
 assert score>.97 and np.abs(decoded).max()<1
 cap=cv.VideoCapture(str(path))
 prev=None
 changes=[]
 sheet=[]
 for i in range(n):
  ok,p=cap.read()
  assert ok,i
  s=cv.resize(p,(160,90),interpolation=cv.INTER_AREA)
  if i<n-6:
   assert s.mean()>3,i
   if prev is not None:changes.append(cv.absdiff(s,prev).mean())
  prev=s
  local=i-(168 if name=='Release' else 0)
  if lighting and local in (145,173,255):check_shallows(p,local)
  elif orca and local==255:check_skin(p)
  if orca and local in (185,225,253,288,336):
   expected=cv.imread(str(src/'frames'/f'{local:04}.jpg'))
   # Check against the actual animated pose, allowing for grading and foreground air.
   err=cv.absdiff(s,cv.resize(expected,(160,90),interpolation=cv.INTER_AREA)).mean()
   if err>3:raise ValueError(f'Wrong orca image at {local}, error {err}')
  if name=='Release':
   if i in [56,112,181,205,229]:
    assert p[:,960].mean()>193,(i,p[:,960].mean())
   if i in [56,112,205,229,381,430,480,520]:
    sheet.append(cv.resize(p,(840,472),interpolation=cv.INTER_AREA))
  elif i==255:
   cv.imwrite(str(out/f'{prefix}Encounter-Still.jpg'),p,[cv.IMWRITE_JPEG_QUALITY,96])
 assert not cap.read()[0]
 cap.release()
 assert min(changes)>.02
 if sheet:
  cv.imwrite(str(out/f'Any-Water-{prefix}Release-Frames.jpg'),np.vstack([np.hstack(sheet[i:i+2]) for i in range(0,len(sheet),2)]),[cv.IMWRITE_JPEG_QUALITY,96])
 print(name,n,'frames, min change',round(min(changes),3),'peak audio',round(float(np.abs(decoded).max()),4),'mix correlation',round(score,5))
check('Encounter',384)
check('Release',552)
