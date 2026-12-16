"""Convert the FFT readback into Unreal texture atlases and a Blender point cache."""
from pathlib import Path
import numpy as np,struct,json,cv2
from PIL import Image
base=Path(__file__).resolve().parents[1]/'out/submerge'
sky=np.fromfile(base/'sky.bin','<f2').reshape(768,1536,4).astype('f')
cv2.imwrite(str(base/'Sky.hdr'),sky[::-1,:,2::-1])
def encode(a): return np.uint8(np.clip(np.rint(a*255),0,255))
Image.fromarray(encode(np.power(sky[:,:,:3]/20,.25))).save(base/'DiveSky.tga')
# Two pixels of periodic padding keep linear filtering within each frame.
names=['Long','Swell','Detail','SlopeA','SlopeB','Light']
atlas=np.zeros((6,18*260,16*260,4),np.uint8)
axis=np.r_[np.geomspace(340,14,46)[:-1]*-1,np.arange(-14,14,.0625),np.geomspace(14,340,46)].astype('f')
x,y=np.meshgrid(axis,axis+3)
xy=np.stack((x,-y),2)
np.save(base/'axis.npy',axis)
f=open(base/'ocean.mdd','wb')
f.write(struct.pack('>ii',288,x.size))
f.write((np.arange(288)/24).astype('>f4').tobytes())
def sample(a,r):
    return cv2.remap(a,(xy*(256/r)-.5).astype('f'),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
for i in range(288):
    a=np.fromfile(base/f'{i}.bin','<f2').astype('f')
    fields=a[:8*256*256*4].reshape(8,256,256,4)
    assert np.isfinite(a).all()
    disp=sum(sample(fields[j],r) for j,r in [(0,600),(2,85),(4,12)])
    f.write(np.stack([x+disp[:,:,0],y-disp[:,:,2],disp[:,:,1]],axis=2).astype('>f4').tobytes())
    for k in range(3):
        q=fields[2*k].copy()
        q[:,:,:3]=.5+q[:,:,:3]/[6.,3.,.5][k]
        q[:,:,3]*=.5
        atlas[k,i//16*260:i//16*260+260,i%16*260:i%16*260+260]=np.pad(encode(q),((2,2),(2,2),(0,0)),mode='wrap')
    for j in [0,1]:
        slopes=np.concatenate([fields[j*4+1,:,:,:2],fields[j*4+3,:,:,:2]],2)
        atlas[3+j,i//16*260:i//16*260+260,i%16*260:i%16*260+260]=np.pad(encode(.5+slopes*.4),((2,2),(2,2),(0,0)),mode='wrap')
    light=cv2.resize(a[8*256*256*4:].reshape(512,512,4)[:,:,0],(256,256),interpolation=cv2.INTER_AREA)
    atlas[5,i//16*260:i//16*260+260,i%16*260:i%16*260+260]=np.pad(encode(light*.25),2,mode='edge')[:,:,None]
f.close()
for name,arr in zip(names,atlas):
    Image.fromarray(arr).save(base/f'Dive{name}.tga')
print('Packed',x.size,'vertices',len(json.loads((base/'track.json').read_text())),'poses')
