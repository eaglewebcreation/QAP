"""Color grade only: every pixel keeps its place. Black point, curve, white balance and vibrance, no cropping or retouching.
Reads images/mountain-home-drive.jpg (kept as is), First pass. The hero now uses grade_hero_range.py, which builds on this one; run that instead."""
import os
import numpy as np
from PIL import Image
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def enc(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]])
M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.0724776,-.8086757660+.0]])
M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]])
def curve(x,pts):
    """monotone cubic through control points"""
    X,Y=map(np.array,zip(*pts)); h=np.diff(X); d=np.diff(Y)/h
    m=np.concatenate([[d[0]],[0 if a*b<=0 else 2*a*b/(a+b) for a,b in zip(d[:-1],d[1:])],[d[-1]]])
    i=np.clip(np.searchsorted(X,x)-1,0,len(h)-1); t=(x-X[i])/h[i]
    return (2*t**3-3*t**2+1)*Y[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*Y[i+1]+(t**3-t**2)*h[i]*m[i+1]
def grade(img,pts,wb=(1.03,1.0,.955),vib=.30,sat=.06,deblue=0.45,skyd=.075):
    a=np.asarray(img.convert('RGB')).astype(np.float64)/255
    l=lin(a)*np.array(wb)
    lab=np.cbrt(np.maximum(l@M1.T,0))@M2.T
    L=lab[...,0]; ab=lab[...,1:]
    # clouds keep their own white: no warming in the lightest tones
    ab0=(np.cbrt(lin(a)@M1.T)@M2.T)[...,1:]; hi=np.clip((L-.78)/.10,0,1)[...,None]; ab=ab*(1-hi)+ab0*hi; C=np.hypot(ab[...,0],ab[...,1])
    L2=curve(np.clip(L,0,1),pts)
    # vibrance: muted colors gain most, already strong ones barely move; near-neutrals stay neutral
    boost=1+sat+vib*np.exp(-(C/.11)**2)*np.clip(C/.02,0,1)
    k=boost*np.clip(L2/np.maximum(L,1e-4),.8,1.12)
    # blue haze: ease the blue-violet cast in darker, muted tones (asphalt, far mountains); the sky is brighter and untouched
    blue=np.clip(-ab[...,1]/.02,0,1)*np.clip((.70-L)/.12,0,1)
    k=k*(1-blue*deblue)
    # very light tones (clouds) keep their color as it was
    k=1+(k-1)*np.clip((.90-L)/.12,0,1)
    # sky blue: a touch deeper and richer, fading out smoothly toward the clouds
    sky=np.clip((C-.035)/.06,0,1)*np.clip(-ab[...,1]/np.maximum(C,1e-6),0,1)*np.clip((L-.66)/.08,0,1); sky=sky*sky*(3-2*sky)
    L2=L2-skyd*sky; k=k*(1-.10*sky)
    lab2=np.dstack([L2,ab*k[...,None]])
    # violet cast in the far mountains leans back to a natural slate
    vi=np.clip(lab2[...,1]/.02,0,1)*blue; lab2[...,1]-=vi*lab2[...,1]*.6
    rgb=enc((lab2@np.linalg.inv(M2).T)**3@np.linalg.inv(M1).T)
    rng=np.random.default_rng(1); return Image.fromarray(np.clip(rgb*255+rng.uniform(-.5,.5,rgb.shape[:2])[...,None]*.6+.5,0,255).astype(np.uint8))
HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == '__main__':
    im = Image.open(os.path.join(HERE, 'images', 'mountain-home-drive.jpg'))
    out = grade(im, pts=[(0,0),(.20,.155),(.37,.30),(.54,.485),(.62,.60),(.70,.735),(.80,.865),(.90,.935),(1,1)],vib=.42,sat=.12,wb=(1.03,1,.955),deblue=.45)
    out.save(os.path.join(HERE, 'images', 'mountain-home-drive-hero.jpg'), quality=95, subsampling=0, optimize=True)
