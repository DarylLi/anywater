import numpy as np, bpy as b
from pathlib import Path
root=next(d for d in Path(__file__).resolve().parents if (d/'profiles.json').is_file())
out=root/'out';out.mkdir(exist_ok=True)
scene=b.context.scene
def grid(x,y,name):
    X,Y=np.meshgrid(x,y)
    co=np.stack([X,Y,X*0],axis=-1).astype('f').reshape(-1,3)
    n=len(x)
    j=np.arange(len(co)-n).reshape(-1,n)[:,:-1].ravel()
    faces=np.stack([j,j+1,j+1+n,j+n],axis=-1).astype('i')
    if name.startswith('01'):
        # Keep a wide apron on both sides and behind the track for secondary rays.
        mask=(co[j,1]>-7)&(np.abs(co[j,0]-11)<np.maximum(19,22+co[j,1]*1.55))
        faces=faces[mask]
        j=j[mask]
        selected=np.zeros(len(co),bool)
        selected[faces]=True
        faces=(np.cumsum(selected,dtype='i')-1)[faces]
        co=co[selected]
        print('Shot vertex budget',len(co))
    me=b.data.meshes.new(name)
    me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel())
    me.loops.add(faces.size);me.loops.foreach_set('vertex_index',faces.ravel())
    me.polygons.add(len(j));me.polygons.foreach_set('loop_start',np.arange(len(j),dtype='i')*4)
    me.polygons.foreach_set('use_smooth',np.ones(len(j),bool))
    me.update(calc_edges=True)
    me.attributes.new('drift','FLOAT_VECTOR','POINT').data.foreach_set('vector',co.ravel())
    ob=b.data.objects.new(name,me);scene.collection.objects.link(ob)
    return ob
def band(ob,label,size,seed,vel,scale,chop,angle,align,res,spec='PHILLIPS'):
    m=ob.modifiers.new(label,'OCEAN')
    m.geometry_mode='DISPLACE';m.resolution=m.viewport_resolution=res;m.spatial_size=size
    m.wave_alignment=align;m.wave_direction=angle;m.wind_velocity=vel;m.wave_scale=scale
    m.damping=.88;m.choppiness=chop;m.random_seed=seed;m.wave_scale_min=.037
    m.spectrum=spec;m.use_foam=True;m.foam_layer_name=label;m.foam_coverage=0
    m.driver_add('time').driver.expression='8.0+(frame-1)/24'
    return m
def waves(o):
    band(o,'Swell',82,81,16,1.81,1.97,-1.99,.67,23)
    band(o,'Wind',19,13,9,.737,1.77,-.94,.49,19)
def coords(o,n):
    m=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
    xyz=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',xyz)
    return xyz.reshape(n,-1,3)
def jac(xyz,d):
    dy,dx=np.gradient(xyz,d,axis=(0,1))
    return dx[:,:,0]*dy[:,:,1]-dy[:,:,0]*dx[:,:,1]
