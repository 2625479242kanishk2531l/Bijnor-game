import sys, io
_o=sys.stdout; sys.stdout=io.StringIO()
from gen_tables import *
sys.stdout=_o
import itertools
TWO=2*math.pi
def wrap(a): return (a+math.pi)%TWO-math.pi
def cands(rest,d):
    """both (ax,az) solutions that turn `rest` into direction d (Rx(ax) Rz(az) rest = d)"""
    r=math.hypot(rest[0],rest[1]); psi=math.atan2(rest[1],rest[0])
    cz=max(-1.0,min(1.0,d[0]/r)); base=math.acos(cz); out=[]
    for az in (base-psi,-base-psi):
        az=wrap(az); v1=Rz(az)@rest
        ax=wrap(math.atan2(d[2],d[1])-math.atan2(v1[2],v1[1])); out.append((ax,az))
    return out
def frame_states(fr):
    """all candidate solutions of one frame: list of dict per side, each state = (thigh branch) / (upper,fore branch)"""
    A,T=fk(fr); Rup=A[3]; res={'root':decomp_xzy(A[0])}
    Rt=A[0].T
    a_,b_,c_=decomp_xzy(Rt@A[3]); res['torso']=(a_,b_,c_)
    Rinv=A[3].T
    for side,(hip,knee,ank,sh,el) in (('L',(12,13,14,7,8)),('R',(15,16,17,10,11))):
        thigh=unit(Rt@(T[knee]-T[hip])); shin=unit(Rt@(T[ank]-T[knee]))
        rt=REST_THIGH if side=='L' else mirror(REST_THIGH)
        legs=[]
        for (la,lz) in cands(rt,thigh):
            sl=Rz(-lz)@Rx(-la)@shin; lk=math.atan2(-sl[2],-sl[1]); legs.append((la,lz,lk))
        d=unit(PVg[el]-PVg[sh]); hand=T[el]+A[el]@d*0.33
        up=Rinv@unit(T[el]-T[sh]); fo=Rinv@unit(hand-T[el])
        ru=REST_UPPER if side=='L' else mirror(REST_UPPER); rf=REST_FORE if side=='L' else mirror(REST_FORE)
        arms=[]
        for (ax,az) in cands(ru,up):
            loc=Rz(-az)@Rx(-ax)@fo
            for (fx,fz) in cands(rf,loc): arms.append((ax,az,fx,fz))
        res['leg'+side]=legs; res['arm'+side]=arms
    return res
def dp(statesPerFrame):
    """cyclic minimum-jump path through candidate tuples; returns list of chosen tuples (angles wrapped to be closest to previous)"""
    n=len(statesPerFrame)
    def cost(a,b): return sum(abs(wrap(x-y)) for x,y in zip(a,b))
    best=None
    for s0 in range(len(statesPerFrame[0])):   # try every start branch, close the loop
        c=[ {s0:0.0} ]; back=[{}]
        for f in range(1,n):
            cf={}; bf={}
            for j,b in enumerate(statesPerFrame[f]):
                bc=None
                for i,pc in c[f-1].items():
                    v=pc+cost(statesPerFrame[f-1][i],b)
                    if bc is None or v<bc[0]: bc=(v,i)
                cf[j]=bc[0]; bf[j]=bc[1]
            c.append(cf); back.append(bf)
        for j,v in c[n-1].items():
            tot=v+cost(statesPerFrame[n-1][j],statesPerFrame[0][s0])
            if best is None or tot<best[0]: best=(tot,s0,j,back)
    tot,s0,j,back=best; path=[j]
    for f in range(n-1,0,-1): j=back[f][j]; path.append(j)
    path.reverse()
    ch=[list(statesPerFrame[f][path[f]]) for f in range(n)]
    for f in range(1,n):   # unwrap
        for k in range(len(ch[f])): ch[f][k]=ch[f-1][k]+wrap(ch[f][k]-ch[f-1][k])
    return ch
def extract_dp(name):
    c=sel[name]; fs=[frame_states(fr) for fr in c['fr']]; n=len(fs)
    out={}
    for side in 'LR':
        leg=dp([f['leg'+side] for f in fs]); arm=dp([f['arm'+side] for f in fs])
        out['la'+side]=[x[0] for x in leg]; out['lz'+side]=[x[1] for x in leg]; out['lk'+side]=[x[2] for x in leg]
        out['ax'+side]=[x[0] for x in arm]; out['az'+side]=[x[1] for x in arm]; out['fx'+side]=[x[2] for x in arm]; out['fz'+side]=[x[3] for x in arm]
    tor=dp([[f['torso']] [0:1] for f in fs]) if False else None
    for k,i in (('lean',0),('roll',1),('twist',2)):
        v=[f['torso'][i] for f in fs]
        for f in range(1,n): v[f]=v[f-1]+wrap(v[f]-v[f-1])
        out[k]=v
    for k,i in (('rp',0),('rr',1),('ry',2)):
        v=[f['root'][i] for f in fs]
        for f in range(1,n): v[f]=v[f-1]+wrap(v[f]-v[f-1])
        out[k]=v
    return out
if __name__=='__main__':
    for nm in ('lie','crawl','sit','sitwalk'):
        o=extract_dp(nm); n=len(o['laL'])
        print(nm,n)
        for k,v in o.items():
            md=max(abs(v[(i+1)%n]-v[i]) if i<n-1 else abs(wrap(v[0]-v[i])) for i in range(n))
            print('   %-5s %.2f..%.2f maxstep %.2f loop %.2f'%(k,min(v),max(v),md,v[-1]-v[0]))
