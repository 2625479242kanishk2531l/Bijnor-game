import numpy as np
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
