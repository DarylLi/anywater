"""Check both dive movies and each panel across the complete take."""
from pathlib import Path
import numpy as np, cv2 as cv, json, subprocess as sp
out=Path(__file__).resolve().parents[1]/'out'
track=json.loads((out/'submerge/track.json').read_text())
depth=np.array([p['depth'] for p in track])
logged=np.array(json.loads((out/'submerge/web/depths.json').read_text()))
assert len(track)==288 and np.max(np.abs(depth-logged[:,1]))<.001
assert np.flatnonzero(np.diff(np.sign(depth))).tolist()==[80]
for title,w,h,panels in [('Stack',1080,1920,3),('',1920,1080,1)]:
 path=out/('Any-Water-Dive-Stack.mp4' if panels==3 else ('Any-Water-Dive-II.mp4' if (out/'Any-Water-Dive-II.mp4').exists() else 'Any-Water-Dive.mp4'))
 meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
 v,a=meta['streams']
 assert v['codec_name']=='h264' and (v['width'],v['height'])==(w,h)
 assert v['avg_frame_rate']=='24/1' and int(v['nb_frames'])==288
 assert a['codec_name']=='aac' and a['channels']==2 and abs(float(a['duration'])-12)<.05
 capture=cv.VideoCapture(str(path))
 prev=None
 deltas=[]
 for i in range(288):
  ok,im=capture.read()
  assert ok
  small=cv.resize(im,(204,120*panels),interpolation=cv.INTER_AREA).astype('f').reshape(panels,120,204,3)
  assert small.mean((1,2,3)).min()>5
  if i:deltas.append(abs(small-prev).mean((1,2,3)))
  prev=small
 assert not capture.read()[0]
 capture.release()
 print(title,'minimum mean absolute change',np.min(deltas,axis=0),'largest jump',np.argmax(deltas,axis=0)+1)
 assert np.min(deltas)>.05
print('single crossing at 80-81, maximum depth',depth.max())
