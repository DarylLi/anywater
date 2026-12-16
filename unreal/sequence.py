"""Bind camera keys in a native sequence for the Drift map."""
import unreal as u, json,traceback
from pathlib import Path
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
try:
 assert U.get_editor_world().get_name()=='L_Drift'
 label='LS_Drift'
 assert not E.does_asset_exist(P+label)
 seq=u.AssetToolsHelpers.get_asset_tools().create_asset(label,P.rstrip('/'),u.LevelSequence,u.LevelSequenceFactoryNew())
 seq.set_display_rate(u.FrameRate(24,1));seq.set_playback_start(0);seq.set_playback_end(480)
 camera=next(a for a in A.get_all_level_actors() if a.get_actor_label()=='OS Breaker')
 binding=seq.add_possessable(camera)
 t=binding.add_track(u.MovieScene3DTransformTrack)
 section=t.add_section()
 section.set_range(0,480)
 channels=section.get_all_channels()
 keys=json.load(open(D+'../shot/track.json'))
 for i,(x,y,z,h,d,r,_,_,_) in enumerate(keys):
  for ch,v in zip(channels,(100*y,100*(x-11),100*z,r,-d,h)):
   ch.add_key(u.FrameNumber(i),v,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
 for ch in channels[6:9]:ch.set_default(1.)
 cut=seq.add_track(u.MovieSceneCameraCutTrack).add_section()
 cut.set_range(0,480)
 cut.set_camera_binding_id(seq.get_binding_id(binding))
 assert len(channels[0].get_keys())==480 and len(channels[5].get_keys())==480
 assert E.save_loaded_asset(seq,False)
 print('OS_KEYS',len(channels[0].get_keys()))
except:traceback.print_exc()
