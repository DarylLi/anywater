"""Bundle an offline Three.js study with the same 35-wave table as UE."""
import json,math,random,sys
from pathlib import Path
here=Path(__file__).resolve().parent
three=Path(sys.argv[1]) if len(sys.argv)>1 else here.parent/'node_modules/three'
rng=random.Random(77);waves=[]
for i in range(35):
 length=61*.798**i if i<8 else 12*.909**(i-8)
 theta=math.radians(145+rng.uniform(-1,1)*(34 if i<8 else 63))
 waves.append([math.sin(theta),math.cos(theta),math.tau/length,.108-.006*i if i<8 else .061-.0009*(i-8)])
src=(here/'viewer.html').read_text(encoding='utf-8-sig')
bundle=(three/'build/three.cjs').read_text().replace('</script','<\\/script')
src=src.replace('/*THREE*/',bundle).replace('/*LICENSE*/',(three/'LICENSE').read_text()).replace('/*PROFILES*/',(here.parent/'profiles.json').read_text(encoding='utf-8-sig')).replace('/*WAVES*/',json.dumps(waves))
vendor=here/'vendor'
sea=(vendor/'sea.js').read_text().replace("import * as THREE from 'three';","").replace('export function createSea','function createSea')
fft=(here/'fft.js').read_text(encoding='utf-8-sig').replace('/*SEA_SOURCE*/',sea)
src=src.replace('/*FFT*/','/*'+(vendor/'ultra-water.txt').read_text()+'*/\n'+fft)
(here.parent/'index.html').write_text(src,encoding='utf-8',newline='\n')
