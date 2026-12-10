import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import cap_mesh as C, head_lib as H, glasses_mesh as G, render_head as R
from scipy.spatial import cKDTree
pos,idx,cols,si,sw=C.build(True)
prim=H.load(); allp=[]
for i in (0,1,2,3,4,5):
    p,ix=prim(i); allp.append(H.dense(p,ix,1.84,2.2))
P=np.concatenate(allp)
# 1) dome fit: every head point above the lower edge must be inside the inner shell by >= margin
worst=9; bad=0
for q in P[::7]:
    dx=q[0]; 
    # find azimuth around the level centre
    r,c=C.rad(0,q[1],0)
    a=math.atan2(q[0]-c[0],-(q[2]-c[1]))%(2*math.pi)
    if q[1]>C.yb(a)+0.001 and q[1]<C.field()['ys'][-1]:
        rin,c=C.rad(a,q[1],C.CLR_IN); d=math.hypot(q[0]-c[0],q[2]-c[1]); gap=rin-d
        worst=min(worst,gap); bad+=gap<0.0008
print('dome: worst gap hair->inner shell %.2f mm, points under 0.8mm: %d'%(worst*1000,bad))
# 2) nothing of the head may touch the visor / any cap vertex (distance to head cloud, excluding the dome interior handled above)
t=cKDTree(P); d,_=t.query(pos)
print('min cap-vertex <-> head distance: %.2f mm'%(d.min()*1000))
# 3) glasses clearance for all styles
names=list(G.STYLES.keys())
for nm in names:
    G.use(nm); gp,gi,gc,gs,gw,tag,fit=G.build(False)
    tt=cKDTree(pos); dd,_=tt.query(gp); print('%-14s glasses <-> cap min distance %.2f mm'%(nm,dd.min()*1000))
print('cap extent x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(pos[:,0].min(),pos[:,0].max(),pos[:,1].min(),pos[:,1].max(),pos[:,2].min(),pos[:,2].max()))
# 4) head pitch: the visor must never touch the neck / shoulders / chest (skin + jacket) for +-0.9 rad of head nod
bp=[]
for i in (0,6):
    p,ix=prim(i); bp.append(p[(p[:,1]<1.85)&(p[:,1]>1.45)])
bt=cKDTree(np.concatenate(bp)); piv=np.array([0,1.76,-0.02]); worst=9
for ang in np.linspace(-0.9,0.9,19):
    c,s_=math.cos(ang),math.sin(ang); q=pos.astype(float)-piv
    q=np.stack([q[:,0],q[:,1]*c-q[:,2]*s_,q[:,1]*s_+q[:,2]*c],1)+piv
    worst=min(worst,bt.query(q)[0].min())
print('head nod +-0.9 rad: min cap <-> body distance %.1f mm'%(worst*1000))
