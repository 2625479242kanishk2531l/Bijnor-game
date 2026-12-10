import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import caps_v80 as K, head_lib as H, glasses_mesh as G, hair_mesh as HM
from scipy.spatial import cKDTree
prim=H.load(); allp=[]
for i in (0,1,2,3,4,5):
    p,ix=prim(i); allp.append(H.dense(p,ix,1.84,2.25))
P=np.concatenate(allp); P=P[::3]; tP=cKDTree(H.dense(*prim(0),1.84,2.25)); tAll=cKDTree(np.concatenate(allp))
hp=HM.build(False)[0].astype(float)
def inner_tris(inn):
    R=len(inn); V=np.array([[p for p in row] for row in inn]); N=V.shape[1]; T=[]
    for i in range(R-1):
        for k in range(N):
            k2=(k+1)%N; T.append((V[i][k],V[i][k2],V[i+1][k2])); T.append((V[i][k],V[i+1][k2],V[i+1][k]))
    return np.array(T)
def crossings(T,Q):
    cnt=np.zeros(len(Q),int); order=np.argsort(Q[:,0]); xs=Q[order,0]
    for a,b,c in T:
        x0,x1=min(a[0],b[0],c[0]),max(a[0],b[0],c[0]); lo,hi=np.searchsorted(xs,x0),np.searchsorted(xs,x1)
        if hi<=lo: continue
        ids=order[lo:hi]; q=Q[ids]; z0,z1=min(a[2],b[2],c[2]),max(a[2],b[2],c[2]); m=(q[:,2]>=z0)&(q[:,2]<=z1)
        if not m.any(): continue
        ids=ids[m]; q=Q[ids]; d=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(d)<1e-14: continue
        l0=((b[2]-c[2])*(q[:,0]-c[0])+(c[0]-b[0])*(q[:,2]-c[2]))/d; l1=((c[2]-a[2])*(q[:,0]-c[0])+(a[0]-c[0])*(q[:,2]-c[2]))/d; l2=1-l0-l1
        ins=(l0>=0)&(l1>=0)&(l2>=0); y=l0*a[1]+l1*b[1]+l2*c[1]; hit=ins&(y>q[:,1]); cnt[ids[hit]]+=1
    return cnt
ok=True
for name in K.STYLES:
    st=K.STYLES[name]; pos,idx,cols,si,sw=K.build(name); inn,us=K.build.last_inner; pos=pos.astype(float)
    T=inner_tris(inn)
    # points above the lower edge
    F=K.field(); sel=[]
    for q in P:
        c0=K.rad(0,q[1],0)[1]; a=math.atan2(q[0]-c0[0],-(q[2]-c0[1]))%(2*math.pi)
        if q[1]>K.yb(a,st['lower'])+0.001: sel.append(q)
    Q=np.array(sel); cnt=crossings(T,Q); outside=(cnt%2==0)
    cen=(T[:,0]+T[:,1]+T[:,2])/3; samp=np.concatenate([T.reshape(-1,3),cen,(T[:,0]+T[:,1])/2,(T[:,1]+T[:,2])/2]); ts=cKDTree(samp)
    dist=ts.query(Q)[0]; gap=np.where(outside,-dist,dist)
    print('%-13s inner shell: points tested %d, OUTSIDE shell: %d, worst clearance %.2f mm'%(name,len(Q),outside.sum(),gap.min()*1000)); ok&=(outside.sum()==0 and gap.min()>0.0008)
    print('%-13s min cap vertex <-> head/hair %.2f mm | <-> scalp skin %.2f mm'%('',tAll.query(pos)[0].min()*1000,tP.query(pos)[0].min()*1000)); ok&=tAll.query(pos)[0].min()>0.002
    dh=cKDTree(pos).query(hp)[0].min(); print('%-13s quiff hairstyle <-> cap %.2f mm'%('',dh*1000)); ok&=dh>0.004
    mg=[]
    for nm in G.STYLES:
        G.use(nm); gp,gi,gc,gs,gw,tag,fit=G.build(False); mg.append(cKDTree(pos).query(gp)[0].min())
    print('%-13s glasses clearance (6 styles) min %.1f mm'%('',min(mg)*1000)); ok&=min(mg)>0.012
    bp=[]
    for i in (0,6):
        p,ix=prim(i); bp.append(p[(p[:,1]<1.85)&(p[:,1]>1.45)])
    bt=cKDTree(np.concatenate(bp)); piv=np.array([0,1.76,-0.02]); w=9
    for ang in np.linspace(-0.9,0.9,19):
        c,s_=math.cos(ang),math.sin(ang); q=pos-piv; q=np.stack([q[:,0],q[:,1]*c-q[:,2]*s_,q[:,1]*s_+q[:,2]*c],1)+piv; w=min(w,bt.query(q)[0].min())
    print('%-13s head nod +-0.9 rad: body clearance %.0f mm'%('',w*1000)); ok&=w>0.05
    print('%-13s extent x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%('',pos[:,0].min(),pos[:,0].max(),pos[:,1].min(),pos[:,1].max(),pos[:,2].min(),pos[:,2].max()))
print('ALL FIT OK' if ok else 'FIT PROBLEM')
