"""Sample both time ranges independently. Use original foam and check against saved geometry."""
from pathlib import Path
import sys
exec(Path(__file__).with_name('waves.py').read_text(encoding='utf-8-sig'))
dest=out/'fields';dest.mkdir(exist_ok=True)
part=int(sys.argv[-1])
w=h=448;d=.068
o=grid(11+(np.arange(w)-w/2)*d,(np.arange(h)-70)*d,'Sampler');waves(o)
band(o,'Capillary',6,23,7,.18,1.32,-2.35,.55,14)
base=np.array([v.co[:] for v in o.data.vertices],'f').reshape(h,w,3)
ref=np.load(out/'depth.npy',mmap_mode='r')
def quant(a):return np.uint8(np.clip(a*255+.5,0,255))
fields=np.lib.format.open_memmap(dest/f'Field{part}.npy',mode='w+',dtype='uint8',shape=(6720,7168,4))
normal=np.lib.format.open_memmap(dest/f'Normal{part}.npy',mode='w+',dtype='uint8',shape=fields.shape)
for n in range(240):
    i=240*part+n
    scene.frame_set(i+1);xyz=coords(o,h)
    z=xyz[:,:,2];z+=.225*np.clip(z,0,1.5)**2
    err=np.max(abs(xyz[::2,::2]-ref[i]))
    assert err<.0003,(i,err)
    dy,dx=np.gradient(xyz,d,axis=(0,1))
    norm=np.cross(dx,dy)
    J=norm[:,:,2]
    J=.56*J+.11*(np.roll(J,1,0)+np.roll(J,-1,0)+np.roll(J,1,1)+np.roll(J,-1,1))
    energy=np.clip((.401-J)*3.75,0,1)*np.clip((z+.19)*1.54,.05,1)
    norm[:,:,2]=np.maximum(norm[:,:,2],.035)
    y,x=divmod(n,16)
    sl=np.s_[y*h:y*h+h,x*w:x*w+w]
    fields[sl][:,:,:3]=quant((xyz-base)/[9,9,7]+.5)
    normal[sl][:,:,:3]=quant(.5+.5*norm/np.linalg.norm(norm,axis=2,keepdims=True))
    normal[sl][:,:,3]=quant(energy)
    if i%24==0:print(i,err,flush=True)
normal.flush();fields.flush()
print('FIELD_COMPLETE',part)
