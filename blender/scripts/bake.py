"""Sample the moving surface in material coordinates. Store a short, decaying whitecap history."""
from pathlib import Path
exec(Path(__file__).with_name('waves.py').read_text(encoding='utf-8-sig'))
import struct,zlib
def png(path,ar):
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    stream=np.pad(ar,((0,0),(1,0))).tobytes()
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',ar.shape[1],ar.shape[0],8,0,0,0,0))+chunk(b'IDAT',zlib.compress(stream,3))+chunk(b'IEND',b''))
w,h=448,448
d=.068
o=grid(11+(np.arange(w)-w/2)*d,(np.arange(h)-70)*d,'Sampler');waves(o)
band(o,'Capillary',6,23,7,.18,1.32,-2.35,.55,14)
def quant(a):return np.uint8(np.clip(a*255+.5,0,255))
atlas=np.empty((20*h,24*w),np.uint8)
survey=np.lib.format.open_memmap(out/'depth.npy',mode='w+',dtype='f',shape=(480,224,224,3))
rng=np.random.default_rng(719)
trail=np.zeros((h,w),'f');last=None;drops=[]
for f in range(-24,481):
    scene.frame_set(f);xyz=coords(o,h)
    z=xyz[:,:,2]
    z+=.225*np.clip(z,0,1.5)**2
    J=jac(xyz,d)
    J=.56*J+.11*(np.roll(J,1,0)+np.roll(J,-1,0)+np.roll(J,1,1)+np.roll(J,-1,1))
    energy=np.clip((.401-J)*3.75,0,1)*np.clip((z+.19)*1.54,.05,1)
    trail=np.maximum(energy,(.81*trail+.085*np.roll(trail,-1,1)+.045*np.roll(trail,-1,0)+.06*np.roll(trail,1,0))*.957)
    if f>0:
        r,c=divmod(f-1,24)
        foam=quant(trail*.70+energy*.30)
        atlas[r*h:r*h+h,c*w:c*w+w]=foam
        survey[f-1]=xyz[::2,::2]
    if f>=-15:
        vel=(xyz-last)*24
        ys,xs=np.nonzero((energy>.76)&(vel[:,:,2]>-.24)&(z>.48)&(xyz[:,:,1]>-3))
        count=min(4450,len(xs)*6)
        ii=rng.integers(0,len(xs),count);idx=(ys[ii],xs[ii])
        pos=xyz[idx]+rng.normal(0,[.036,.036,.021],(count,3))
        v=vel[idx]*.73+rng.normal([-.97,-.44,1.33],[.58,.52,.59],(count,3))
        radius=np.clip(rng.lognormal(-5.84,.61,count),.0011,.014)
        keep=(pos[:,1]>-2)&(pos[:,1]<22)&(np.abs(pos[:,0]-11)<12.8)
        drops.append(np.column_stack([pos,v,(f+rng.random(count)-.5),radius])[keep])
    last=xyz
    if f%24==0:print(f,'coverage',np.mean(trail>.45),flush=True)
png(out/'Wake.png',atlas)
spray=np.concatenate(drops).astype('f')
np.save(out/'spindrift.npy',spray)
print(spray.shape);survey.flush()
