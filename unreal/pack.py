from pathlib import Path
from PIL import Image
import numpy as np
dst=Path(__file__).resolve().parents[1]/'out/fields'
a=np.load(dst.parent/'spindrift.npy').astype(float)
f=np.floor(a[:,6]+.5).astype(int)
# Each row is one birth cohort. Shift from Blender X right, Y forward to Unreal X forward, Y right.
p=a[:,[1,0,2]]-[0,11,0]
v=a[:,[4,3,5]]
scale=np.array([40,40,4])
origin=np.array([-8,-20,0])
q=np.rint(65535*((p-origin)/scale))
assert q.min()>=0 and q.max()<=65535
q=q.astype('uint16')
def encode(x):return np.uint8(np.clip(np.rint(x*255),0,255))
data=np.column_stack((q>>8,encode(a[:,7]/.014),q&255,encode(a[:,6]-f+.5),encode((v+8)/16),np.full(len(a),255,dtype='uint8')))
packed=np.zeros((496,4608,12),'uint8')
for i in range(496):
 lo,hi=np.searchsorted(f,[i-15,i-14]);packed[i,:hi-lo]=data[lo:hi]
for j,name in enumerate(('BirthHi','BirthLo','Launch')):
 Image.fromarray(packed[:,:,j*4:j*4+4]).save(dst/(name+'.tga'))
wake=np.asarray(Image.open(dst.parent/'Wake.png'))
for part in [0,1]:
 for key in ['Field','Normal']:
  a=np.load(dst/(key+str(part)+'.npy'))
  if key=='Field':
   for i in range(240):
    y,x=divmod(part*240+i,24)
    ny,nx=divmod(i,16)
    a[ny*448:ny*448+448,nx*448:nx*448+448,3]=wake[y*448:y*448+448,x*448:x*448+448]
  Image.fromarray(a).save(dst/(key+str(part)+'.tga'))
print('packed',len(data),'position error mm',np.max(np.abs(q*scale/65535+origin-p))*1000)
