"""Repack the actual RGBA upload sources frame-for-frame. No color conversion."""
from pathlib import Path
from PIL import Image
import numpy as np, json,base64
here=Path(__file__).resolve().parent.parent
ue=here/'out'
bl=here/'out'
out=here/'out'/'sync';out.mkdir(parents=True,exist_ok=True)
cam=json.loads((here/'shot/track.json').read_text())
assert cam==json.loads((bl/'track.json').read_text()) and len(cam)==480
ref=np.load(bl/'depth.npy',mmap_mode='r')
rest=np.zeros((224,224,3),dtype='f')
rest[:,:,0]=11+(np.arange(224)*2-224)*.068
rest[:,:,1]=(np.arange(224)[:,None]*2-70)*.068
wake=np.asarray(Image.open(bl/'Wake.png'))
err=[];peak=[];samples=0
def load(name):return np.asarray(Image.open(ue/'fields'/(name+'.tga')))
def encode(a):return base64.b64encode(a.tobytes())
(out/'drops.js').write_bytes(b'window.births=['+b','.join(b'"'+encode(load(n))+b'"' for n in ['BirthHi','BirthLo','Launch'])+b']')
for part in range(2):
 d=load('Field'+str(part));n=load('Normal'+str(part))
 for j in range(240):
  f=part*240+j
  r,c=divmod(j,16);sl=np.s_[448*r:448*r+448,448*c:448*c+448]
  y,x=divmod(f,24);assert np.array_equal(d[sl][:,:,3],wake[y*448:y*448+448,x*448:x*448+448])
  xyz=rest+(d[sl][::2,::2,:3].astype('f')/255-.5)*[9,9,7]
  e=xyz-ref[f];err.append(np.mean(e**2,axis=(0,1)));peak.append(abs(e).max(axis=(0,1)));samples+=e.shape[0]*e.shape[1]
  (out/f'{f}.js').write_bytes(b'window.upload('+str(f).encode()+b',"'+encode(d[sl])+b'","'+encode(n[sl])+b'")')
report=dict(samples=samples,max_error_m=np.max(peak,axis=0).tolist(),rms_m=np.sqrt(np.mean(err,axis=0)).tolist(),sameFoam=True,sameCamera=True)
print(report)
(out/'check.json').write_text(json.dumps(report,indent=2))
assert max(report['max_error_m'])<.0181
