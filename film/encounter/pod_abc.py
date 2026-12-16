"""Write the animated mesh cache for the editable UE Sequencer shot.
UE imports these Alembic points in centimetres with an identity transform.
"""
import bpy as b, numpy as np
from pathlib import Path
cache=Path(__file__).resolve().parents[2]/'out/orca-pod/cache'
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.fps=24
sc.frame_start=1
sc.frame_end=303
uv=np.fromfile(cache/'uv.bin','<f4').reshape(-1,2)
faces=np.fromfile(cache/'faces.bin','<i4').reshape(-1,3)
# Convert from UE space to Blender. The exporter rotates +Z into +Y.
def geometry(i):
 pieces=[]
 for j in range(3):
  frame=i if j!=2 else min(236,max(120,i))
  xyz=np.fromfile(cache/f'{frame:04}-{j}.bin','<f4').reshape(2,-1,3)[0]
  pieces.append(xyz[:,[0,2,1]]*[1,-1,1])
 return np.vstack(pieces).astype('<f4')
mesh=b.data.meshes.new('Orca Pod')
polys=np.vstack([faces+j*len(uv) for j in range(3)])
mesh.from_pydata(geometry(81).tolist(),[],polys.tolist())
mesh.update()
mesh.polygons.foreach_set('use_smooth',np.ones(len(polys),bool))
mesh.uv_layers.new(name='Skin').data.foreach_set('uv',np.tile(uv[faces.ravel()],(3,1)).ravel())
obj=b.data.objects.new('Pod',mesh)
sc.collection.objects.link(obj)
# An evaluated modifier tells Alembic that the mesh deforms over time.
import struct
path=cache/'Pod.mdd'
with path.open('wb') as f:
 f.write(struct.pack('>II',303,len(mesh.vertices)))
 (np.arange(303)/24).astype('>f4').tofile(f)
 for frame in range(81,384):geometry(frame).astype('>f4').tofile(f)
mod=obj.modifiers.new('World points','MESH_CACHE')
mod.cache_format='MDD'
mod.filepath=str(path)
mod.frame_start=1
mod.forward_axis='POS_Y'
mod.up_axis='POS_Z'
b.ops.wm.alembic_export(filepath=str(cache/'Pod.abc'),start=1,end=303,uvs=True,normals=True,flatten=True)
assert (cache/'Pod.abc').stat().st_size>300_000_000
