import unreal as u,traceback
from pathlib import Path
D=Path(__file__).resolve().parent.as_posix()+'/'
def use(name):
 path=D+name+'.py'
 exec(compile(open(path,encoding='utf-8-sig').read(),path,'exec'),globals())
try:
 use('control')
 assert U.get_editor_world().get_name()=='L_Drift'
 for a in A.get_all_level_actors():
  for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
   print('SQ_RELOAD',a.get_actor_label(),c.get_instance_count(),c.get_material(0).get_path_name())
 use('motion')
 assert not os.listdir(D+'../out/final_frames')
 pose(0)
 count=0
 def warmup(dt):
  global count
  count+=1
  if count==135:
   u.unregister_slate_post_tick_callback(warm)
   movie(0,480,0.)
 warm=u.register_slate_post_tick_callback(warmup)
except:
 traceback.print_exc()
 u.SystemLibrary.quit_editor()
