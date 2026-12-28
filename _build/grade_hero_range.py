"""Second color grade for the home hero (Talon, Dec 28): sky, far range, slopes and foreground graded apart.
Color and light only, every pixel keeps its place. The foreground is the first grade (grade_hero.py), unchanged.
Reads images/mountain-home-drive.jpg (never changed), writes hero/mountain-grade-2.jpg.
The photo on the site, images/mountain-home-drive-hero.jpg, is that grade sharpened and enlarged in Higgsfield (Talon, Dec 28),
with the few small things the upscaler redrew put back from the grade. To swap in a bigger one, replace that file and rebuild.
Needs numpy, scipy and Pillow. Run: python3 _build/grade_hero_range.py"""
import os, re
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'grade_hero.py')).read()
G={'__file__':'x','__name__':'g'}; exec(src,G)
lin,enc,M1,M2,curve=G['lin'],G['enc'],G['M1'],G['M2'],G['curve']
R=os.path.join(HERE,'images','')
orig=Image.open(R+'mountain-home-drive.jpg').convert('RGB'); A0=np.asarray(orig).astype(np.float64)/255
H,W=A0.shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(float)
def tolab(l): return np.cbrt(np.maximum(l@M1.T,0))@M2.T
def tolin(b): return (b@np.linalg.inv(M2).T)**3@np.linalg.inv(M1).T
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
Y=A0@[.2126,.7152,.0722]
# ---- masks ----
S=nd.gaussian_filter(Y,1); ridge=np.zeros(W)
for x in range(W):
    d=(S[90:260,x]<.645); run=np.array([d[i:i+10].mean()>.85 for i in range(len(d)-10)]); ridge[x]=90+np.argmax(run)
ridge=nd.median_filter(ridge,15)
below=yy-ridge[None,:]
land=(below>=0).astype(float)                       # hard side of the ridge, used to keep filters from mixing sky and rock
landS=np.clip(nd.gaussian_filter(land,1.0),0,1)        # soft edge for blending
def mbox(a,m,r): return nd.uniform_filter(a*m,2*r+1,mode='nearest')/np.maximum(nd.uniform_filter(m,2*r+1,mode='nearest'),1e-6)
def gf(I,p,m,r,eps):
    """edge-aware smoothing that only sees pixels inside mask m"""
    mi=mbox(I,m,r); mp=mbox(p,m,r); cov=mbox(I*p,m,r)-mi*mp; var=mbox(I*I,m,r)-mi*mi
    a=cov/(var+eps); b=mp-a*mi
    return mbox(a,m,r)*I+mbox(b,m,r)
# far zone lower limit: above the house, around it, soft
poly=Image.new('L',(W,H),0); d=ImageDraw.Draw(poly)
d.polygon([(0,0),(W,0),(W,470),(1120,500),(870,440),(800,425),(775,372),(465,372),(430,430),(290,460),(0,500)],fill=255)
upper=nd.gaussian_filter(np.asarray(poly).astype(float)/255,14)
roof=Image.new('L',(W,H),0); d=ImageDraw.Draw(roof); d.polygon([(436,470),(436,412),(470,388),(505,376),(560,376),(752,388),(776,440),(830,480)],fill=255)
upper*=1-nd.gaussian_filter(np.asarray(roof).astype(float)/255,4)
upper*=landS
def grade2(p):
    base=np.asarray(G['grade'](orig,**p['base'])).astype(float)/255
    bl=tolab(lin(base))
    # ---- clean source for the far zone: smooth compression blocks, color more than light ----
    lab=tolab(lin(A0)); m=land
    L=lab[...,0]; Lc=gf(L,L,m,2,p['dn'])
    ab=np.dstack([gf(L,nd.gaussian_filter(lab[...,i],0),m,6,2e-4) for i in (1,2)])
    l=np.maximum(tolin(np.dstack([Lc,ab])),1e-5)
    # ---- haze: colored veil estimated from the darkest nearby tones, thinning with nearness ----
    A=np.array(p['air'])
    dark=np.where(m>0,(l/A).min(2),9); dark=nd.minimum_filter(dark,(25,41)); dark=np.minimum(dark,.6)
    veil=gf(L,nd.gaussian_filter(np.where(m>0,dark,0),18)/np.maximum(nd.gaussian_filter(m,18),1e-3),m,30,1e-3)
    dist=1-ss(200,470,yy)*.65
    t=np.clip(1-p['haze']*veil*dist,.25,1)[...,None]
    J=np.maximum((l-A*(1-t))/t,1e-5)
    q=tolab(J); Lq=q[...,0]; C=q[...,1:].copy()
    # ---- light: open the range back up, then large and medium scale contrast inside the land only ----
    far=1-ss(215,300,yy+18*np.sin(xx/160))           # far range -> mid slopes
    z=(m>0)&(yy<420)&(upper>.5)
    lo,hi=np.percentile(Lq[z],[.7,99.5])
    Ln=np.clip((Lq-lo)/(hi-lo),0,1.15)
    Lt=p['blk']+(p['wht']-p['blk'])*np.clip(Ln,0,1.15)**(p['gam']-p['lift']*far)
    B1=gf(Lt,Lt,m,55,p['e1']); B2=gf(Lt,Lt,m,11,8e-4)
    Lx=B1+(B2-B1)*p['big']+(Lt-B2)*p['small']+(L-Lc)*p['grain']
    Lx=np.where(m>0,Lx,Lt)
    # ---- color: warm sunlit rock, cool shadow ----
    w=ss(p['split']-.09,p['split']+.13,np.where(m>0,.6*(B1+(B2-B1)*p['big'])+.4*Lx,Lx)); 
    # leftover blue-violet from the haze is eased back so real rock color can show
    bluish=np.clip(-C[...,1]/.03,0,1); C[...,1]*=1-bluish*p['deblue']; viol=np.clip(C[...,0]/.015,0,1)*bluish; C[...,0]*=1-viol*.85
    C=C*p['chroma']
    wf=p['warm_far']*far+p['warm_mid']*(1-far)
    C[...,0]+=wf*w*(.34*far+.22*(1-far))-.0015*(1-far)*w; C[...,1]+=wf*w
    cf=p['cool']*(far*.9+.1)
    C[...,0]-=cf*(1-w)*.14; C[...,1]-=cf*(1-w)
    # pixels right on the skyline hold a little sky: keep them from turning into bright specks
    for k in (3,4):
        dn=np.vstack([Lx[k:],Lx[-k:]]); e=(below>=-1)&(below<k); Lx=np.where(e,np.minimum(Lx,dn+.015),Lx)
        for c in (0,1): C[...,c]=np.where(e,np.vstack([C[k:,:,c],C[-k:,:,c]]),C[...,c])
    # no single patch may shout: strong colors roll off gently
    cm=np.hypot(C[...,0],C[...,1]); lim=.062; roll=np.where(cm>lim,(lim+(cm-lim)*.35)/np.maximum(cm,1e-6),1); C*=roll[...,None]
    zone=np.dstack([Lx,C])
    # ---- sky ----
    sm=1-land; sL=bl[...,0]; sb=gf(sL,sL,sm,40,1e-3); sf=gf(sL,sL,sm,2,1.5e-5)
    skyL=sb+(sf-sb)*(1+(p['cloud']-1)*ss(.80,.90,sL)); blue=ss(.03,.10,np.hypot(bl[...,1],bl[...,2]))*ss(0,.02,-bl[...,2])
    near=np.exp(-np.clip(ridge[None,:]-yy,0,None)/5); far_sky=gf(sL,sL,(yy<ridge[None,:]-6).astype(float),14,1); skyL=skyL*(1-near)+np.minimum(skyL,far_sky+.004)*near
    skyL=skyL-p['skyd']*blue*(1-ss(0,170,yy)*.5); 
    sab=np.dstack([gf(sL,bl[...,i],sm,5,4e-4) for i in (1,2)])*(1+p['skyc']*blue)[...,None]
    sky=np.dstack([skyL,sab])
    u=upper[...,None]; s=(1-landS)[...,None]
    fl=tolin(bl)*(1-u-s*1).clip(0)+tolin(zone)*u+tolin(sky)*s
    out=enc(np.clip(fl,0,None))
    return out,dict(ridge=ridge,upper=upper,t=t)
def finish(out,amt=.35):
    b=nd.gaussian_filter(out@[.2126,.7152,.0722],.8); y=out@[.2126,.7152,.0722]; d=np.clip(y-b,-.03,.03)*amt
    o=out+d[...,None]; rng=np.random.default_rng(1)
    return Image.fromarray(np.clip(o*255+rng.uniform(-.5,.5,o.shape[:2])[...,None]*.7+.5,0,255).astype(np.uint8))
BASE=eval('dict('+re.search(r"grade\(im, (.*)\)\n",src).group(1)+')')
P0=dict(base=BASE,air=[.34,.49,.76],dn=6e-5,grain=.8,haze=.70,blk=.29,wht=.87,gam=.92,lift=.12,e1=.006,big=1.35,small=1.2,split=.54,deblue=.55,chroma=1.2,warm_far=.024,warm_mid=.020,cool=.010,cloud=1.25,skyd=.03,skyc=.08)
FINAL=dict(P0,haze=.74,deblue=.38,lift=.20,warm_far=.029,cool=.015,blk=.285,big=1.45,small=1.2,cloud=1.9,skyd=.045,warm_mid=.027)
if __name__=='__main__':
    out,_=grade2(FINAL)
    finish(out).save(os.path.join(HERE,'hero','mountain-grade-2.jpg'),quality=95,subsampling=0,optimize=True)
