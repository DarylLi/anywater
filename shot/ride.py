"""Driven passage with distributed buoyancy and damping. Metres and seconds."""
from pathlib import Path
import json,numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as gf
from scipy.spatial.transform import Rotation
dest=Path(__file__).resolve().parent
out=dest.parent/'out'
sea=np.load(out/'depth.npy',mmap_mode='r')
t=np.arange(len(sea))/24
dt=1/24
# Prescribed helm and low forward speed, a modest cross-current.
helm=18.0+4.6*np.sin(.363*t+.23)-2.4*np.cos(.237*t)+1.1*np.sin(.713*t)
theta=np.deg2rad(helm)
speed=.706+.09*np.sin(.54*t)
cx=8.4+np.cumsum(speed*np.sin(theta)-.084)*dt
cy=1.04+np.cumsum(speed*np.cos(theta))*dt
stations=np.linspace(-2.58,2.91,13)
beam=np.interp(stations,[-2.75,-1.7,.68,1.8,2.53,3.15],[.83,1.04,1,.88,.58,.19])
Y,A=np.meshgrid(stations,np.linspace(-1,1,7));X=A*beam
X,Y=X.ravel(),Y.ravel()
weights=(np.broadcast_to(beam,A.shape)*(1-.4*A*A)).ravel()
weights/=weights.sum()
Y-=np.dot(weights,Y);basis=np.array([np.ones_like(X),Y,-X]).T
heights=[];sounds=[]
for k,cloud in enumerate(sea):
    c,s=np.cos(theta[k]),np.sin(theta[k])
    x=cx[k]+c*X+s*Y;y=cy[k]-s*X+c*Y
    dx=cloud[:,:,0]-cx[k];dy=cloud[:,:,1]-cy[k]
    forward=dx*s+dy*c;across=dx*c-dy*s
    pts=cloud[(abs(dx)<5)&(abs(dy)<5)]
    d,j=cKDTree(pts[:,:2]).query(np.column_stack([x,y]),k=8)
    w=1/(d*d+.006)
    heights.append(np.sum(w*pts[j,2],axis=1)/w.sum(1))
    z=cloud[:,:,2];action=np.maximum(z-.45,0)**2*np.exp(-((forward-4.3)**2+across**2)/7)
    sounds.append([np.average(heights[-1],weights=weights),action.sum(),(action*across).sum()/(action.sum()+.1),np.max(z[(forward>2)&(forward<6)&(abs(across)<2)])])
h=gf(np.array(heights),1.15,axis=0)
draft=.36
# Generalised coordinates are waterline height, bow-up pitch, and starboard-down roll.
inertia=np.array([1.38,4.12,.66])
q=np.linalg.lstsq(basis,h[0],rcond=None)[0];v=np.zeros(3);ride=[]
for f in range(-80,len(t)):
    k=max(0,f);prev=h[max(0,k-1)]
    for j in range(8):
        surface=prev+(h[k]-prev)*((j+1)/8)
        immersion=(draft+surface-basis@q)/draft
        force=9.81*(np.clip(immersion,0,3.8)-1.)
        acc=(weights*force)@basis/inertia
        acc-=np.array([5.8,5.45,5.65])*v+np.array([.38,.49,.63])*v*abs(v)
        acc[2]-=3*q[2]
        v+=acc*dt/8;q+=v*dt/8
    if f>=0:ride.append(q.copy())
ride=np.array(ride)
# Reserve buoyancy as the flared topsides enter a steep crest.
from scipy.ndimage import maximum_filter1d
excess=(h-ride@basis.T)-(.41+.12*np.clip(Y-1,0,2))
reserve=gf(maximum_filter1d(np.maximum(0,np.percentile(excess,98,axis=1)),5),3.5)
ride[:,0]+=reserve*.89
lift,tilt,roll=ride.T
pitch=np.degrees(tilt);bank=np.degrees(roll)
pose=np.column_stack((cx,cy,lift,helm,pitch,bank))
rot=Rotation.from_euler('ZXY',np.column_stack((-theta,tilt,roll)))
eyes=rot.apply(np.array([.04,-1.42,1.48]))+pose[:,:3]
# The observer keeps the horizon partly level and turns their gaze with the helm.
headYaw=helm+2.45*np.sin(.39*t-.5)+.47*np.sin(1.05*t)
headDown=4.75-.54*gf(pitch,2.1)+.6*np.sin(.62*t)
headBank=.55*gf(bank,2.)+.32*np.sin(.58*t)
keys=np.column_stack([eyes,headYaw,headDown,headBank,np.full(len(t),29.),np.full(len(t),8.),np.full(len(t),6.3)])
for name,a in [('track',keys),('boat',pose)]:
 for folder in [out,dest]:(folder/(name+'.json')).write_text(json.dumps(a.tolist()))
np.save(out/'surf_events.npy',np.array(sounds))
print('hull quantiles',np.round(np.percentile(pose,[0,5,50,95,100],axis=0),2))
print('cam quantiles',np.round(np.percentile(keys[:,:6],[0,5,50,95,100],axis=0),2))
print('peak angle frames',pitch.argmin()+1,pitch.argmax()+1,bank.argmin()+1,bank.argmax()+1)
print('bow relative heights',np.percentile((basis@ride.T).T[:,Y>2]-h[:,Y>2],[0,1,10,50,90]))
print('camera min clearance',np.min(eyes[:,2]-h[:,(np.abs(Y+1.4)<.4)&(np.abs(X)<.25)].max(axis=1)))
