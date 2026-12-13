"""Map every texel of the R6 body atlas (2048x1024) to (part, 3D point on the part's box)."""
import json, numpy as np
W,H=2048,1024
def build(avatar_json):
    a=json.load(open(avatar_json))
    part_id=np.full((H,W),-1,int); pos=np.zeros((H,W,3))
    names=['Torso','Left Arm','Right Arm','Left Leg','Right Leg']
    for pi,pn in enumerate(names):
        p=a['parts'][pn]; V=np.array(p['verts']); T=np.array(p['uvs'])
        P=np.c_[T[:,0]*W, T[:,1]*H]
        for f in p['faces']:
            (x0,y0),(x1,y1),(x2,y2)=P[f[0]],P[f[1]],P[f[2]]
            area=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(area)<1e-9: continue
            xa,xb=max(int(np.floor(min(x0,x1,x2))),0),min(int(np.ceil(max(x0,x1,x2))),W)
            ya,yb=max(int(np.floor(min(y0,y1,y2))),0),min(int(np.ceil(max(y0,y1,y2))),H)
            if xa>=xb or ya>=yb: continue
            gx,gy=np.meshgrid(np.arange(xa,xb)+.5,np.arange(ya,yb)+.5)
            w1=((gx-x0)*(y2-y0)-(x2-x0)*(gy-y0))/area; w2=((x1-x0)*(gy-y0)-(gx-x0)*(y1-y0))/area; w0=1-w1-w2
            m=(w0>=-1e-3)&(w1>=-1e-3)&(w2>=-1e-3)
            if not m.any(): continue
            yy,xx=np.nonzero(m)
            pt=w0[m,None]*V[f[0]]+w1[m,None]*V[f[1]]+w2[m,None]*V[f[2]]
            part_id[yy+ya,xx+xa]=pi; pos[yy+ya,xx+xa]=pt
    return part_id,pos
if __name__=='__main__':
    import sys
    pid,pos=build(sys.argv[1]); np.savez_compressed(sys.argv[2],pid=pid,pos=pos)
    for i in range(5):
        m=pid==i; print(i,m.sum(),pos[m].min(0).round(2),pos[m].max(0).round(2))
