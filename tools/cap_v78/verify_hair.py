import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import hair_mesh as HM, cap_mesh as C, head_lib as H, render_head as RH, rp
from scipy.spatial import cKDTree
from PIL import Image
pos,idx,cols,si,sw=HM.build(True); prim=H.load()
# 1) scalp must be covered: every scalp skin point above the hairline is inside the hair shell by >= 0.8 mm
F=HM.field(); bad=0; worst=9
for q in F['P'][::5]:
    a=math.atan2(q[0]-HM.CX,-(q[2]-HM.CZ)); 
    if q[1]>HM.hairline(a)+0.003 and q[1]<F['ys'][-1]-0.004:
        r,c=HM.rad(a%(2*math.pi),q[1]); d=math.hypot(q[0]-c[0],q[2]-c[1]); worst=min(worst,r+0.0033-d); bad+=(r+0.0033-d)<0.0008
print('scalp covered: worst margin %.2f mm, under 0.8mm: %d'%(worst*1000,bad))
# 2) hair must sit inside the cap's inner shell (cap + hairstyle together)
w=9
for p in pos[::3]:
    a=math.atan2(p[0]-C.rad(0,p[1],0)[1][0],-(p[2]-C.rad(0,p[1],0)[1][1]))%(2*math.pi)
    if p[1]>C.yb(a)+0.001 and p[1]<C.field()['ys'][-1]:
        rin,c=C.rad(a,p[1],C.CLR_IN); w=min(w,rin-math.hypot(p[0]-c[0],p[2]-c[1]))
print('hair inside cap lining: worst gap %.2f mm'%(w*1000))
# 3) clearance to brows / lashes / eyes (prims 1,2,3,4) and ears
Pf=np.concatenate([H.dense(*prim(i),1.84,2.2) for i in (1,2,3,4)]); print('min hair <-> brows/lashes/eyes/mouth: %.1f mm'%(cKDTree(Pf).query(pos)[0].min()*1000))
print('extent x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(pos[:,0].min(),pos[:,0].max(),pos[:,1].min(),pos[:,1].max(),pos[:,2].min(),pos[:,2].max()))
# render: head without its own hair + hairstyle (+ cap)
COL=RH.COL; Pp=[];I=[];Cc=[];off=0
for i in (0,1,2,3,4):
    p,ix=prim(i); keep=(p[ix][:,:,1]>1.82).all(1)&(np.abs(p[ix][:,:,0])<0.13).all(1); Pp.append(p); I.append(ix[keep]+off); Cc.append(np.tile(COL[i],(len(p),1))); off+=len(p)
hp=np.concatenate(Pp);hi=np.concatenate(I);hc=np.concatenate(Cc)
def sheet(out,withcap):
    p=np.concatenate([hp,pos.astype(float)]);i=np.concatenate([hi,idx+len(hp)]);c=np.concatenate([hc,cols/255.0])
    if withcap:
        cp,ci,cc,_,_=C.build(False); i=np.concatenate([i,ci+len(p)]); p=np.concatenate([p,cp.astype(float)]); c=np.concatenate([c,cc/255.0])
    n=rp.normals(p,i); S=380; Wd=Image.new('RGB',(S*4,S))
    for k,(yaw,pit) in enumerate(((math.pi,0.0),(math.pi*0.75,0.1),(math.pi*0.5,0.0),(math.pi*0.12,0.15))):
        cv=rp.Canvas(S,S,ss=2); cv.draw(p,n,i,c,dict(yaw=yaw,pitch=pit,dist=4.0,center=(0.004,2.0,-0.07),scale=3.4*S*2)); Wd.paste(cv.save('/tmp/h.png'),(k*S,0))
    Wd.save(out)
sheet('/home/claude/hair_v1.png',False); sheet('/home/claude/hair_cap_v1.png',True)
