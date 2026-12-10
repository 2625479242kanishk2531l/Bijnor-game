import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import caps_v80 as K, head_lib as H, glasses_mesh as G, hair_mesh as HM, hair_styles_v81 as HS
from scipy.spatial import cKDTree
prim=H.load(); F=HM.field()
def inner_tris(inn):
    V=np.array(inn); R,N=V.shape[0],V.shape[1]; T=[]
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
Pskin=H.dense(*prim(0),1.84,2.25); tSkin=cKDTree(Pskin)
Pf=np.concatenate([H.dense(*prim(i),1.84,2.2) for i in (1,2,3,4)]); tF=cKDTree(Pf)
ear=Pskin[(np.abs(Pskin[:,0])>0.074)&(Pskin[:,2]>-0.14)&(Pskin[:,2]<0.0)]; tEar=cKDTree(ear)
bp=[]
for i in (0,6):
    p,ix=prim(i); bp.append(p[(p[:,1]<1.85)&(p[:,1]>1.45)])
bt=cKDTree(np.concatenate(bp)); piv=np.array([0,1.76,-0.02])
ok=True
srcs={'quiff(ref)':HM.build(False)}
for s in HS.STYLES: srcs[s]=HS.build(s)
for name,(pos,idx,cols,si,sw) in srcs.items():
    pos=pos.astype(float); n=len(pos)
    assert n<65535 and idx.max()<n and (si[:,0]==11).all() and (sw[:,0]==255).all()
    # scalp must be covered: shell is >= x mm outside the scalp surface (radial, per vertex)
    mins=9
    for p in pos[:-2*HS.NH:2]:
        a=math.atan2(p[0]-HM.CX,-(p[2]-HM.CZ))%(2*math.pi); r,c=HM.rad(a,min(p[1],F['ys'][-1])); mins=min(mins,math.hypot(p[0]-c[0],p[2]-c[1])-r) if p[1]<F['ys'][-1]-0.004 else mins
    print('%-12s shell-to-scalp min %.2f mm | brows/lashes/eyes min %.1f mm | ear min %.1f mm'%(name,mins*1000,tF.query(pos)[0].min()*1000,tEar.query(pos)[0].min()*1000)); ok&= tF.query(pos)[0].min()>0.006
    w=9
    for ang in np.linspace(-0.9,0.9,19):
        c_,s_=math.cos(ang),math.sin(ang); q=pos-piv; q=np.stack([q[:,0],q[:,1]*c_-q[:,2]*s_,q[:,1]*s_+q[:,2]*c_],1)+piv; w=min(w,bt.query(q)[0].min())
    print('%-12s head nod +-0.9 rad: body clearance %.0f mm'%('',w*1000)); ok&=w>0.04
    for cap in K.STYLES:
        st=K.STYLES[cap]; cp,ci,cc,_,_=K.build(cap); inn,us=K.build.last_inner; T=inner_tris(inn)
        Qs=[]
        for q in pos:
            c0=K.rad(0,q[1],0)[1]; a=math.atan2(q[0]-c0[0],-(q[2]-c0[1]))%(2*math.pi)
            if q[1]>K.yb(a,st['lower'])+0.001: Qs.append(q)
        Q=np.array(Qs); cnt=crossings(T,Q); out=(cnt%2==0)
        cen=(T[:,0]+T[:,1]+T[:,2])/3; ts=cKDTree(np.concatenate([T.reshape(-1,3),cen])); dist=ts.query(Q)[0]; gap=np.where(out,-dist,dist)
        dh=cKDTree(cp.astype(float)).query(pos)[0].min()
        mg=[]
        print('%-12s + %-12s: hair points under cap %d, OUTSIDE lining: %d, worst gap to lining %.2f mm, hair<->cap shell %.1f mm'%(name,cap,len(Q),out.sum(),gap.min()*1000,dh*1000)); ok&=(out.sum()==0)
    # glasses clearance (hair vs 6 glasses)
    mg=[]
    for nm in G.STYLES:
        G.use(nm); gp=G.build(False)[0]; mg.append(cKDTree(pos).query(gp)[0].min())
    print('%-12s hair <-> glasses (6 styles) min %.1f mm'%('',min(mg)*1000)); ok&=min(mg)>0.004
print('ALL FIT OK' if ok else 'FIT PROBLEM')
