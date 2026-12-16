"""Check both dive movies and each panel across the complete take."""
from pathlib import Path
import numpy as np, cv2 as cv, json, subprocess as sp
out=Path(__file__).resolve().parents[1]/'out'

def check_track():
 track=json.loads((out/'submerge/track.json').read_text())
 depth=np.array([p['depth'] for p in track])
 logged=np.array(json.loads((out/'submerge/web/depths.json').read_text()))
 assert len(track)==288 and np.max(np.abs(depth-logged[:,1]))<.001
 assert np.flatnonzero(np.diff(np.sign(depth))).tolist()==[80]
 print('single crossing at 80-81, maximum depth',depth.max())

def check_video(path,w,h,panels):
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
 print(path.name,'minimum mean absolute change',np.min(deltas,axis=0),'largest jump',np.argmax(deltas,axis=0)+1)
 assert np.min(deltas)>.05

def check_web_track():
 from crests import surface_track
 expected=surface_track(out.parent)
 logged=json.loads((out/'submerge/crest/web/poses.json').read_text())
 if len(logged)!=len(expected):raise ValueError('Incomplete web camera log')
 for i,(entry,(x,y,z,heading,down,bank,lens)) in enumerate(zip(logged,expected)):
  yaw,pitch,roll=-np.radians([heading,down,bank])
  a,b,c=np.cos([yaw,pitch,roll])
  d,e,f=np.sin([yaw,pitch,roll])
  rot=np.array([[a,0,d],[0,1,0],[-d,0,a]])@np.array([[1,0,0],[0,b,-e],[0,e,b]])@np.array([[c,-f,0],[f,c,0],[0,0,1]])
  m=np.array(entry['matrix']).reshape(4,4).T
  if not np.allclose(m[:3,:3],rot,atol=1e-7) or not np.allclose(m[:3,3],[x-11,z,-y],atol=1e-7):
   raise ValueError(f'Web pose mismatch frame {i}')
  if abs(entry['fov']-np.degrees(2*np.arctan(18/lens/(16/9))))>1e-6:
   raise ValueError(f'Web FOV mismatch frame {i}')
 print('Web poses and field of view matched for',len(expected),'frames')

if __name__=='__main__':
 import sys
 sys.path.insert(0,str(out.parent/'film'))
 from field_audio import mix_dive, check_audio
 from surface_check import check_movie
 sound=mix_dive()
 check_track()
 check_web_track()
 path=out/'Any-Water-Dive-Matched-Field.mp4'
 check_audio(path,sound)
 check_movie(path)
 check_video(path,1080,1920,3)
 single=out/'Any-Water-Dive-Three-Field.mp4'
 check_audio(single,sound)
 check_movie(single,solo=True)
 check_video(single,1920,1080,1)
