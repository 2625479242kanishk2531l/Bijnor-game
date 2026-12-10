import json, math, numpy as np
rig=json.load(open('rig.json')); PAR=rig['PAR']
PVg=np.array([[-p[0],p[1],-p[2]] for p in rig['PV']])
clips=json.load(open('clips_dump.json'))
def qmat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def Rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def unit(v): return v/(np.linalg.norm(v)+1e-12)
def fk(fr):
    A=[None]*18;T=[None]*18
    for i in range(18):
        D=qmat(fr[i*4:i*4+4]); p=PAR[i]
        if p<0: A[i]=D; T[i]=PVg[0]+np.array(fr[72:75])
        else: A[i]=A[p]@D; T[i]=T[p]+A[p]@(PVg[i]-PVg[p])
    return A,T
def mirror(v): return np.array([-v[0],v[1],v[2]])
REST_THIGH=unit(np.array([0,-0.5,-0.015])); REST_UPPER=unit(np.array([-0.05835415947889361,-0.36471349674308495,0.021882809804585093])); REST_FORE=unit(np.array([-0.095,-0.994,-0.045]))
def solve(rest,d,prev):
    r=math.hypot(rest[0],rest[1]); psi=math.atan2(rest[1],rest[0])
    cz=max(-1.0,min(1.0,d[0]/r)); base=math.acos(cz); best=None
    for az in (base-psi,-base-psi):
        az=(az+math.pi)%(2*math.pi)-math.pi
        v1=Rz(az)@rest
        ax=math.atan2(d[2],d[1])-math.atan2(v1[2],v1[1]); ax=(ax+math.pi)%(2*math.pi)-math.pi
        cost=(abs(az-prev[1])+abs(ax-prev[0])) if prev is not None else abs(az)*2+abs(ax)*0.1
        if best is None or cost<best[0]: best=(cost,ax,az)
    return best[1],best[2]
def euler_xzy(R):
    # R = Rx(a) Rz(b) Ry(c)
    b=math.asin(max(-1,min(1,R[1,0])))   # R[1,0]=sin b (row1,col0): Rx*Rz: entry (1,0)=cos a * sin b ... use direct
    return None
def decomp_xzy(R):
    # Rx(a)Rz(b)Ry(c): column0 = Rx(a)*Rz(b)*e_x... use known form
    # Rz(b)Ry(c) = [[cb, -sb, 0],[sb*cc? ...]] compute numerically via formulas
    # M = Rz(b)Ry(c) = [[cb*cc, -sb, cb*sc],[sb*cc, cb, sb*sc],[-sc, 0, cc]]
    # R = Rx(a) M ; R row0 = M row0 -> R00=cb*cc, R01=-sb, R02=cb*sc
    sb=-R[0,1]; b=math.asin(max(-1,min(1,sb)))
    c=math.atan2(R[0,2],R[0,0])
    # R col1 = Rx(a) * M col1 = Rx(a)*(-sb,cb,0) -> (R01, ca*cb, sa*cb)
    a=math.atan2(R[2,1],R[1,1])
    return a,b,c
def extract(fr, prev):
    A,T=fk(fr); row={}
    Rup=A[3]; a_,b_,c_=decomp_xzy(Rup)
    row['lean']=a_; row['roll']=b_; row['twist']=c_
    Rinv=Rup.T
    for side,(hip,knee,ank,sh,el,clav) in (('L',(12,13,14,7,8,6)),('R',(15,16,17,10,11,9))):
        thigh=unit(T[knee]-T[hip]); shin=unit(T[ank]-T[knee])
        rt=REST_THIGH if side=='L' else mirror(REST_THIGH)
        la,lz=solve(rt,thigh,prev.get('t'+side)); 
        sl=Rz(-lz)@Rx(-la)@shin; lk=math.atan2(-sl[2],-sl[1])
        d=unit(PVg[el]-PVg[sh]); hand=T[el]+A[el]@d*0.33
        up=Rinv@unit(T[el]-T[sh]); fo=Rinv@unit(hand-T[el])
        ru=REST_UPPER if side=='L' else mirror(REST_UPPER); rf=REST_FORE if side=='L' else mirror(REST_FORE)
        ax,az=solve(ru,up,prev.get('u'+side)); loc=Rz(-az)@Rx(-ax)@fo; fx,fz=solve(rf,loc,prev.get('f'+side))
        prev['t'+side]=(la,lz);prev['u'+side]=(ax,az);prev['f'+side]=(fx,fz)
        for k,v in dict(la=la,lz=lz,lk=lk,ax=ax,az=az,fx=fx,fz=fz).items(): row[k+side]=v
    # root: hips world rotation
    rp,rr,ry_=decomp_xzy(A[0]); row['rootPitch']=rp; row['rootRoll']=rr; row['rootYaw']=ry_
    row['hipY']=T[0][1]; row['hipX']=T[0][0]; row['hipZ']=T[0][2]
    row['footL']=T[14]; row['footR']=T[17]
    return row
def run_clip(c):
    prev={}; rows=[]
    for fr in c['fr']: rows.append(extract(fr,prev))
    return rows
if __name__=='__main__':
    out={}
    for c in clips:
        rows=run_clip(c)
        def rng(k): v=[r[k] for r in rows]; return '%.2f..%.2f'%(min(v),max(v))
        print(c['name'],len(rows),'laL',rng('laL'),'lkL',rng('lkL'),'axL',rng('axL'),'azL',rng('azL'),'fxL',rng('fxL'),'lean',rng('lean'),'rootPitch',rng('rootPitch'),'rootRoll',rng('rootRoll'),'hipY',rng('hipY'))
