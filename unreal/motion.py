import os
os.makedirs(D+'../out/final_frames',exist_ok=True)
seaComp=next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS Wind sea').get_component_by_class(u.InstancedStaticMeshComponent)
mistComp=next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS Spindrift').get_component_by_class(u.InstancedStaticMeshComponent)
cam=next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS Breaker')
L.pilot_level_actor(cam);L.editor_set_game_view(True)
skyComp=next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS Dawn').get_component_by_class(u.StaticMeshComponent)
cc=cam.get_component_by_class(u.CameraComponent)
pair=[skyComp.create_dynamic_material_instance(0),seaComp.create_dynamic_material_instance(0),mistComp.create_dynamic_material_instance(0)]
for mi in pair:mi.set_scalar_parameter_value('Rate',0.)
import json,math
keys=json.load(open(D+'../shot/track.json'))
def pose(t):
 x,y,z,heading,down,bank,lens,focus,stop=keys[min(479,max(0,round(t*24)))]
 cam.set_actor_location_and_rotation(V(y*100,(x-11)*100,z*100),u.Rotator(pitch=-down,yaw=heading,roll=bank),False,True)
 cc.set_field_of_view(math.degrees(2*math.atan(18/lens)))
 pair[2].set_scalar_parameter_value('ViewScale',36/lens)
 for mi in pair:mi.set_scalar_parameter_value('PhaseSeconds',t)
def stopmovie():
 u.unregister_slate_post_tick_callback(moviehandle)
 print('OS_MOVIE_FINISHED')
 u.SystemLibrary.quit_editor()
def renderframe(dt):
 global j,hold
 try:
  if j>=last:
   if os.path.isfile(D+'../out/final_frames/%04d.png'%(last-1)):stopmovie()
   return
  if j>first and not os.path.isfile(D+'../out/final_frames/%04d.png'%(j-1)):return
  if hold==0:pose(start+j/24.)
  hold+=1
  if hold==5:
   cmd('HighResShot 2048x858 filename='+D+'../out/final_frames/%04d.png'%j)
   j+=1
   hold=0
 except:
  traceback.print_exc()
  stopmovie()
def movie(begin,end,offset):
 global j,hold,first,last,start,moviehandle
 first=j=begin
 last=end
 start=offset
 hold=0
 cmd('r.HighResScreenshotDelay 5')
 moviehandle=u.register_slate_post_tick_callback(renderframe)
