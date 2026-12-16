"""World-space point cache, ray atlas, and optical holdouts for the three-way comparison."""
from pod_mesh import swim,primitives,here
import numpy as np,cv2 as cv,json
from PIL import Image
from scipy.spatial.transform import Rotation
out=here.parents[1]/'out'
root=out/'orca-pod'
dst=root/'cache'
dst.mkdir(exist_ok=True)
track=json.loads((root/'frames/track.json').read_text())
p,uv,n,faces=[],[],[],[]
offset=0
for points,idx,tex,part,norm in primitives():
 p.append(points);n.append(norm)
 faces.append(idx.astype('i')+offset)
 offset+=len(points)
 uv.append(tex if part==0 else np.full(tex.shape,-1))
p=np.vstack(p)
n=np.vstack(n)
tri=np.vstack(faces)
tri.astype('<i4').tofile(dst/'faces.bin')
np.vstack(uv).astype('<f4').tofile(dst/'uv.bin')
# Static UVs, dynamic vertex positions and normals in centimetres, UE Z up.
def unreal(a):return a[:,[2,0,1]]*[-1,1,1]
def export(i,d):
 mat=np.array(d['matrix']).reshape(4,4).T[:3,:3]
 heading,pitch,roll=Rotation.from_matrix(mat).as_euler('YXZ')
 angles.append([pitch,heading,roll])
 mask=np.zeros((648,1152,3),np.uint8)
 for j,pose in enumerate(d['animals']):
  if j==2 and not 120<=i<=236:continue
  transform=np.array(pose['matrix']).reshape(4,4).T
  xyz=swim(p,pose,pose['time'])@transform[:3,:3].T+transform[:3,3]
  theta=np.interp((p[:,0]+3.64249)*64/7.16146,np.arange(65),np.array(pose['bones'])[:,2])
  c,s=np.cos(theta),np.sin(theta)
  a,b,z=n.T
  norm=np.column_stack((a*c-b*s,a*s+b*c,z))@transform[:3,:3].T
  norm/=np.maximum(1.e-6,np.linalg.norm(norm,axis=1,keepdims=True))
  np.stack([100*unreal(xyz),unreal(norm)]).astype('<f4').tofile(dst/f'{i:04d}-{j}.bin')
  v=(xyz-d['eye'])@mat
  f=324*20.6/18/np.tan(np.deg2rad(d['fov'])*.5)
  q=(v[:,:2]*[f,-f]/np.maximum(.01,-v[:,2:])+[576,324]).round().astype('i')
  if q[:,0].max()<0 or q[:,0].min()>=1152 or q[:,1].min()>=648:continue
  # Fill projected front faces only. Close internal sub-pixel cracks.
  a,b,c=q[tri].transpose(1,0,2)
  left,right=b-a,c-a
  front=(left[:,0]*right[:,1]-left[:,1]*right[:,0])<0
  m=np.zeros(mask.shape[:2],np.uint8)
  for triangle in q[tri[front]]:cv.fillConvexPoly(m,triangle,255)
  mask[:,:,j]=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
 cv.imwrite(str(dst/f'hold{i:04d}.png'),mask)
angles=[]
atlas=Image.new('RGB',(16*384,19*384))
Image.open(out/'orca-skin/pigment-roughness-height.png').convert('RGB').save(dst/'PodSkin.tga')
for i,d in enumerate(track[81:],81):
 k=i-81
 with Image.open(root/f'frames/field{i:04d}.png') as im:
  atlas.paste(im.convert('RGB').resize((384,384),Image.Resampling.LANCZOS),(384*(k%16),384*(k//16)))
 export(i,d)
 if not i%24:print('Cache',i,flush=True)
atlas.save(dst/'PodFlux.tga')
(dst/'angles.json').write_text(json.dumps(angles))
