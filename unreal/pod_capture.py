"""Run on L_Dive in a dedicated offscreen UE editor. Do not save over the source level."""
import json,struct,traceback,math
from pathlib import Path
import unreal as u
folder=Path(__file__).resolve().parent
exec((folder/'dive.py').read_text(encoding='utf-8-sig').split('import json\nbase=')[0])
P='/Game/AnyWaterPod/'
root=folder.parent/'out/orca-pod'
cache=root/'cache'
under='-Underface' in u.SystemLibrary.get_command_line()
proof='-ProofPod' in u.SystemLibrary.get_command_line()
out=folder.parent/'out/underface'/('testue' if proof else 'ue') if under else root/'ue'
out.mkdir(exist_ok=True)
def data_tex(name):
 if not E.does_asset_exist(P+name):
  task=setp(u.AssetImportTask(),filename=str(cache/(name+'.tga')),destination_path=P.rstrip('/'),automated=True,replace_existing=False,save=False)
  asset.import_asset_tasks([task])
  tex=u.load_asset(P+name)
  assert tex
  setp(tex,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,srgb=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,never_stream=True,max_texture_size=8192)
  assert E.save_loaded_asset(tex,False)
 return node('TextureObject',texture=u.load_asset(P+name),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

def actor(label):return next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS '+label)
def positions(i,j):
 data=(cache/f'{i:04d}-{j}.bin').read_bytes()
 xyz=[V(x,y,z) for x,y,z in struct.iter_unpack('<fff',data)]
 assert len(xyz)==2*len(uvs)
 return xyz[:len(uvs)],xyz[len(uvs):]

def animal(j):
 a=A.spawn_actor_from_class(u.Actor,V(),u.Rotator())
 a.set_actor_label('Orca '+['Lead','Companion','Close'][j])
 sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
 root_handle=sub.k2_gather_subobject_data_for_instance(a)[0]
 h,reason=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root_handle,new_class=u.ProceduralMeshComponent))
 lib=u.SubobjectDataBlueprintFunctionLibrary
 c=lib.get_object(lib.get_data(h))
 c.set_cast_shadow(False)
 c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 verts,normals=positions(181,j)
 c.create_mesh_section(0,verts,indices,normals,uvs,[],[],False)
 c.set_material(0,skin)
 return c

def pose(i):
 data=track[i]
 x,y,z=data['eye']
 pitch,heading,roll=angles[i-81]
 cam.set_actor_location_and_rotation(V(-z*100,x*100,y*100),u.Rotator(pitch=math.degrees(pitch),yaw=-math.degrees(heading),roll=-math.degrees(roll)),False,True)
 cc.set_field_of_view(math.degrees(2*math.atan(16/9*math.tan(math.radians(data['fov'])/2)*(1. if under else 18/20.6))))
 if under:
  for m in (sky,sea):m.set_scalar_parameter_value('Shot',float(i-81))
 else:sea.set_scalar_parameter_value('FrameIndex',float(round(81+(i-81)*52/62 if i<143 else 133+(i-143)*154/240)))
 for m in (sky,sea):m.set_scalar_parameter_value('Wet',data['depth'])
 dynamic.set_scalar_parameter_value('Shot',float(i-81))
 for j,c in enumerate(pod):
  show=j!=2 or 120<=i<=236
  c.set_visibility(show)
  if show:
   verts,normals=positions(i,j)
   c.update_mesh_section(0,verts,normals,[],[],[])

def file(i):return out/f'{i:04d}.png'
def tick(dt):
 global last,hold
 try:
  if last and not last.exists():return
  if not queue:
   print('POD_COMPLETE')
   u.unregister_slate_post_tick_callback(handle)
   u.SystemLibrary.quit_editor()
   return
  if hold==0:pose(queue[0])
  hold+=1
  if hold==4:
   last=file(queue.pop(0))
   res='1920x1080' if under else '1152x648'
   cmd('HighResShot '+res+' filename='+last.as_posix())
   hold=0
 except Exception:
  traceback.print_exc()
  u.unregister_slate_post_tick_callback(handle)
  u.SystemLibrary.quit_editor()

try:
 assert U.get_editor_world().get_name()=='L_Dive'
 track=json.loads((root/'frames/track.json').read_text())
 angles=json.loads((cache/'angles.json').read_text())
 uvs=[u.Vector2D(x,y) for x,y in struct.iter_unpack('<ff',(cache/'uv.bin').read_bytes())]
 indices=[x for x, in struct.iter_unpack('<i',(cache/'faces.bin').read_bytes())]
 if under:
  exec((folder/'ceiling.py').read_text(encoding='utf-8-sig'))
  surface,dome=build_ceiling()
  actor('Wind sea').get_component_by_class(u.InstancedStaticMeshComponent).set_material(0,surface)
  actor('Dawn').get_component_by_class(u.StaticMeshComponent).set_material(0,dome)
  cmd('ShowFlag.Tonemapper 0')
  skin=u.load_asset(P+'M_Pod')
 else:
  skin=material('M_Pod')
  inputs=dict(WP=node('WorldPosition'),Cam=node('CameraPositionWS'),NormalWS=node('PixelNormalWS'),UV=node('TextureCoordinate'),Skin=data_tex('PodSkin'),Density=data_tex('PodFlux'),Shot=node('ScalarParameter',parameter_name='Shot',default_value=100.))
  wire(custom((folder/'pod.hlsl').read_text(encoding='utf-8-sig'),inputs),'EMISSIVE_COLOR')
  finish()
 cam=actor('Breaker')
 cc=cam.get_component_by_class(u.CameraComponent)
 pod=[animal(j) for j in range(3)]
 A.set_selected_level_actors([])
 dynamic=pod[0].create_dynamic_material_instance(0)
 for c in pod[1:]:c.set_material(0,dynamic)
 sea=actor('Wind sea').get_component_by_class(u.InstancedStaticMeshComponent).create_dynamic_material_instance(0)
 sky=actor('Dawn').get_component_by_class(u.StaticMeshComponent).create_dynamic_material_instance(0)
 L.pilot_level_actor(cam)
 L.editor_set_game_view(True)
 cmd('r.SetNearClipPlane 3.6')
 cmd('r.HighResScreenshotDelay 4')
 cmd('r.MotionBlurQuality 0')
 cmd('r.DepthOfFieldQuality 0')
 order=list(dict.fromkeys([181,255,145,324,185,88,*range(81,384)]))
 if proof:order=[145,255,324,181,105,365]
 queue=[i for i in order if not file(i).exists()]
 pose(181)
 last=None
 hold=-180
 handle=u.register_slate_post_tick_callback(tick)
except Exception:
 traceback.print_exc()
 u.SystemLibrary.quit_editor()
