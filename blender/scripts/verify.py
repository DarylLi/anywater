import bpy as b
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[2]/'out'
b.ops.wm.read_factory_settings(use_empty=True)
with b.data.libraries.load(str(root/'Drift.blend'),link=False) as (lib,app):
    app.collections=[n for n in lib.collections if n.startswith('Drift')]
coll=app.collections[0]
s=b.context.scene;s.collection.children.link(coll)
o,spr=sorted(coll.objects,key=lambda ob: ob.name)
g=next(n for n in o.data.materials[0].node_tree.nodes if n.type=='GROUP').node_tree
im=next(n.image for n in g.nodes if n.type=='TEX_IMAGE')
assert im.packed_file and tuple(im.size)==(10752,8960)
print('Packed',im.packed_file.size,flush=True)
sg=spr.modifiers[0].node_group
sink=next(n for n in sg.nodes if n.type=='GROUP_OUTPUT')
to_mesh=sg.nodes.new('GeometryNodePointsToVertices')
sg.links.new(sink.inputs[0].links[0].from_socket,to_mesh.inputs[0]);sg.links.new(to_mesh.outputs[0],sink.inputs[0])
for f in (1,144,145,360,480):
    s.frame_set(f);dg=b.context.evaluated_depsgraph_get()
    co=o.evaluated_get(dg).data
    xyz=np.empty(len(co.vertices)*3,'f');co.vertices.foreach_get('co',xyz)
    assert np.isfinite(xyz).all() and np.std(xyz[2::3])>.1
    assert [n.outputs[0].default_value for n in g.nodes if n.type=='VALUE']==[(f-1)%24,(f-1)//24]
    assert all(d.driver.is_valid for ob in (o,g) for d in ob.animation_data.drivers)
    count=len(spr.evaluated_get(dg).data.vertices)
    assert count>0
    print(f,'droplets',count,'vertices',len(co.vertices),'z range',xyz[2::3].min(),xyz[2::3].max(),'spray',spr.evaluated_get(dg).dimensions[:],flush=True)
assert len(s.objects)==2
print('APPEND_OK')
