"""Check the two new edits, the opening, wipe positions and both soundtracks."""
from pathlib import Path
import json,subprocess as sp,sys
import cv2 as cv,numpy as np
here=Path(__file__).resolve().parent
root=here.parents[1]
out=root/'out'
sys.path.insert(0,str(root/'dive'))
from surface_check import check_movie
from scipy.io.wavfile import read
check_movie(out/'Any-Water-Encounter.mp4',solo=True)

def check(name,n):
 path=out/f'Any-Water-{name}.mp4'
 streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
 video,sound=streams
 assert (video['codec_name'],video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==('h264',1920,1080,'24/1',n)
 assert sound['codec_name']=='aac' and sound['channels']==2
 rate,wave=read(out/'beluga'/f'{name}.wav')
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
  if name=='Release':
   if i in [56,112,181,205,229]:
    assert p[:,960].mean()>193,(i,p[:,960].mean())
   if i in [56,112,205,229,381,430,480,520]:
    sheet.append(cv.resize(p,(840,472),interpolation=cv.INTER_AREA))
  elif i==255:
   cv.imwrite(str(out/'Encounter-Still.jpg'),p,[cv.IMWRITE_JPEG_QUALITY,96])
 assert not cap.read()[0]
 cap.release()
 assert min(changes)>.02
 if sheet:
  cv.imwrite(str(out/'Any-Water-Release-Frames.jpg'),np.vstack([np.hstack(sheet[i:i+2]) for i in range(0,len(sheet),2)]),[cv.IMWRITE_JPEG_QUALITY,96])
 print(name,n,'frames, min change',round(min(changes),3),'peak audio',round(float(np.abs(decoded).max()),4),'mix correlation',round(score,5))
check('Encounter',384)
check('Release',552)
