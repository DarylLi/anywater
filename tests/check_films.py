from pathlib import Path
import cv2 as cv,json,subprocess as sp,numpy as np
out=Path(__file__).resolve().parent.parent/'out'
for suffix,shape in [('X',(1920,1080)),('Matched',(1080,1920))]:
 p=out/f'Any-Water-{suffix}.mp4'
 data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))
 video,audio=data['streams']
 assert video['codec_name']=='h264' and audio['codec_name']=='aac'
 assert video['avg_frame_rate']=='24/1' and video['nb_frames']=='480'
 assert (video['width'],video['height'])==shape
 assert abs(float(video['duration'])-20)<.001 and abs(float(audio['duration'])-20)<.05
 c=cv.VideoCapture(str(p));frames=[];delta=[];prev=None
 for i in range(480):
  ok,f=c.read();assert ok and f.mean()>5
  small=cv.resize(f,(144,96),interpolation=cv.INTER_AREA)
  if prev is not None:delta.append(cv.absdiff(small,prev).mean())
  if i in [9,90,120,143,169,223,304,321,335,350,374,478]:
   frames.append(cv.resize(f,(420,236) if suffix=='X' else (180,320),interpolation=cv.INTER_AREA))
  prev=small
 assert min(delta)>.25
 c.release()
 cv.imwrite(str(out/f'qa-{suffix}.jpg'),np.vstack([np.hstack(frames[i:i+3]) for i in range(0,len(frames),3)]))
 print(p.name,shape,p.stat().st_size,video['pix_fmt'],audio['channels'],np.percentile(delta,[0,50,100]))
