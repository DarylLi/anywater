"""Visual acceptance tests for the specific Drift-to-Dive edit, before and after encoding."""
from pathlib import Path
from functools import lru_cache
import sys
import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT/'verification/crests'
KEYS = (0,12,24,38,70)
LAYERS = ('ue','blender')


@lru_cache(None)
def reference(engine,i):
    gray = cv.imread(str(REF/f'{engine}-{i}.png'),cv.IMREAD_GRAYSCALE)
    if gray is None:
        raise RuntimeError(f'Missing fixed reference for {engine} frame {i}')
    return gray.astype('f')


def region(panel,i):
    if panel.shape != (640,1080,3):
        raise ValueError(f'Unexpected panel size {panel.shape}')
    gray = cv.cvtColor(panel,cv.COLOR_BGR2GRAY).astype('f')
    return gray[110:320,:600] if i==70 else gray[210:552]


def detail(a,scale=1.25):
    return a-cv.GaussianBlur(a,(0,0),scale)


def rms(a):
    return float(np.sqrt(np.mean(a*a)))


def corr(a,b):
    a,b = a-a.mean(),b-b.mean()
    return float(np.mean(a*b))/max(1e-6,rms(a)*rms(b))


def scores(ref, actual, i):
    if actual.shape != ref.shape:
        raise ValueError('Wrong water crop size')
    # Match low-frequency geometry separately from fine texture. Sharpening
    # a smooth replacement must never count as recreating the same breaker.
    def structure(a):
        return cv.GaussianBlur(a,(0,0),3)
    result = {'crest layout':corr(structure(ref),structure(actual))}
    if i==70:
        # Small bright spray flecks above the advancing left crest.
        def drops(a):
            return int((detail(a,1.1)[67:105,175:460] > 10).sum())
        result['spray'] = drops(actual)/max(1,drops(ref))
        return result
    for name,sl in [('distance',np.s_[56:135,:]),('foreground',np.s_[150:,:])]:
        a,b = ref[sl],actual[sl]
        result[name+' contrast'] = float(b.std()/max(a.std(),1))
        result[name+' detail'] = rms(detail(b))/max(1,rms(detail(a)))
    # Compare luminance at the same bright ridges relative to their own
    # neighbourhood. This excludes most of the broad warm sky reflection.
    a,b = ref[70:],actual[70:]
    peaks = detail(a,6)>np.percentile(detail(a,6),95)
    result['foam relief'] = float(detail(b,6)[peaks].mean()/max(1,detail(a,6)[peaks].mean()))
    return result


MINIMUM = {'crest layout':.91, 'spray':.50, 'distance contrast':.82,
           'foreground contrast':.82, 'foreground detail':.78,
           'distance detail':.78, 'foam relief':.75}


def check_alignment(frame,i):
    # Look for one panel reverting or slipping between the fixed reference
    # frames. Exclude titles and the intentional optical blur at water entry.
    if i >= 76:
        return []
    def thumbnail(panel):
        gray = cv.cvtColor(panel[145:588],cv.COLOR_BGR2GRAY)
        small = cv.resize(gray,(80,32),interpolation=cv.INTER_AREA)
        return cv.GaussianBlur(small.astype('f'),(5,5),1)
    ue=thumbnail(frame[:640])
    errors=[]
    for engine,y,floor in [('Blender',640,.58),('Three.js',1280,.94)]:
        score=corr(ue,thumbnail(frame[y:y+640]))
        if score<floor:
            errors.append(f'Unreal / {engine} surface mismatch frame {i}, correlation {score:.3f}')
    return errors


def check_panel(panel,engine,i):
    # The browser shares the Unreal surface math. Keep a single fixed
    # baseline for both so a new web render cannot approve its own changes.
    ref=reference('ue' if engine=='web' else engine,i)
    metrics=scores(ref,region(panel,i),i)
    errors=[]
    for name,score in metrics.items():
        if not np.isfinite(score) or score<MINIMUM[name]:
            errors.append(f'{engine} frame {i} {name} {score:.3f} < {MINIMUM[name]}')
    return errors


def check_frame(frame,i):
    if frame.shape != (1920,1080,3):
        raise ValueError('Expected a 1080 x 1920 stack')
    errors = []
    for j,engine in enumerate((*LAYERS,'web')):
        errors.extend(check_panel(frame[j*640:(j+1)*640],engine,i))
    return errors


def require_pass(errors):
    if errors:
        raise RuntimeError('Surface regression, review the render before release\n'+'\n'.join(errors))


def check_movie(path,solo=False):
    reader = cv.VideoCapture(str(path))
    errors = []
    try:
        for i in range(76):
            ok,frame = reader.read()
            if not ok:
                raise RuntimeError(f'Missing video frame {i} in {path}')
            if solo:
                if i in KEYS:
                    panel=cv.resize(frame,(1138,640),interpolation=cv.INTER_AREA)[:,29:-29]
                    errors.extend(check_panel(panel,'web',i))
                continue
            errors.extend(check_alignment(frame,i))
            if i in KEYS:
                errors.extend(check_frame(frame,i))
    finally:
        reader.release()
    require_pass(errors)
    print('Surface checks passed',path)


if __name__=='__main__':
    check_movie(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'out/Any-Water-Dive-Matched-Field.mp4')
