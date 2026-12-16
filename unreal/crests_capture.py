"""Run only in a dedicated offscreen editor, which exits after capture."""
from pathlib import Path
import math,json,traceback,unreal as u
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
try:
 assert U.get_editor_world().get_name()=='L_Drift'
 base=folder.parent/'out/submerge'
 exec((folder.parent/'dive/crests.py').read_text(encoding='utf-8-sig'))
 track=surface_track(folder.parent)
 out=base/'crest/ue16'
 out.mkdir(parents=True,exist_ok=True)
 def actor(label):return next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS '+label)
 cam=actor('Breaker')
 cc=cam.get_component_by_class(u.CameraComponent)
 cc.set_aspect_ratio(16/9)
 cc.set_constraint_aspect_ratio(True)
 def drift_material(label,expected):
  a=actor(label)
  c=a.get_component_by_class(u.InstancedStaticMeshComponent)
  if not c or not c.get_instance_count() or c.get_material(0).get_name()!=expected:
   raise RuntimeError('Missing Drift component or material '+expected)
  return c.create_dynamic_material_instance(0)
 sea=drift_material('Wind sea','M_CrossingSea')
 sky=actor('Dawn').get_component_by_class(u.StaticMeshComponent).create_dynamic_material_instance(0)
 spray=drift_material('Spindrift','M_CrossingSpray')
 for m in (sea,sky,spray):m.set_scalar_parameter_value('Rate',0.)
 L.pilot_level_actor(cam)
 L.editor_set_game_view(True)
 cmd('r.SetNearClipPlane 1.5')
 cmd('r.HighResScreenshotDelay 4')
 cmd('r.MotionBlurQuality 0')
 def pose(i):
  x,y,z,h,down,bank,lens=track[i]
  cam.set_actor_location_and_rotation(V(y*100,(x-11)*100,z*100),u.Rotator(pitch=-down,yaw=h,roll=bank),False,True)
  cc.set_field_of_view(math.degrees(2*math.atan(18/lens)))
  spray.set_scalar_parameter_value('ViewScale',36/lens)
  for m in (sea,sky,spray):m.set_scalar_parameter_value('PhaseSeconds',i/24.)
 def file(i):return out/f'{i:04d}.png'
 order=list(dict.fromkeys([0,24,53,70,77,80,*range(len(track))]))
 queue=[i for i in order if not file(i).exists()]
 pose(0)
 last=None
 hold=-155
 def tick(dt):
  global last,hold
  try:
   if last and not last.exists():return
   if not queue:
    print('CRESTS_COMPLETE')
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()
    return
   if hold==0:pose(queue[0])
   hold+=1
   if hold==5:
    last=file(queue.pop(0))
    cmd('HighResShot 2304x1296 filename='+last.as_posix())
    hold=0
  except:
   traceback.print_exc()
   u.unregister_slate_post_tick_callback(handle)
   u.SystemLibrary.quit_editor()
 handle=u.register_slate_post_tick_callback(tick)
except:
 traceback.print_exc()
 u.SystemLibrary.quit_editor()
