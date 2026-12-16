"""Fly the original Drift ocean into the dive's lens crossing, in both engines."""
import json,math
from pathlib import Path
def surface_track(root):
    track=json.loads((root/'shot/track.json').read_text())
    dive=json.loads((root/'out/submerge/track.json').read_text())
    cut=next(i for i,p in enumerate(dive) if p['depth']>0)
    assert cut==81, 'Recheck crest clearance for the new entry time'
    angle,heading,roll=dive[cut]['angles']
    target=[-math.degrees(heading),-math.degrees(angle),-math.degrees(roll),
            18/(16/9*math.tan(math.radians(dive[cut]['fov'])/2))]
    result=[]
    for i,(x,y,z,*rest) in enumerate(track[:cut]):
        t=max(0,(i-44)/(cut-44))
        mix=t*t*(3-2*t)
        h,down,bank,lens=[a+(b-a)*mix for a,b in zip(rest,target)]
        # The rising face meets the optical centre at z=-.37 m between 80 and 81.
        s=max(0,(i-59)/21)
        if s:z=.50-.012*(i-59)-.595*s*s
        result.append((x,y,z,h,down,bank,lens))
    return result
