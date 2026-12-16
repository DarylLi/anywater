drops=np.load(out/'spindrift.npy')
me=b.data.meshes.new('Crest events • birth frame, velocity, radius')
me.vertices.add(len(drops));me.vertices.foreach_set('co',np.ascontiguousarray(drops[:,:3]).ravel())
for name,v in [('velocity',drops[:,3:6]),('birth',drops[:,6]),('radius_m',drops[:,7])]:
    a=me.attributes.new(name,'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT','POINT')
    a.data.foreach_set('vector' if v.ndim==2 else 'value',np.ascontiguousarray(v).ravel())
me.update()
spr=b.data.objects.new('02   /   Spindrift   •   gravity and wind',me);s.collection.objects.link(spr)
mat=b.data.materials.new('02   /   Airborne brine');mat.use_nodes=True
p=mat.node_tree.nodes.get('Principled BSDF').inputs;p['Base Color'].default_value=(.63,.83,.92,1);p['Roughness'].default_value=.28
p['Emission Color'].default_value=(.22,.41,.57,1);p['Emission Strength'].default_value=1.1
mod=spr.modifiers.new('Spindrift • 24 fps','NODES')
t=mod.node_group=b.data.node_groups.new('Spindrift • ballistic motion','GeometryNodeTree')
t.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
t.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
def named(name,kind='FLOAT'):
    n=node('GeometryNodeInputNamedAttribute',name);n.data_type=kind;n.inputs['Name'].default_value=name;return n.outputs['Attribute']
age=mul(sub(node('GeometryNodeInputSceneTime').outputs['Frame'],named('birth')),1/24)
cut=node('GeometryNodeDeleteGeometry');cut.domain='POINT'
setin(cut.inputs['Geometry'],node('NodeGroupInput').outputs[0])
setin(cut.inputs['Selection'],add(math('LESS_THAN',age,0),math('GREATER_THAN',age,.58)))
adv=node('ShaderNodeVectorMath','Initial momentum');adv.operation='SCALE'
setin(adv.inputs[0],named('velocity','FLOAT_VECTOR'));setin(adv.inputs['Scale'],age)
shift=node('GeometryNodeSetPosition')
setin(shift.inputs[0],cut.outputs[0])
setin(shift.inputs['Offset'],vec('ADD',adv.outputs[0],vec('MULTIPLY',xyz(mul(age,age),mul(age,age),mul(age,age)),(-2.85,-.82,-4.905))))
pts=node('GeometryNodeMeshToPoints');pts.mode='VERTICES'
setin(pts.inputs['Mesh'],shift.outputs[0]);setin(pts.inputs['Radius'],mul(mul(.53,named('radius_m')),fade(age,.58,.15)))
surf=node('GeometryNodeSetMaterial');setin(surf.inputs[0],pts.outputs[0]);surf.inputs['Material'].default_value=mat
setin(node('NodeGroupOutput').inputs[0],surf.outputs[0]);arrange(t)
