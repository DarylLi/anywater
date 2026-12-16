"""Mix the dive from CC0 sea recordings and the camera's measured crossing."""
from pathlib import Path
import json, sys
import subprocess as sp
import numpy as np
from scipy.io.wavfile import write
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, sosfilt

root = Path(__file__).resolve().parents[1]
clips = root/'film/recordings'
out = root/'out'
rate = 48000


def cut(name, t, source_start, channels=1):
    raw = sp.check_output(['ffmpeg','-v','error','-i',str(clips/(name+'.flac')),
                           '-ar',str(rate),'-ac',str(channels),'-f','f32le','-'])
    samples = np.frombuffer(raw,dtype='<f4').reshape(-1,channels)
    indices = np.rint((t+source_start)*rate).astype(int)
    result = np.zeros((len(t),channels))
    valid = (indices>=0)&(indices<len(samples))
    result[valid] = samples[indices[valid]]
    return result


def band(samples,low,high):
    filt = butter(2,[low,high],btype='bandpass',fs=rate,output='sos')
    return sosfilt(filt,samples,axis=0)


def mix_dive():
    frames = out/'dive'
    track = np.array(json.loads((frames/'depths.json').read_text()))
    assert track.shape==(288,2) and np.array_equal(track[:,0],np.arange(288))
    t = np.arange(rate*12)/rate
    depth = np.interp(t*24,track[:,0],track[:,1])
    entry = t[np.flatnonzero(depth>0)[0]]
    if not 80/24<entry<81/24:
        raise ValueError('Check the recorded wave onset against the new lens crossing')
    age = t-entry

    def fade(start,end):
        x = np.clip((age-start)/(end-start),0.,1.)
        return (x*x*(3-2*x))[:,None]

    # Keep the original stereo image in air. The low part of the breaker
    # carries through the waterline after the hiss has disappeared.
    sea = band(cut('breakwater',t,.06,2),38,17000)
    low = band(sea,40,440)
    mix = .86*((sea-low)*(1-fade(-.165,.065))+low*(1-fade(-.06,.59)))
    # Retain some width and bass from the distant surf as the camera sinks.
    deep = band(sea,36,155)
    mix += deep*fade(-.05,.53)*(.59-.21*fade(2.8,6.3))
    # Two different waves from the same underwater take. Preserve the natural
    # cadence and the little silences as the air separates from the crest.
    wash = band(cut('surge',age,1.32),46,8100)
    wash += (band(wash,65,2600)-wash)*fade(1.04,3.65)*.68
    mix += wash*fade(-.19,.025)*(1-fade(3.6,4.68))*np.array([2.33,1.89])
    swell = band(cut('surge',age,10.28),37,950)
    mix += swell*fade(-.36,.12)*np.array([1.32,1.56])
    # A second cluster passes as the camera tilts up.
    close = band(cut('bubbles',age,-4.69),160,4600)
    mix += close*fade(4.75,5.24)*(1-fade(8.,8.58))*np.array([1.96,3.07])
    mix *= fade(-entry,.08-entry)*(1-fade(11.47-entry,12-entry))
    path = frames/'ocean-field.wav'
    # Link the two channels and soften only the loudest transients.
    peak = maximum_filter1d(np.max(np.abs(mix),axis=1),size=2881)
    gain = uniform_filter1d(np.minimum(1.,.45/np.maximum(peak,1e-8)),size=1105)
    mix *= gain[:,None]
    mix *= .79/np.max(np.abs(mix))
    write(path,rate,np.round(32767*mix).astype('<i2'))
    print('Recorded sea mix',path,'crossing',round(entry,4),'s')
    return path


def check_audio(movie, wav):
    """Test air and underwater separately so the wave hit cannot hide a wrong tail."""
    def samples(file):
        pcm=sp.check_output(['ffmpeg','-v','error','-i',str(file),'-map','0:a:0',
                             '-ar',str(rate),'-ac','2','-f','f32le','-'])
        return np.frombuffer(pcm,dtype='<f4').reshape(-1,2)
    src,actual=samples(wav),samples(movie)
    if not (len(src)==rate*12 and len(src)<=len(actual)<len(src)+1024):
        raise ValueError('Unexpected audio length')
    scores=[]
    for lo,hi in [(0,3.3),(3.3,5),(5,12)]:
        span=slice(round(lo*rate),round(hi*rate))
        for ch in (0,1):
            scores.append(np.corrcoef(src[span,ch],actual[span,ch])[0,1])
    if not np.all(np.asarray(scores)>.975):
        raise ValueError('Soundtrack differs from the recorded sea mix')
    print(movie.name,'minimum channel correlation',round(min(scores),5))


def remux():
    wav=mix_dive()
    def video_hash(p):
        return sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0',
                                '-c:v','copy','-f','hash','-hash','sha256','-'])
    for version in ('Matched','Three'):
        source=out/f'Any-Water-Dive-{version}.mp4'
        dest=source.with_name(source.stem+'-Field.mp4')
        temp=dest.with_suffix('.candidate.mp4')
        sp.run(['ffmpeg','-v','error','-y','-i',str(source),'-i',str(wav),
                '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',
                '-b:a','256k','-movflags','+faststart',str(temp)],check=True)
        if video_hash(source)!=video_hash(temp):
            raise ValueError('Video stream changed')
        check_audio(temp,wav)
        temp.replace(dest)
        print(dest,'video stream unchanged')


if __name__=='__main__':
    remux() if '--remux' in sys.argv else mix_dive()
