path=P+'L_Drift'
if not E.does_asset_exist(path):assert L.new_level(path)
assert U.get_editor_world().get_name()=='L_Drift'
def spawn(cls,name,loc=V(),rot=u.Rotator()):
 a=A.spawn_actor_from_class(cls,loc,rot)
 a.set_actor_label('OS '+name)
 return a
def field(name,mesh,material,points,scale,bounds):
 a=spawn(u.Actor,name)
 sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
 root=sub.k2_gather_subobject_data_for_instance(a)[0]
 h,reason=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root,new_class=u.InstancedStaticMeshComponent))
 lib=u.SubobjectDataBlueprintFunctionLibrary
 c=lib.get_object(lib.get_data(h))
 c.set_static_mesh(u.load_asset(mesh))
 c.set_material(0,material)
 c.set_cast_shadow(False)
 c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 setp(c,bounds_scale=bounds)
 ts=[]
 for x,y in points:
  t=u.Transform()
  t.translation=V(x,y,0)
  t.scale3d=V(scale,scale,1)
  ts.append(t)
 c.add_instances(ts,False,True,False)
 print('OS_INSTANCES',name,c.get_instance_count())
 return c
assert not any(a.get_actor_label().startswith('OS ') for a in A.get_all_level_actors())
seaComp=field('Wind sea','/Game/EasyWaterscape/System/StaticMeshes/SM_EWS_MeshTile_256',water,[(x*1800,y*1800) for x in range(-6,7) for y in range(-6,7)],18,1.7)
mistComp=field('Spindrift','/Engine/BasicShapes/Plane',spray,[(x*12.5,y*12.5) for x in range(-128,128) for y in range(-144,144)],.06,3)
s=spawn(u.StaticMeshActor,'Dawn')
sc=s.static_mesh_component
sc.set_static_mesh(u.load_asset('/Engine/BasicShapes/Sphere'))
sc.set_material(0,sky)
sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
sc.set_cast_shadow(False)
s.set_actor_scale3d(V(600,600,600))
import json,math
x0,y0,z0,yaw0,d0,r0,l0,*_=json.load(open(D+'../shot/track.json'))[0]
loc=V(y0*100,(x0-11)*100,z0*100)
rot=u.Rotator(pitch=-d0,yaw=yaw0,roll=r0)
cam=spawn(u.CameraActor,'Breaker',loc,rot)
cc=cam.get_component_by_class(u.CameraComponent)
cc.set_field_of_view(math.degrees(2*math.atan(18/l0)))
cc.set_aspect_ratio(2048/858)
cc.set_constraint_aspect_ratio(True)
setp(cam,auto_activate_for_player=u.AutoReceiveInput.PLAYER0)
grade=spawn(u.PostProcessVolume,'Night exposure')
settings=grade.get_editor_property('settings')
for key,value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=0.,bloom_intensity=.17,motion_blur_amount=.08,vignette_intensity=.29).items():
 setp(settings,**{'override_'+key:True,key:value})
setp(grade,unbound=True,settings=settings)
A.set_selected_level_actors([])
U.set_level_viewport_camera_info(loc,rot)
assert L.save_current_level()
L.pilot_level_actor(cam)
print('OS_READY')
