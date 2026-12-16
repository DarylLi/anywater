"""Render the stereo dive from the Three.js capture and camera depth log."""
from pathlib import Path
import subprocess as sp
from field_audio import mix_dive, check_audio

out = Path(__file__).resolve().parents[1] / 'out'
frames = out / 'dive'
assert all((frames/f'{i:04}.jpg').exists() for i in range(288))
sound = mix_dive()
path = out/'Any-Water-Dive.mp4'
sp.run(['ffmpeg', '-v','error','-y','-framerate','24','-i',str(frames/'%04d.jpg'),
        '-i',str(sound),'-c:v','libx264','-crf','16','-preset','fast',
        '-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k',
        '-metadata','title=Any Water | Below the surface','-movflags','+faststart',str(path)],check=True)
check_audio(path,sound)
