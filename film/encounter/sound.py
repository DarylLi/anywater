"""Hydrophone calls lead the camera move. Use real surf, water and natural pitches."""
import sys,hashlib,urllib.request
from pathlib import Path
import subprocess as sp
import numpy as np
from scipy.signal import stft,istft
from scipy.ndimage import gaussian_filter,maximum_filter1d,uniform_filter1d
from scipy.io.wavfile import write
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from field_audio import rate,band,cut,out,mix_dive

def read(path):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(path),'-ar',str(rate),'-ac','2','-f','f32le','-']),'<f4').reshape(-1,2)

def track(orca=False):
 folder=out/("orca" if orca else "beluga")
 folder.mkdir(exist_ok=True)
 t=np.arange(16*rate)/rate
 def rise(a,b):
  q=np.clip((t-a)/(b-a),0,1)
  return (q*q*(3-2*q))[:,None]
 base=read(mix_dive())
 a=np.zeros((len(t),2))
 a[:len(base)]=base
 a*=1-.51*rise(4.05,4.87)-.22*rise(6.2,10.7)
 a+=band(cut('breakwater',t,-4.,2),44,225)*rise(4.06,5.3)*.57
 a+=band(cut('surge',t,3.56),48,775)*rise(7.1,10.6)*np.array([.69,.89])
 # Use the matching species only. Retain original pitch and call duration.
 if orca:
  records=[
   ('call.mp3','https://www.nps.gov/nps-audiovideo/legacy/mp3/nri/avElement/nri-KillerWhaleGLBA.mp3','7518c0f9cce7f05a20bf841074133e76f2b06eb71b30dbcb31e8db680a045152'),
   ('offshore.mp3','https://www.nps.gov/nps-audiovideo/audiovideo/76d2ae6f-616f-4ef1-91a8-d797cbf7cd36.mp3','3f9c513ffd22ccf9577208e1dbcba6365e0218465024ce048c123b404131eaae')]
 else:
  records=[('call.mp3','https://www.fisheries.noaa.gov/s3/dam-migration/beluga-vocalizations-2004-akr.mp3','6c633b2049b2df517b4859c9e32eae5273434b31884562513b471810d51a8eb1')]
 samples=[]
 for name,url,digest in records:
  callfile=folder/name
  if not callfile.exists():
   with urllib.request.urlopen(url,timeout=40) as stream:
    callfile.write_bytes(stream.read())
  if hashlib.sha256(callfile.read_bytes()).hexdigest()!=digest:
   raise ValueError('Recording changed. Check the call timing before mixing.')
  samples.append(read(callfile).mean(1))
 raw=np.concatenate(samples)
 f,sec,z=stft(raw,rate,nperseg=1536,noverlap=1248)
 amp=abs(z)
 floor=np.quantile(amp,.64,axis=1,keepdims=True)
 level=amp/(floor+1e-6)
 keep=gaussian_filter(np.clip((level-2.1)/4.4,0,1),(.77,1.2))
 _,call=istft(z*(.045+.955*keep),rate,nperseg=1536,noverlap=1248)
 call=band(call,480,4900)
 def phrase(start,end,at,peak,pan):
  offset=round((start-at)*rate)
  segment=call[round(start*rate):round(end*rate)]
  envelope=rise(at,at+.20)*(1-rise(at+end-start-.29,at+end-start))
  segment=call[np.clip(np.arange(len(t))+offset,0,len(call)-1)]*(peak/np.max(abs(segment)))
  phrase=segment[:,None]*envelope
  # Faint delayed arrivals, further damped than the direct call.
  wet=band(phrase,450,3350)
  return phrase*np.sqrt([1-pan,1+pan])+np.roll(wet,1930,axis=0)*[.20,.16]+np.roll(wet,4830,axis=0)*[.08,.14]
 if orca:
  shift=len(samples[0])/rate
  a+=phrase(3.93,7.85,4.50,.14,-.27)
  a+=phrase(shift+7.86,shift+10.6,9.1,.093,-.13)
  a+=phrase(shift+17.7,shift+20.9,12.5,.072,.3)
 else:
  a+=phrase(9.20,10.91,4.51,.171,-.33)
  a+=phrase(4.83,7.95,8.34,.107,-.08)
  a+=phrase(.02,2.30,12.84,.077,.34)
 a*=1-rise(15.07,16.)
 def save(name,m):
  peak=maximum_filter1d(np.max(abs(m),axis=1),size=2049)
  m=m*uniform_filter1d(np.minimum(1.,.78/np.maximum(peak,1e-8)),size=1001)[:,None]
  write(folder/name,rate,np.rint(m*32767).astype('<i2'))
 save('Encounter.wav',a)
 pre=band(cut('breakwater',t,4.1,2),55,11000)
 pre*=rise(0,.24)*(.22+.48*rise(1.6,6.4))*(1-rise(6.95,7.42))
 full=np.vstack((pre[:rate*7],a))
 full[rate*7:rate*8]+=pre[rate*7:rate*8]
 save('Release.wav',full)

if __name__=='__main__':track('--orca' in sys.argv)
