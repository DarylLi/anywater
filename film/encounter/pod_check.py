"""Visual regression checks for the swim, the near fin, and both finished timelines."""
import numpy as np,cv2 as cv,json
from pod_story import root,out,verify,read

def check_pass():
 track=json.loads((root/'frames/track.json').read_text())
 assert len(track)==384
 for i,frame in enumerate(track[81:],81):
  assert frame['depth']>0 and len(frame['animals'])==3
  for animal in frame['animals']:
   assert np.asarray(animal['bones']).shape==(65,4)
   assert np.isfinite(animal['matrix']).all()
 for i in [145,181,184,255,324]:
  masks=read(root/f'cache/hold{i:04d}.png')
  for name,ext in [('ue','png'),('blender-frames','jpg'),('frames','jpg')]:
   img=read(root/f'{name}/{i:04d}.{ext}')
   gray=cv.resize(cv.cvtColor(img,cv.COLOR_BGR2GRAY),(1152,648))
   if i in (181,184):
    # The fin should reach the top tenth of frame and read against the water.
    near=masks[:,:,2]>0
    assert near[:65].any() and near[-20:].mean()>.93
    assert gray[:320][near[:320]].mean()+18<gray[:320][~near[:320]].mean(),(i,name)
   else:
    # A missing mesh, wrong stroke or failed material leaves no distinct patches.
    inside=cv.erode(masks[:,:,0 if i>=255 else 1],np.ones((5,5),np.uint8))>0
    median,white=np.percentile(gray[inside],[50,99])
    assert white-median>(72 if i==255 else 15),(name,i,median,white)
   if name=='ue':
    assert not np.array_equal(gray,cv.resize(cv.cvtColor(read(root/f'blender-frames/{i:04d}.jpg'),cv.COLOR_BGR2GRAY),(1152,648)))
 print('Verified poses, foreground coverage and skin contrast in all three renders.')

if __name__=='__main__':
 check_pass()
 verify(out/'Any-Water-Orca-Pod-Stack.mp4',True)
 verify(out/'AnyWater-Hero-and-Parity.mp4',False)
