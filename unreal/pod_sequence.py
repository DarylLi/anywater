"""Editable underwater replay in native Sequencer, separate from the source level."""
import json,math,traceback
from pathlib import Path
import unreal as u
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
root=folder.parent/'out/orca-pod'
core=P
P='/Game/AnyWaterPod/'
under='-Underface' in u.SystemLibrary.get_command_line()
dest='/Game/AnyWaterUnder/' if under else P
level='L_Under' if under else 'L_Pod'
shot='LS_Under' if under else 'LS_Pod'
asset=u.AssetToolsHelpers.get_asset_tools()
def prop(obj,**kwargs):
 for k,v in kwargs.items():obj.set_editor_property(k,v)
 return obj
def import_anim():
 if not E.does_asset_exist(P+'Pod'):
  abc=prop(u.AbcImportSettings(),import_type=u.AlembicImportType.GEOMETRY_CACHE)
  abc.conversion_settings=prop(abc.conversion_settings,preset=u.AbcConversionPreset.CUSTOM,scale=V(1,1,1),rotation=V(),flip_v=False,flip_u=False)
  abc.sampling_settings=prop(abc.sampling_settings,frame_start=1,frame_end=303,frame_steps=1,skip_empty=True)
  abc.geometry_cache_settings=prop(abc.geometry_cache_settings,flatten_tracks=True,apply_constant_topology_optimizations=True,compressed_position_precision=.025,compressed_texture_coordinates_number_of_bits=16)
  task=prop(u.AssetImportTask(),filename=str(root/'cache/Pod.abc'),destination_path=P.rstrip('/'),automated=True,options=abc,save=True,replace_existing=False)
  asset.import_asset_tasks([task])
  print('POD_IMPORT',task.imported_object_paths)
 anim=u.load_asset(P+'Pod')
 assert isinstance(anim,u.GeometryCache)
 return anim

def actor(name):return next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS '+name)
def section(binding,cls):
 t=binding.add_track(cls)
 if cls==u.MovieSceneComponentMaterialTrack:t.set_material_index(0)
 s=t.add_section()
 s.set_range(81,384)
 return s
def component(parent,c):
 b=seq.add_possessable(c)
 b.set_parent(parent)
 return b
def parameter(s,name,i,value):
 # Parameter sections take tick-resolution time, channel helpers take display frames.
 tick=u.FrameNumber(i*1000)
 if isinstance(s,u.MovieSceneComponentMaterialParameterSection):
  s.add_scalar_parameter_key(prop(u.MaterialParameterInfo(),name=name),tick,float(value),'','',u.MovieSceneKeyInterpolation.LINEAR)
 else:s.add_scalar_parameter_key(name,tick,float(value),u.MovieSceneKeyInterpolation.LINEAR)

def build():
 global seq
 assert not E.does_asset_exist(dest+shot),'Existing shot preserved'
 anim=import_anim()
 skin=u.load_asset(P+'M_Pod')
 if not under:
  M.set_material_usage(skin,u.MaterialUsage.MATUSAGE_GEOMETRY_CACHE)
  M.recompile_material(skin)
  E.save_loaded_asset(skin,False)
 if not E.does_asset_exist(dest+level):
  assert L.new_level_from_template(dest+level,core+'L_Dive')
 else:assert L.load_level(dest+level)
 assert U.get_editor_world().get_name()==level
 a=next((a for a in A.get_all_level_actors() if a.get_actor_label()=='Orca Pod'),None)
 if a is None:
  a=A.spawn_actor_from_class(u.GeometryCacheActor,V(),u.Rotator())
  a.set_actor_label('Orca Pod')
 gc=a.get_geometry_cache_component()
 gc.set_geometry_cache(anim)
 gc.set_material(0,skin)
 print('POD_DURATION',gc.get_duration(),gc.get_num_materials())
 assert abs(gc.get_duration()-303/24)<.1
 cam=actor('Breaker')
 cc=cam.get_component_by_class(u.CameraComponent)
 sea=actor('Wind sea')
 sky=actor('Dawn')
 if under:
  for o,cls,m in [(sea,u.InstancedStaticMeshComponent,'M_Window'),(sky,u.StaticMeshComponent,'M_WaterColumn')]:
   mat=u.load_asset(dest+m)
   assert mat,m
   o.get_component_by_class(cls).set_material(0,mat)
 A.set_selected_level_actors([])
 seq=asset.create_asset(shot,dest.rstrip('/'),u.LevelSequence,u.LevelSequenceFactoryNew())
 seq.set_display_rate(u.FrameRate(24,1))
 seq.set_tick_resolution_directly(u.FrameRate(24000,1))
 seq.set_playback_start(81)
 seq.set_playback_end(384)
 whale=seq.add_possessable(a)
 cache=section(whale,u.MovieSceneGeometryCacheTrack)
 cache.set_editor_property('params',prop(cache.get_editor_property('params'),geometry_cache_asset=anim))
 coat=section(component(whale,gc),u.MovieSceneComponentMaterialTrack)
 waves=section(component(seq.add_possessable(sea),sea.get_component_by_class(u.InstancedStaticMeshComponent)),u.MovieSceneComponentMaterialTrack)
 dome=section(component(seq.add_possessable(sky),sky.get_component_by_class(u.StaticMeshComponent)),u.MovieSceneComponentMaterialTrack)
 camera=seq.add_possessable(cam)
 transform=section(camera,u.MovieScene3DTransformTrack).get_all_channels()
 ft=component(camera,cc).add_track(u.MovieSceneFloatTrack)
 ft.set_property_name_and_path('FieldOfView','FieldOfView')
 fs=ft.add_section()
 fs.set_range(81,384)
 fov=fs.get_all_channels()[0]
 for ch in transform[6:9]:ch.set_default(1.)
 track=json.loads((root/'frames/track.json').read_text())
 angles=json.loads((root/'cache/angles.json').read_text())
 for i,d in enumerate(track[81:],81):
  x,y,z=d['eye']
  pitch,yaw,roll=map(math.degrees,angles[i-81])
  lens=math.degrees(2*math.atan(16/9*math.tan(math.radians(d['fov'])/2)*(1. if under else 18/20.6)))
  vals=(-100*z,100*x,100*y,-roll,pitch,-yaw,lens)
  for ch,value in zip([*transform[:6],fov],vals):
   ch.add_key(u.FrameNumber(i),value,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
  parameter(coat,'Shot',i,i-81)
  if under:
   for s in [waves,dome]:parameter(s,'Shot',i,i-81)
  else:
   parameter(waves,'FrameIndex',i,round(81+(i-81)*52/62 if i<143 else 133+(i-143)*154/240))
   for s in [waves,dome]:parameter(s,'Wet',i,d['depth'])
  if i==255:
   cam.set_actor_location_and_rotation(V(*vals[:3]),u.Rotator(roll=-roll,pitch=pitch,yaw=-yaw),False,True)
   cc.set_field_of_view(lens)
 cut=seq.add_track(u.MovieSceneCameraCutTrack).add_section()
 cut.set_range(81,384)
 cut.set_camera_binding_id(seq.get_binding_id(camera))
 print('POD_KEYS',len(transform[0].get_keys()),len(fov.get_keys()))
 assert L.save_current_level()
 assert E.save_loaded_asset(seq,False)
 print('POD_SEQUENCE_READY')
try:build()
except Exception:traceback.print_exc()
finally:u.SystemLibrary.quit_editor()
