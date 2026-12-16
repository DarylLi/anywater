"""Create a stereo surf recording from the camera-relative wave field, without samples."""
from pathlib import Path
import json,numpy as np
from scipy.signal import butter,sosfilt,find_peaks
from scipy.ndimage import gaussian_filter1d as smooth
from scipy.io.wavfile import write
out=Path(__file__).resolve().parents[1]/'out'
rng=np.random.default_rng(9181)
sr=48000
N=sr*20
t=np.arange(N)/sr
near,hiss,pan,forward=np.load(out/'surf_events.npy').T
height=np.asarray(json.loads((Path(__file__).with_name('track.json')).read_text()))[:,2]
def sample(a):return np.interp(t*24,np.arange(len(a)),a)
def norm(x):return x/(x.std()+1e-9)
def shape(x,lo,hi,n=2):
 return sosfilt(butter(n,[lo,hi],btype='bandpass',fs=sr,output='sos'),x)
def band(lo,hi):return norm(shape(rng.normal(size=N),lo,hi))
def vary(rate):
 a=rng.normal(size=int(20*rate)+4)
 return np.clip(1+np.interp(t*rate,np.arange(len(a)),a)*.18,.45,1.7)
def panlaw(x):return np.sqrt(np.column_stack([1-x,1+x]))
def layer(lo,hi,gain,middle=.6,position=0):
 mono=band(lo,hi)
 pair=middle*mono[:,None]+np.sqrt(1-middle**2)*np.column_stack([band(lo,hi),band(lo,hi)])
 return pair*gain[:,None]*panlaw(np.broadcast_to(position,(N,)))
approach=sample(np.clip(2/height,.28,1.25))
pressure=sample(smooth(np.clip((near+.87)/2.52,0,1),5))
air=sample(smooth(np.clip(height/5,0,1),7))
surge=sample(smooth(np.sqrt(np.clip(hiss/530,0,1.4)),3.2))
direction=sample(smooth(np.clip(pan/4,-.65,.65),4))
wind=vary(1.17)*vary(.48)*(.74+.38*air)
side=.24*np.sin(.75*t+.83)+.11*np.sin(2.27*t)
# Slow field behind the close breakers.
sea=layer(31,76,.112*(.83+.44*pressure)*vary(.65),.93)
sea+=layer(65,235,.116*(.9+.38*pressure)*vary(1.1),.58,side*.38)
sea+=layer(160,540,.082*wind,.29,side)
sea+=layer(380,1450,.069*wind*vary(1.79),.24,-side)
sea+=layer(1150,3800,.036*wind,.16,side)
sea+=layer(3000,9200,.014*wind,.08,-side)
# Crests passing within a few metres of the lens.
body=approach*(.11+1.27*surge+.27*pressure)
sea+=layer(52,165,.16*body,.83,direction*.63)
sea+=layer(184,660,.141*body*vary(4),.61,direction)
sea+=layer(565,2180,.115*body*vary(9),.49,direction)
sea+=layer(1770,5260,.092*body*vary(17),.26,direction)
sea+=layer(5200,12900,.044*body*vary(25),.10,direction)
# Fractionally staggered, asymmetric attack and wash. No repeating audio clips.
def packet(x,attack,release):
 return np.exp(np.minimum(x,0)/attack-np.maximum(x,0)/release)
peaks,_=find_peaks(smooth(hiss,2.8),distance=19,prominence=18)
print('breaker frames',peaks+1)
for p in list(peaks)+[0]:
 start=max(0,int(sr*(p/24-.65)))
 end=min(N,int(sr*(p/24+2.35)))
 dt=t[start:end]-p/24
 intensity=min(1.55,.19+np.sqrt(hiss[p]/360))*min(1.15,2.8/height[p])
 width=direction[int(p/24*sr)]
 gust=packet(dt,.063,.34)
 rush=packet(dt-.095,.114,.74)
 core=norm(shape(rng.normal(size=len(dt)),39,125))*gust
 pum=norm(shape(rng.normal(size=len(dt)),121,450))*packet(dt-.035,.076,.36)
 bright=norm(shape(rng.normal(size=len(dt)),590,4890))*rush
 sea[start:end]+=(intensity*panlaw(width+dt*.046)*(.18*core+.129*pum+.077*bright)[:,None])
# Minute, damped air pockets. Their volume follows the near spray.
bubbles=np.zeros_like(sea)
for _ in range(33000):
 j=rng.integers(0,N-480)
 amp=.012*rng.lognormal(0,.72)*(.11+1.6*body[j])
 if amp<.002:continue
 freq=np.exp(rng.uniform(np.log(670),np.log(7800)))
 decay=rng.uniform(2.,6.)/freq
 dt=t[:min(480,int(5*decay*sr))]
 env=np.exp(-dt/decay)*np.minimum(1,dt*freq*3)
 x=amp*env*np.sin(6.283185*freq*dt*(1+.067*dt/decay))
 pos=np.clip(rng.normal(direction[j],.48),-.97,.97)
 bubbles[j:j+len(x)]+=x[:,None]*np.sqrt([1-pos,1+pos])
sea+=bubbles*1.4
sea*=np.minimum(1,t/.16)[:,None]*np.minimum(1,(20-t)/.88)[:,None]
sea=np.tanh(.46*sea)
sea*=.82/np.abs(sea).max()
print('RMS dB',20*np.log10(np.std(sea)),'peak',abs(sea).max())
write(out/'Sound.wav',sr,np.int16(sea*32767))
