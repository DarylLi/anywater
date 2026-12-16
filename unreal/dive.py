from pathlib import Path
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
import random,math
asset=u.AssetToolsHelpers.get_asset_tools()
def setp(o,**props):
 for k,v in props.items():o.set_editor_property(k,v)
 return o
def material(name,alpha=False):
 global mat,row
 row=-750
 mat=u.load_asset(P+name) if E.does_asset_exist(P+name) else asset.create_asset(name,P.rstrip('/'),u.Material,u.MaterialFactoryNew())
 M.delete_all_material_expressions(mat)
 setp(mat,two_sided=True,shading_model=u.MaterialShadingModel.MSM_UNLIT)
 if alpha:setp(mat,blend_mode=u.BlendMode.BLEND_TRANSLUCENT)
 M.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
 return mat
def node(kind,x=-1050,**props):
 global row
 row+=180
 return setp(M.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,row),**props)
def custom(code,inputs,output=3,x=-480,mist=False):
 c=node('Custom',x,code=code,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(output)),inputs=[setp(u.CustomInput(),input_name=k) for k in inputs])
 if mist:setp(c,additional_outputs=[setp(u.CustomOutput(),output_name='Mist',output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)])
 for k,v in inputs.items():assert M.connect_material_expressions(v,'',c,k),k
 return c
def wire(c,k):assert M.connect_material_property(c,'',getattr(u.MaterialProperty,'MP_'+k))
def finish():
 M.layout_material_expressions(mat)
 M.recompile_material(mat)
 assert E.save_loaded_asset(mat,False)
import json
base=folder.parent/'out/submerge'
names=['Long','Swell','Detail','SlopeA','SlopeB','Light','Sky']
for suffix in names:
 name='Dive'+suffix
 if E.does_asset_exist(P+name): continue
 task=setp(u.AssetImportTask(),filename=str(base/(name+'.tga')),destination_path=P.rstrip('/'),automated=True,replace_existing=False,save=False)
 asset.import_asset_tasks([task])
 tex=u.load_asset(P+name)
 assert tex
 setp(tex,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,srgb=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,never_stream=True,max_texture_size=8192)
 assert E.save_loaded_asset(tex,False)
def texnode(suffix):
 return node('TextureObject',texture=u.load_asset(P+'Dive'+suffix),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
water=material('M_DiveOcean')
inputs=dict(WP=node('WorldPosition',world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),FrameIndex=node('ScalarParameter',parameter_name='FrameIndex',default_value=0.),LargeMap=texnode('Long'),MidMap=texnode('Swell'),SmallMap=texnode('Detail'))
sea=shader('dive.hlsl')
wire(custom(sea.replace('#ifdef VERTEX_PASS','#if 1'),inputs),'WORLD_POSITION_OFFSET')
inputs.update(SlopeA=texnode('SlopeA'),SlopeB=texnode('SlopeB'),Pano=texnode('Sky'),Flux=texnode('Light'),Cam=node('CameraPositionWS'),Wet=node('ScalarParameter',parameter_name='Wet',default_value=-1.))
wire(custom(sea.replace('#ifdef VERTEX_PASS','#if 0'),inputs),'EMISSIVE_COLOR')
finish()
sky=material('M_DiveSky')
wire(custom("""
float3 ray=normalize(-ViewDir);
if(Wet>.0) return lerp(float3(.0006,.012,.026),float3(.002,.062,.101),smoothstep(-.64,.94,ray.z));
float2 uv=float2(.5+atan2(ray.y,ray.x)/6.283185,.5+asin(clamp(ray.z,-1.,1.))/3.14159);
return 20.*pow(abs(Texture2DSampleLevel(Pano,PanoSampler,uv,0).rgb),4.);
""",dict(ViewDir=node('CameraVectorWS'),Pano=texnode('Sky'),Wet=node('ScalarParameter',parameter_name='Wet',default_value=-1.))),'EMISSIVE_COLOR')
finish()
def build_level():
 path=P+'L_Dive'
 if not E.does_asset_exist(path):assert L.new_level(path)
 assert U.get_editor_world().get_name()=='L_Dive'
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
 seaComp=field('Wind sea',water_grid(),water,[(x*1400,y*1400) for x in range(-6,7) for y in range(-6,7)],14,2.1)
 s=spawn(u.StaticMeshActor,'Dawn')
 sc=s.static_mesh_component
 sc.set_static_mesh(u.load_asset('/Engine/BasicShapes/Sphere'))
 sc.set_material(0,sky)
 sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 sc.set_cast_shadow(False)
 s.set_actor_scale3d(V(600,600,600))
 import json,math
 first=json.loads((base/'track.json').read_text())[0]
 x,y,z=first['eye']
 pitch,heading,bank=first['angles']
 loc=V(-z*100,x*100,y*100)
 rot=u.Rotator(pitch=math.degrees(pitch),yaw=-math.degrees(heading),roll=-math.degrees(bank))
 cam=spawn(u.CameraActor,'Breaker',loc,rot)
 cc=cam.get_component_by_class(u.CameraComponent)
 cc.set_field_of_view(math.degrees(2*math.atan(16/9*math.tan(math.radians(first["fov"])/2))))
 cc.set_aspect_ratio(16/9)
 cc.set_constraint_aspect_ratio(True)
 setp(cam,auto_activate_for_player=u.AutoReceiveInput.PLAYER0)
 grade=spawn(u.PostProcessVolume,'Night exposure')
 settings=grade.get_editor_property('settings')
 for key,value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=0.,bloom_intensity=.17,motion_blur_amount=0.,vignette_intensity=.29).items():
  setp(settings,**{'override_'+key:True,key:value})
 setp(grade,unbound=True,settings=settings)
 A.set_selected_level_actors([])
 U.set_level_viewport_camera_info(loc,rot)
 assert L.save_current_level()
 L.pilot_level_actor(cam)
 print('OS_READY')
if not E.does_asset_exist(P+'L_Dive'):build_level()
