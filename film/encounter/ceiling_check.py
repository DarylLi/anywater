"""Check the rendered underside against the unchanged WebGL reference in the final encode."""
from pathlib import Path
import cv2 as cv,numpy as np
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[2]/'out'
root=out/'underface'
prior=out/'Any-Water-Orca-Pod-Stack.mp4'
current=out/'AnyWater-Underside-Stack.mp4'
def detail(panel):
 # Keep the same region across all three panels and exclude the engine label.
 v=cv.cvtColor(panel,cv.COLOR_BGR2GRAY)[8:188,335:1030].astype('f')
 return cv.GaussianBlur(v,(0,0),1.2)-cv.GaussianBlur(v,(0,0),11.)

def inspect(path):
 cap=cv.VideoCapture(str(path))
 assert cap.isOpened() and cap.get(cv.CAP_PROP_FPS)==24
 samples=[]
 still=None
 for i in range(384):
  if not cap.grab():raise RuntimeError((path,i))
  # Skip the entry/exit diffusion and the few moments where the near fin fills the window.
  if i<104 or i>369 or 169<=i<=200:continue
  ok,img=cap.retrieve()
  assert ok and img.shape==(1920,1080,3)
  if i==145:still=img
  bands=np.stack([detail(row) for row in np.vsplit(img,3)])
  cc=np.corrcoef(bands.reshape(3,-1))
  rms=bands.std((1,2))
  samples.append([i,*cc[:2,2],*(rms[:2]/max(1.e-6,rms[2]))])
 assert not cap.grab()
 cap.release()
 values=np.asarray(samples)
 assert np.isfinite(values).all()
 return values,still

def proof(old,new):
 # All rows are crops from the encoded comparison at the same instant.
 image=Image.new('RGB',(2172,924),(5,16,24))
 draw=ImageDraw.Draw(image)
 font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',33)
 for j,(caption,sheet) in enumerate([('Previous',old),('Updated',new)]):
  x=j*1092
  draw.text((x+36,20),caption,font=font,fill=(245,233,210))
  for k,row in enumerate(np.vsplit(sheet,3)):
   image.paste(Image.fromarray(row[:278,:,::-1]),(x,78+283*k))
 image.save(root/'Surface-Before-After.jpg',quality=97,subsampling=0)

if __name__=='__main__':
 now,still=inspect(current)
 before,old=inspect(prior)
 assert np.array_equal(now[:,0],before[:,0])
 print('Frames',len(now),'column order UE, Blender')
 for label,v in [('Previous',before),('New',now)]:
  print(label,'median spatial correlation',np.median(v[:,1:3],axis=0),'median contrast ratio',np.median(v[:,3:],axis=0))
 np.savetxt(root/'surface-check.csv',np.c_[now,before[:,1:]],delimiter=',',fmt='%.5f',header='frame,ue_corr,cycles_corr,ue_ratio,cycles_ratio,previous_ue_corr,previous_cycles_corr,previous_ue_ratio,previous_cycles_ratio')
 assert (np.median(now[:,1:3],axis=0)>.55).all()
 assert (np.abs(np.median(now[:,3:],axis=0)-1)<.32).all()
 assert (np.median(now[:,1:3]-before[:,1:3],axis=0)>.25).all()
 assert (np.abs(now[:,1:3]-1)>.0001).any(axis=0).all()
 proof(old,still)
