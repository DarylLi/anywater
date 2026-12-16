"""Prepare the same 303 FFT states, slope pyramids and photon densities for both DCCs."""
from pathlib import Path
import numpy as np,cv2 as cv,struct,time
from PIL import Image
out=Path(__file__).resolve().parents[2]/'out'
root=out/'underface'
sim=root/'sim'
dest=root/'fields'
dest.mkdir(exist_ok=True)
cv.setNumThreads(4)
def encode(v):return np.clip(np.rint(v*255),0,255).astype('uint8')
names=['Long','Swell','Detail','Slopes','Short','Flux']
atlas=np.zeros((6,19*260,16*260,4),np.uint8)
axis=np.load(out/'submerge/axis.npy')
x,y=np.meshgrid(axis,axis+3)
xy=np.stack([x,-y],2)
maps=[(xy*(256/s)-.5).astype('f') for s in (600,85,12)]
sky=np.fromfile(sim/'sky.bin','<f2').reshape(768,1536,4).astype('f')[:,:,:3]
sky=cv.GaussianBlur(sky,(0,0),1.12)
cv.imwrite(str(dest/'Sky.hdr'),sky[::-1,:,::-1])
Image.fromarray(encode(np.power(np.maximum(0,sky)/20,.25))).save(dest/'UnderSky.tga')
# Periodic lattice for the cubic-filtered hash in the node material.
iy,ix=np.indices((1024,1024),dtype='f')-512
a,b=np.mod(ix*.1031,1),np.mod(iy*.1031,1)
dot=a*(b+33.33)+b*(a+33.33)+a*(a+33.33)
noise=encode(((a+b+2*dot)*(a+dot))%1)
cv.imwrite(str(dest/'lattice.png'),noise[::-1])
def frame(name,i,pixels):
 cv.imwrite(str(dest/f'{name}{i:04}.png'),pixels[::-1,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,1])
def tile(j,k,img):
 yy,xx=divmod(k,16)
 atlas[j,yy*260:yy*260+260,xx*260:xx*260+260]=np.pad(encode(img),((2,2),(2,2),(0,0)),mode='edge' if j==5 else 'wrap')
with open(dest/'Ocean.mdd','wb') as file:
 file.write(struct.pack('>ii',303,x.size))
 (np.arange(303)/24).astype('>f4').tofile(file)
 for k in range(303):
  i=k+81
  path=sim/f'{i}.bin'
  for _ in range(120):
   if path.exists() and path.stat().st_size==6291456:break
   time.sleep(1)
  raw=np.fromfile(path,'<f2').astype('f')
  assert np.isfinite(raw).all(),i
  fields=raw[:8*256*256*4].reshape(8,256,256,4)
  dis=sum(cv.remap(fields[j*2],maps[j],None,cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP) for j in range(3))
  np.stack([x+dis[:,:,0],y-dis[:,:,2],dis[:,:,1]],2).astype('>f4').tofile(file)
  for j,extent in enumerate([6.,3.,.5]):
   d=fields[j*2].copy()
   d[:,:,:3]=d[:,:,:3]/extent+.5
   d[:,:,3]*=.5
   tile(j,k,d)
  for j in range(4):
   a=fields[2*j+1][:,:,:2]
   compression=fields[2*j][:,:,3:4]
   frame('Band'+str(j)+'_',i,encode(np.concatenate([.5+a/(2.5 if j<3 else .2),compression*.5],2)))
  for j in (0,1):
   a=fields[4*j+1][:,:,:2]/2.5
   b=fields[4*j+3][:,:,:2]/(2.5 if j==0 else .2)
   tile(j+3,k,np.concatenate([a,b],2)+.5)
  density=raw[8*256*256*4:].reshape(512,512,4)[:,:,0]
  # Sample the two portions of each ray with progressively wider kernels.
  flux=cv.resize(density,(256,256),interpolation=cv.INTER_AREA)
  blur=cv.GaussianBlur(flux,(0,0),.98)
  soft=cv.GaussianBlur(flux,(0,0),1.85)
  tex=np.stack([flux,blur,soft],2)/5
  frame('Flux',i,encode(tex))
  tile(5,k,np.concatenate((tex,np.ones_like(tex[:,:,:1])),2))
  if not k%36:print('Packed',i,flush=True)
for name,arr in zip(names,atlas):
 Image.fromarray(arr).save(dest/f'Under{name}.tga')
