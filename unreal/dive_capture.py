"""Run only in a dedicated offscreen editor, which exits after capture."""
from pathlib import Path
import math,json,traceback,unreal as u
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
try:
 assert U.get_editor_world().get_name()=='L_Dive'
 base=folder.parent/'out/submerge'
 track=json.loads((base/'track.json').read_text())
 out=base/'ue'
 out.mkdir(exist_ok=True)
 def actor(label):return next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS '+label)
 cam=actor('Breaker')
 cc=cam.get_component_by_class(u.CameraComponent)
 sea=actor('Wind sea').get_component_by_class(u.InstancedStaticMeshComponent).create_dynamic_material_instance(0)
 sky=actor('Dawn').get_component_by_class(u.StaticMeshComponent).create_dynamic_material_instance(0)
 L.pilot_level_actor(cam)
 L.editor_set_game_view(True)
 cmd('r.SetNearClipPlane 3.6')
 cmd('r.HighResScreenshotDelay 4')
 cmd('r.MotionBlurQuality 0')
 def pose(i):
  data=track[i]
  x,y,z=data['eye']
  pitch,heading,roll=data['angles']
  cam.set_actor_location_and_rotation(V(-z*100,x*100,y*100),u.Rotator(pitch=math.degrees(pitch),yaw=-math.degrees(heading),roll=-math.degrees(roll)),False,True)
  cc.set_field_of_view(math.degrees(2*math.atan(16/9*math.tan(math.radians(data['fov'])/2))))
  sea.set_scalar_parameter_value('FrameIndex',float(i))
  for mat in (sky,sea):mat.set_scalar_parameter_value('Wet',data['depth'])
 def file(i):return out/f'{i:04d}.png'
 order=list(dict.fromkeys([28,132,200,262,80,81,*range(288)]))
 queue=[i for i in order if not file(i).exists()]
 pose(0)
 last=None
 hold=-155
 def tick(dt):
  global last,hold
  try:
   if last and not last.exists():return
   if not queue:
    print('DIVE_COMPLETE')
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()
    return
   if hold==0:pose(queue[0])
   hold+=1
   if hold==5:
    last=file(queue.pop(0))
    cmd('HighResShot 1536x864 filename='+last.as_posix())
    hold=0
  except:
   traceback.print_exc()
   u.unregister_slate_post_tick_callback(handle)
   u.SystemLibrary.quit_editor()
 handle=u.register_slate_post_tick_callback(tick)
except:
 traceback.print_exc()
 u.SystemLibrary.quit_editor()
