import sys, io
_o=sys.stdout; sys.stdout=io.StringIO()
from retarget import *
sys.stdout=_o
import numpy as np
from scipy.interpolate import CubicSpline
sel={c['name']:c for c in clips}
D2R=math.pi/180

def extract_clip(name, rootframe=False):
    c=sel[name]; prev={}; rows=[]
    for fr in c['fr']:
        A,T=fk(fr); Rroot=A[0] if rootframe else np.eye(3)
        Rt=Rroot.T
        Rup=Rt@A[3]; a_,b_,c_=decomp_xzy(Rup)
        row=dict(lean=a_,roll=b_,twist=c_)
        Rinv=A[3].T
        for side,(hip,knee,ank,sh,el) in (('L',(12,13,14,7,8)),('R',(15,16,17,10,11))):
            thigh=unit(Rt@(T[knee]-T[hip])); shin=unit(Rt@(T[ank]-T[knee]))
            rt=REST_THIGH if side=='L' else mirror(REST_THIGH)
            la,lz=solve(rt,thigh,prev.get('t'+side))
            sl=Rz(-lz)@Rx(-la)@shin; lk=math.atan2(-sl[2],-sl[1])
            d=unit(PVg[el]-PVg[sh]); hand=T[el]+A[el]@d*0.33
            up=Rinv@unit(T[el]-T[sh]); fo=Rinv@unit(hand-T[el])
            ru=REST_UPPER if side=='L' else mirror(REST_UPPER); rf=REST_FORE if side=='L' else mirror(REST_FORE)
            ax,az=solve(ru,up,prev.get('u'+side)); loc=Rz(-az)@Rx(-ax)@fo; fx,fz=solve(rf,loc,prev.get('f'+side))
            prev['t'+side]=(la,lz);prev['u'+side]=(ax,az);prev['f'+side]=(fx,fz)
            for k,v in dict(la=la,lz=lz,lk=lk,ax=ax,az=az,fx=fx,fz=fz).items(): row[k+side]=v
        pr,rr,ry_=decomp_xzy(Rroot) if rootframe else (0,0,0)
        row['rp']=pr;row['rr']=rr;row['ry']=ry_
        row['footL']=T[14]; row['footR']=T[17]; row['hip']=T[0]
        rows.append(row)
    # unwrap angles along time
    keys=[k for k in rows[0] if k not in('footL','footR','hip')]
    for k in keys:
        for i in range(1,len(rows)):
            while rows[i][k]-rows[i-1][k]>math.pi: rows[i][k]-=2*math.pi
            while rows[i][k]-rows[i-1][k]<-math.pi: rows[i][k]+=2*math.pi
    return rows

def contact_frame(rows,side):
    y=np.array([r['foot'+side][1] for r in rows]); n=len(y); m=y.min()
    low=y<m+0.035
    # first low frame after a high frame (cyclic)
    for i in range(n):
        if low[i] and not low[i-1]: return i, float(low.mean())
    return 0,float(low.mean())

def cyc_table(vals,shift,N):
    v=np.array(vals,float); n=len(v); v=np.roll(v,-shift)
    x=np.arange(n+1)/n; cs=CubicSpline(x,np.append(v,v[0]),bc_type='periodic')
    return cs(np.arange(N)/N)

def fmt(arr,scale=1.0,dec=2):
    return ", ".join(("%."+str(dec)+"f")%(x*scale)+"f" for x in arr)

def stride_shape(st,dec_end,rise_start):
    def f(x):
        x=x%1.0
        if x<st: return 1-2*x/st
        if x<dec_end: return -(1-(x-st)/(dec_end-st))
        if x<rise_start: return 0.0
        return (x-rise_start)/(1-rise_start)
    return f
def smoothed(f,n=1200,sigma=12.0):
    u=np.linspace(0,1,n,endpoint=False); v=np.array([f(x) for x in u])
    k=np.exp(-0.5*(np.arange(-40,41)/sigma)**2); k/=k.sum()
    vv=np.convolve(np.tile(v,3),k,mode='same')[n:2*n]
    return lambda x: np.interp(np.asarray(x)%1.0,np.append(u,1.0),np.append(vv,vv[0]))

def locomotion(name,N):
    rows=extract_clip(name); n=len(rows)
    cL,fl=contact_frame(rows,'L'); cR,fr_=contact_frame(rows,'R')
    sh=cL
    T={}
    g=lambda k:[r[k] for r in rows]
    T['hipL']=cyc_table(g('laL'),sh,N)/D2R; T['hipR']=cyc_table(g('laR'),sh,N)/D2R
    T['kneeL']=cyc_table([-x for x in g('lkL')],sh,N)/D2R; T['kneeR']=cyc_table([-x for x in g('lkR')],sh,N)/D2R
    T['armL']=cyc_table(g('axL'),sh,N)/D2R; T['armR']=cyc_table(g('axR'),sh,N)/D2R
    T['elbL']=cyc_table(g('fxL'),sh,N)/D2R; T['elbR']=cyc_table(g('fxR'),sh,N)/D2R
    T['abdL']=cyc_table([-x for x in g('azL')],sh,N)/D2R; T['abdR']=cyc_table(g('azR'),sh,N)/D2R
    T['fzL']=cyc_table(g('fzL'),sh,N)/D2R; T['fzR']=cyc_table(g('fzR'),sh,N)/D2R
    T['lean']=cyc_table(g('lean'),sh,N); T['roll']=cyc_table(g('roll'),sh,N); T['twist']=cyc_table(g('twist'),sh,N)
    offR=((cR-cL)%n)/n
    info=dict(cL=cL,cR=cR,stL=fl,stR=fr_,offR=offR,n=n)
    return T,info
if __name__=='__main__':
    for nm,N in (('walk',48),('run',60)):
        T,info=locomotion(nm,N); print(nm,info)
        for k,v in T.items(): print(' ',k,round(float(np.min(v)),2),round(float(np.max(v)),2))
