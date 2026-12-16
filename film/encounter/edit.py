"""A clean encounter shot and a wipe reel sharing a single continuous dive."""
from pathlib import Path
import json,sys,subprocess as sp,functools
import cv2 as cv,numpy as np
from PIL import Image,ImageFont,ImageDraw
here=Path(__file__).resolve().parent
base=here.parents[1]
out=base/'out'
lighting='--light' in sys.argv
orca=lighting or '--orca' in sys.argv
prefix='Orca-Light-' if lighting else 'Orca-Skin-' if orca else ''
states=out/'beluga'
sounddir=out/('orca' if orca else 'beluga')
src=out/('orca-light' if lighting else 'orca-skin') if orca else sounddir
sys.path.insert(0,str(base/'dive'))
from near_air import NearAir,composite,smooth
cv.setNumThreads(4)
W,H=1920,1080
poses=json.loads((src/'frames/track.json').read_text())
assert len(poses)==384 and all(p['depth']>0 for p in poses[81:])
air=NearAir(poses,W,H)
yy,xx=np.mgrid[:H,:W].astype('f')
r2=((xx+.5)/W-.5)**2+((yy+.5)/H-.5)**2
vignette=(1-.32*r2)[:,:,None]
del yy,xx

def read(path):
 im=cv.imread(str(path))
 if im is None:raise FileNotFoundError(path)
 if im.shape[:2]!=(H,W):im=cv.resize(im,(W,H),interpolation=cv.INTER_AREA)
 return im

def water(i,key):
 p=read(out/'submerge/crest'/key/f'{i:04}.png')
 entry=smooth(3.15,3.36,i/24)
 rgb=p*vignette
 if entry:
  rgb=cv.GaussianBlur(rgb,(0,0),entry*6.75+.01)
  rgb+=(np.array([162.,153.,111.],'f')-rgb)*(.59*entry)
 return np.clip(rgb,0,255).astype('uint8')

def whale(i):
 p=read(src/'frames'/f'{i:04}.jpg')
 stamps=air.frame(i)
 if not stamps:return p
 close=composite(p,stamps)
 return cv.addWeighted(close,1-.68*smooth(5.,7.,i/24),p,.68*smooth(5.,7.,i/24),0)

def fade(q):
 q=np.clip(q,0.,1.)
 return q*q*(3.-2.*q)

def overlay(im,art,x,y,amount=1):
 h,w=art.shape[:2]
 a=art[:,:,3:4].astype('f')*(amount/255)
 crop=im[y:y+h,x:x+w]
 crop[:]=np.clip(crop+(art[:,:,:3].astype('f')-crop)*a+.5,0,255).astype('uint8')

@functools.lru_cache(None)
def typeblock(name,k):
 im=Image.new('RGBA',(373,142))
 d=ImageDraw.Draw(im)
 fonts=Path('C:/Windows/Fonts')
 small=ImageFont.truetype(str(fonts/'segoeuib.ttf'),22)
 large=ImageFont.truetype(str(fonts/'BASKVILL.TTF'),77)
 d.text((6,0),f'0{k}   /   S E A   S T A T E',font=small,fill=(255,228,185,255))
 d.text((0,30),name,font=large,fill=(253,250,244,255))
 return np.asarray(im)[:,:,[2,1,0,3]]

logos=[cv.imread(str(here.parent/'reveal'/f'{n}.png'),-1) for n in ('unreal','blender','web')]
def imprint(p,art,right,amount):
 if amount<=0:return p
 x=W-89-art.shape[1] if right else 89
 y=H-81-art.shape[0]
 h,w=316,740
 a,b=np.mgrid[:h,:w]
 g=(.61*amount*np.exp(-((b-178)/441)**2-((a-179)/161)**2)*fade(a/114)*fade((w-b)/180))[:,:,None]
 target=p[-h:,-w:] if right else p[-h:,:w]
 target[:]=target*(1-(g[:,::-1] if right else g))
 overlay(p,art,x,y,amount)
 return p

def sweep(a,b,t,right):
 # Ease in, pause at a half frame, then finish in the same direction.
 x=int(round(W*(.5*fade(t/.46)+.5*fade((t-.54)/.46))))
 if right:x=W-x
 if right:a[:,x:]=b[:,x:]
 else:a[:,:x]=b[:,:x]
 if 2<x<W-2:
  xs=np.arange(max(0,x-18),min(W,x+19))
  a[:,xs]=a[:,xs]*(1-.28*np.exp(-np.abs(xs-x)*.24))[None,:,None]
  a[:,x-1:x+2]=[239,249,251]
 return a

@functools.lru_cache(None)
def title():
 im=Image.new('RGBA',(800,144))
 d=ImageDraw.Draw(im)
 font=ImageFont.truetype('C:/Windows/Fonts/BASKVILL.TTF',82)
 x=0
 for c in 'ANY WATER':
  d.text((x,0),c,font=font,fill=(253,248,242,255))
  x+=font.getlength(c)+15
 d.line([(5,105),(x-16,105)],fill=(221,196,154,201),width=2)
 return np.asarray(im)[:,:,[2,1,0,3]]

def reel(f,clean):
 def plate(j,alpha=1.):
  if j<3:
   name=['Harbor','Windsea','Squall'][j]
   p=read(states/name/f'{f:04}.jpg')
   p=np.clip((p.astype('f')-10.)*np.array([1.11,1.045,.956],'f')*vignette,0,255).astype('uint8')
   art=typeblock(name,j+1)
   alpha*=fade((f-5)/10)
  else:
   p=clean.copy() if j==5 else water(f-168,['ue16','blender'][j-3])
   art=logos[j-3]
   alpha*=1-fade((f-253)/22)
  return imprint(p,art,not j%2,alpha)
 transitions=[(41,71),(97,127),(168,194),(195,215),(218,240)]
 for j,(start,end) in enumerate(transitions):
  if f<start:return plate(j)
  if f<=end:
   k=(f-start)/(end-start)
   return sweep(plate(j,1-fade((k-.53)/.17)),plate(j+1,fade((k-.30)/.17)),k,bool(j%2))
 if f<275:return plate(5)
 if f>=492:
  final=clean.copy()
  overlay(final,title(),98,862,fade((f-492)/24)*fade((551-f)/13))
  return final
 return clean

def pair(f):
 i=f-168
 clean=None if i<0 else (water(i,'web') if i<81 else whale(i))
 if i>=370:clean=cv.convertScaleAbs(clean,alpha=1-fade((i-370)/14))
 return reel(f,clean),clean

def encoder(name,output=None):
 return sp.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','bgr24','-s','1920x1080','-framerate','24','-i','-','-i',str(sounddir/(name+'.wav')),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','9','-preset','fast','-crf','15','-c:a','aac','-b:a','256k','-movflags','+faststart',str(output or out/f'Any-Water-{prefix}{name}.mp4')],stdin=sp.PIPE)

if __name__=='__main__':
 if '--proof' in sys.argv:
  ids=[22,56,82,112,148,181,205,229,261,335,417,511]
  plates=[cv.resize(pair(f)[0],(414,233),interpolation=cv.INTER_AREA) for f in ids]
  cv.imwrite(str(src/'proof.jpg'),np.vstack([np.hstack(plates[j:j+3]) for j in range(0,12,3)]),[cv.IMWRITE_JPEG_QUALITY,96])
 else:
  with encoder('Encounter') as clean,encoder('Release') as release:
   for f in range(552):
    first,second=pair(f)
    release.stdin.write(first.tobytes())
    if second is not None:clean.stdin.write(second.tobytes())
    if f%96==0:print(f,flush=True)
  assert clean.returncode==release.returncode==0
