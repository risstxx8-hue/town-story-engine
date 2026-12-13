"""Make an R6 body atlas (2048x1024) from classic 585x559 shirt/pants templates, without Roblox's compositing meshes."""
import numpy as np
from PIL import Image
M=np.load(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'texmap.npz')); PID=M['pid']; POS=M['pos']
HALF={0:(1,1,.5),1:(.5,1,.5),2:(.5,1,.5),3:(.5,1,.5),4:(.5,1,.5)}
# panels: (x0,y0,w,h) for faces F(-z) B(+z) XP(+x) XN(-x) T(+y) D(-y)
TORSO=dict(F=(231,74,128,128),B=(427,74,128,128),XP=(165,74,64,128),XN=(361,74,64,128),T=(231,8,128,64),D=(231,204,128,64))
RIGHT=dict(F=(217,355,64,128),XP=(151,355,64,128),B=(85,355,64,128),XN=(19,355,64,128),T=(217,289,64,64),D=(217,485,64,64))
LEFT=dict(F=(308,355,64,128),XN=(374,355,64,128),B=(440,355,64,128),XP=(506,355,64,128),T=(308,289,64,64),D=(308,485,64,64))
PAN={0:TORSO,1:LEFT,2:RIGHT,3:LEFT,4:RIGHT}   # 1 Left Arm,2 Right Arm,3 Left Leg,4 Right Leg
def uv_lookup():
    H,W=PID.shape; tx=np.full((H,W),-1.); ty=np.full((H,W),-1.)
    for pi in range(5):
        m=PID==pi; p=POS[m]; hx,hy,hz=HALF[pi]
        x,y,z=p[:,0],p[:,1],p[:,2]
        r=np.stack([np.abs(x)/hx,np.abs(y)/hy,np.abs(z)/hz],1); ax=r.argmax(1)
        u=np.zeros(len(p)); v=np.zeros(len(p)); key=np.empty(len(p),object)
        sel=(ax==2)&(z<0); key[sel]='F'; u[sel]=(hx-x[sel])/(2*hx); v[sel]=(hy-y[sel])/(2*hy)
        sel=(ax==2)&(z>=0); key[sel]='B'; u[sel]=(x[sel]+hx)/(2*hx); v[sel]=(hy-y[sel])/(2*hy)
        sel=(ax==0)&(x>=0); key[sel]='XP'; u[sel]=(hz-z[sel])/(2*hz); v[sel]=(hy-y[sel])/(2*hy)
        sel=(ax==0)&(x<0); key[sel]='XN'; u[sel]=(z[sel]+hz)/(2*hz); v[sel]=(hy-y[sel])/(2*hy)
        sel=(ax==1)&(y>=0); key[sel]='T'; u[sel]=(hx-x[sel])/(2*hx); v[sel]=(hz-z[sel])/(2*hz)
        sel=(ax==1)&(y<0); key[sel]='D'; u[sel]=(hx-x[sel])/(2*hx); v[sel]=(z[sel]+hz)/(2*hz)
        X=np.zeros(len(p)); Y=np.zeros(len(p))
        for k,(x0,y0,w,h) in PAN[pi].items():
            s=key==k; X[s]=x0+np.clip(u[s],0,.999)*w; Y[s]=y0+np.clip(v[s],0,.999)*h
        tx[m]=X; ty[m]=Y
    return tx,ty
LEGS=(PID==3)|(PID==4)
TX,TY=uv_lookup()
def make(skin, shirt=None, pants=None, out=None):
    H,W=PID.shape; dst=np.zeros((H,W,4)); body=PID>=0
    skin=np.array([int(skin.lstrip('#')[i:i+2],16)/255 for i in (0,2,4)])
    dst[body,:3]=skin; dst[body,3]=1
    for tpl,mask in ((pants,(PID==0)|LEGS),(shirt,(PID==0)|(PID==1)|(PID==2))):
        if tpl is None: continue
        t=np.asarray(Image.open(tpl).convert('RGBA'),float)/255
        px=t[TY[mask].astype(int),TX[mask].astype(int)]
        a=px[:,3:4]; cur=dst[mask]; cur[:,:3]=px[:,:3]*a+cur[:,:3]*(1-a); dst[mask]=cur
    rgb=dst[:,:,:3]; filled=body.copy()
    for _ in range(8):
        acc=np.zeros_like(rgb); cnt=np.zeros(filled.shape)
        for d in ((0,1),(0,-1),(1,0),(-1,0)):
            sh=np.roll(filled,d,(0,1)); acc+=np.roll(rgb,d,(0,1))*sh[:,:,None]; cnt+=sh
        new=(~filled)&(cnt>0); rgb[new]=acc[new]/cnt[new][:,None]; filled|=new
    img=Image.fromarray((np.clip(np.dstack([rgb,np.ones(filled.shape)]),0,1)*255+.5).astype(np.uint8),'RGBA')
    if out: img.save(out)
    return img
