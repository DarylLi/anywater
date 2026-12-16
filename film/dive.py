"""Render the stereo dive from the Three.js capture and camera depth log."""
from pathlib import Path
import json
import subprocess as sp
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt

out = Path(__file__).resolve().parents[1] / 'out'
frames = out / 'dive'
track = np.array(json.loads((frames/'depths.json').read_text()))
assert track.shape == (288, 2) and np.array_equal(track[:, 0], np.arange(288))
assert all((frames/f'{i:04}.jpg').exists() for i in range(288))
rng = np.random.default_rng(413)
rate = 48000
t = np.arange(rate*12)/rate
depth = np.interp(t*24, track[:, 0], track[:, 1])
entry = t[np.flatnonzero(depth > 0)[0]]
age = t-entry
wet = np.clip((age+.075)/.15, 0, 1)
wet = wet*wet*(3-2*wet)

def roar(lo, hi, gain):
    band = butter(3, [lo, hi], fs=rate, output='sos', btype='bandpass')
    filtered = sosfilt(band, rng.standard_normal((len(t), 3)), axis=0)
    filtered /= filtered.std()
    return (.75*filtered[:, :1]+.55*filtered[:, 1:])*gain[:, None]

# Low rumble carries through the surface while the spray loses its treble.
wave = .68 + .25*np.cos(3.7*t+.8) + .12*np.sin(8*t)
impact = np.exp(-np.square((age+.02)/.21))
mix = roar(33, 109, .047+.052*impact+.015*np.sin(2.1*t))
mix += roar(150, 680, .044*wave*(1-wet)+.016*wet+.04*impact)
mix += roar(870, 7200, (.03*wave+.045*impact)*(1-wet))
mix += roar(75, 372, wet*(.017+.088*np.exp(-np.maximum(age,0)*2.8)))

# A cluster of short damped chirps separates into individual bubbles.
for i in range(490):
    start = int((entry+rng.exponential(.47))*rate)
    f = np.clip(rng.lognormal(6.9, .61), 235, 4600)
    seconds = np.arange(int(rate*.085))/rate
    amp = .024*rng.uniform(.35, 1.6)*np.exp(-(start/rate-entry)*.55)
    chirp = amp*np.sin(2*np.pi*f*seconds*(1+2.6*seconds))*np.exp(-seconds*(42+.048*f))
    pan = rng.uniform(-.9, .9)
    if start+len(chirp) < len(t):
        mix[start:start+len(chirp)] += chirp[:, None]*np.sqrt([1-pan, 1+pan])
mix *= (np.clip(t/.15, 0, 1)*np.clip((12-t)/.5, 0, 1))[:, None]
write(frames/'sound.wav', rate, np.int16(31100*np.tanh(mix*1.5)))

path = out/'Any-Water-Dive.mp4'
sp.run(['ffmpeg', '-v','error','-y','-framerate','24','-i',str(frames/'%04d.jpg'),
        '-i',str(frames/'sound.wav'),'-c:v','libx264','-crf','16','-preset','fast',
        '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k',
        '-metadata','title=Any Water | Below the surface','-movflags','+faststart',str(path)],check=True)
print(f'{path.name}  Entry {entry:.3f} s  Peak depth {depth.max():.2f} m')
