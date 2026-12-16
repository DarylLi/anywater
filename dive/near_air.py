"""A shared foreground pass for the dive. Coordinates in metres, time in seconds."""
import cv2 as cv
import numpy as np


def smooth(a, b, x):
    q = np.clip((x-a)/(b-a), 0., 1.)
    return q*q*(3.-2.*q)


class NearAir:
    def __init__(self, poses, w=1138, h=640):
        self.w, self.h = w, h
        self.eyes = np.array([p['eye'] for p in poses])
        self.axes = np.array([p['matrix'] for p in poses]).reshape(-1,4,4)[:,:3,:3]
        self.lens = h*.5/np.tan(np.radians([p['fov'] for p in poses])*.5)
        self.wet = np.array([p['depth'] for p in poses])
        rng = np.random.default_rng(5107)
        particles = []
        # Sample packets of entrained air along the path once. The camera then
        # moves independently of the rising bubbles, including during the tilt.
        for k in [85,88,91,94,98,103,109,118,126,134,147,159,173,187,201,217,234,252,267,282]:
            d = rng.uniform(.16,.43)
            side = rng.choice([-1,1])*rng.uniform(.16,.61)
            center = self.eyes[k] + np.array([side,rng.uniform(-.29,.14),-1])*d @ self.axes[k]
            for j in range(rng.integers(7,15)):
                size = rng.uniform(.0065,.010) if j==0 else .001+.0055*rng.random()**2
                pos = center + rng.normal(0, [.048,.072,.063])
                particles.append([*pos,k/24,size,rng.uniform(0,6.28),
                                  rng.uniform(-.045,.045),.115+21*size,rng.uniform(-.035,.035)])
        self.air = np.array(particles)

    def project(self, i):
        p = self.air
        t = i/24-p[:,3]
        a = p[:,5]+t*(10+200*p[:,4])
        pos = p[:,:3]+t[:,None]*p[:,6:9]
        pos[:,0] += .010*np.cos(a)
        pos[:,2] += .009*np.sin(a*.87)
        view = (pos-self.eyes[i]) @ self.axes[i].T
        z = -view[:,2]
        xy = view[:,:2]*[1,-1]*self.lens[i]/np.maximum(z[:,None],.04)
        # Invert the compositor's radial barrel warp at the bubble centre.
        r = xy/[self.w,self.h]
        scale = 1.
        for _ in range(4):
            scale = 1+.55*((r/scale)**2).sum(axis=1,keepdims=True)-.55*.36
        xy = xy/scale+[self.w/2,self.h/2]
        radius = self.lens[i]*p[:,4]/(np.maximum(z,.04)*scale[:,0])
        opacity = smooth(.068,.15,z)*(1-smooth(.48,.94,z))
        opacity *= smooth(-1.2,-.52,t)*(1-smooth(1.35,2.3,t))*smooth(-.09,-.25,pos[:,1])
        opacity *= smooth(.08,.62,self.wet[i])
        return xy, z, radius, opacity, a

    def frame(self, i):
        if self.wet[i] <= .08:
            return []
        xy, z, radius, opacity, angle = self.project(i)
        prev = self.project(i-1)[0]
        visible = (opacity>.02)&(radius>1)&(xy[:,0]>-90)&(xy[:,0]<self.w+90)&(xy[:,1]>-90)&(xy[:,1]<self.h+90)
        stamps = []
        for j in np.argsort(-z):
            if not visible[j]:
                continue
            x,y = xy[j]
            a = angle[j]
            r = radius[j]
            motion = np.clip(.115*(xy[j]-prev[j]), -12,12)
            blur = .45+max(0,1/z[j]-2.6)*.47
            pad = int(np.ceil(1.3*r+3*blur+max(abs(motion))))+1
            x0,y0 = max(0,int(x)-pad),max(0,int(y)-pad)
            x1,y1 = min(self.w,int(x)+pad+1),min(self.h,int(y)+pad+1)
            if x1<=x0 or y1<=y0:
                continue
            yy,xx = np.mgrid[y0:y1,x0:x1].astype('f')
            u,v = (xx-x)/r,(yy-y)/r
            # Oblate, slightly oscillating meniscus with two broken highlights.
            v = (v+.13*np.sin(a)*u)/(.83+.09*np.cos(a))
            phi = np.arctan2(v,u)
            rho = np.hypot(u,v)*(1+.045*np.sin(3*phi+a)+.024*np.sin(5*phi-a))
            edge = smooth(1.045,.93,rho)
            rim = np.exp(-((rho-.88)/.10)**2)
            glint = np.exp(-((rho-.77)/.13)**2)*np.maximum(0,-v-.37*u)**4
            caustic = np.exp(-((rho-.59)/.15)**2)*np.maximum(0,v+.16*u)**3
            flash = np.exp(-((u+.33)**2+(v+.58)**2)/.014)
            light = (.51*rim+4.9*glint+4.9*caustic+1.5*flash).clip(0,1.12)
            shade = .38+.47*rim-.27*v
            alpha = (.64+.35*smooth(.25,.69,rho))*edge*opacity[j]
            # Precompute a shared map. Each renderer supplies its own background.
            mx = (x-u*r*(1.8+.8*rho)).astype('f')
            my = (y-v*r*(1.8+.8*rho)).astype('f')
            stamps.append((np.s_[y0:y1,x0:x1],mx,my,shade[...,None],
                           light[...,None]*np.array([247,239,218],'f'),alpha[...,None],blur,motion))
        return stamps


def composite(image, stamps):
    if not stamps:
        return image
    rgb = image.astype('f',copy=True)
    for roi,mx,my,shade,light,alpha,blur,motion in stamps:
        # Blur only the premultiplied change, leaving distant water in focus.
        back = cv.remap(rgb,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        change = ((back*shade+light-rgb[roi])*alpha).astype('f')
        change = cv.GaussianBlur(change,(0,0),blur,borderType=cv.BORDER_CONSTANT)
        length = np.linalg.norm(motion)
        if length>1.5:
            count = min(20,int(length*1.1)+2)
            h,w = change.shape[:2]
            change = sum(cv.warpAffine(change,np.float32([[1,0,dx],[0,1,dy]]),(w,h))
                         for dx,dy in np.linspace(-motion*.5,motion*.5,count))/count
        rgb[roi] += change
    return np.clip(rgb,0,255).astype('uint8')
