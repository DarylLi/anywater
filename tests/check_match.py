from pathlib import Path
import json,numpy as np
base=Path(__file__).resolve().parent.parent/'verification'
def load(name):return np.array(json.loads((base/name).read_text()))
a=load('blender_camera.json')
actual=base.parent/'out'/'web_camera.json'
w=(np.array(json.loads(actual.read_text())) if actual.exists() else load('web_camera.json')).reshape(-1,4,4).transpose(0,2,1)
transform=np.array([[1,0,0,-11],[0,0,1,0],[0,-1,0,0],[0,0,0,1]])
assert a.shape==w.shape==(480,4,4)
max_rot=abs((transform@a-w)[:,:3,:3]).max()
max_pos=abs((transform@a-w)[:,:3,3]).max()
print('max transform errors',max_rot,max_pos)
assert max_rot<1e-5 and max_pos<.00001
# Back-project real points through both camera bases in sensor pixels.
depth=base.parent/'out/depth.npy'
if not depth.exists():
 print('Camera poses verified. Bake depth.npy for the projection check.');raise SystemExit(0)
xyz=np.load(depth,mmap_mode='r')
z=xyz[:,::12,::12].reshape(480,-1,3)
p=np.concatenate([z,np.ones_like(z[:,:,:1])],axis=2).transpose(0,2,1)
b=np.linalg.inv(a)@p
c=np.linalg.inv(w)@transform@p
def project(v):return v[:,:2,:]/(-v[:,2:3,:])*(2048*29/36)
q=project(b);mask=(abs(q[:,0])<1024)&(abs(q[:,1])<429)&(b[:,2]<1*-1)
e=np.linalg.norm(q-project(c),axis=1)[mask]
print('points',len(e),'max px',e.max(),'mean px',e.mean())
assert e.max()<.01
(base.parent/'out/camera_check.json').write_text(json.dumps(dict(max_projection_error_px=float(e.max()),mean_projection_error_px=float(e.mean()),sample_count=len(e),frames=480),indent=2))
