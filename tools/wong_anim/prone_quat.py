import sys, io
_o=sys.stdout; sys.stdout=io.StringIO()
from gen_tables import *
sys.stdout=_o
TWO=2*math.pi
def wrap(a): return (a+math.pi)%TWO-math.pi
def arc(a,b):
    a=unit(a); b=unit(b); c=float(a@b)
    if c>0.999999: return np.eye(3)
    if c<-0.999999:
        ax=unit(np.cross(a,[1,0,0]) if abs(a[0])<0.9 else np.cross(a,[0,0,1])); return rot(ax,math.pi)
    v=np.cross(a,b); s=np.linalg.norm(v); ax=v/s; return rot(ax,math.atan2(s,c))
def rot(ax,ang):
    ax=unit(np.array(ax,float)); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+math.sin(ang)*K+(1-math.cos(ang))*K@K
def mat2q(R):
    t=R[0,0]+R[1,1]+R[2,2]
    if t>0: s=math.sqrt(t+1)*2; w=s/4; x=(R[2,1]-R[1,2])/s; y=(R[0,2]-R[2,0])/s; z=(R[1,0]-R[0,1])/s
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]: s=math.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; w=(R[2,1]-R[1,2])/s; x=s/4; y=(R[0,1]+R[1,0])/s; z=(R[0,2]+R[2,0])/s
    elif R[1,1]>R[2,2]: s=math.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; w=(R[0,2]-R[2,0])/s; x=(R[0,1]+R[1,0])/s; y=s/4; z=(R[1,2]+R[2,1])/s
    else: s=math.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; w=(R[1,0]-R[0,1])/s; x=(R[0,2]+R[2,0])/s; y=(R[1,2]+R[2,1])/s; z=s/4
    q=np.array([x,y,z,w]); return q/np.linalg.norm(q)
def sstep(x): x=max(0.0,min(1.0,x)); return x*x*(3-2*x)
EX=np.array([1.0,0,0])
def ang(a,b): return math.degrees(math.acos(max(-1,min(1,float(unit(a)@unit(b))))))
def frame(fr):
    A,T=fk(fr); Rt=A[0].T; Rinv=A[3].T; row={}; err=[]
    a_,b_,c_=decomp_xzy(Rt@A[3]); row['lean']=a_; row['roll']=b_; row['twist']=c_
    rp,rr,ry=decomp_xzy(A[0]); row['rr']=rr
    for side,(hip,knee,ank,sh,el) in (('L',(12,13,14,7,8)),('R',(15,16,17,10,11))):
        t=unit(Rt@(T[knee]-T[hip])); s=unit(Rt@(T[ank]-T[knee]))
        r0=REST_THIGH if side=='L' else mirror(REST_THIGH)
        Rsa=arc(r0,t); sp=Rsa.T@s; a=float(sp@r0); p=sp-a*r0; pn=float(np.linalg.norm(p))
        e2=np.cross(r0,EX); e1=EX   # knee always bends backwards (+z), both sides
        al=math.atan2(float(p@e2),float(p@e1))
        phi=wrap(al-math.pi/2)*sstep((pn-0.05)/0.25)
        R=Rsa@rot(r0,phi); sl=R.T@s; lk=math.atan2(-sl[2],-sl[1])
        row['thq'+side]=mat2q(R); row['lk'+side]=lk
        rec=R@np.array([0,-math.cos(lk),-math.sin(lk)])
        err.append(('thigh',ang(R@r0,t))); err.append(('shin',ang(rec,s)))
        d=unit(PVg[el]-PVg[sh]); hand=T[el]+A[el]@d*0.33
        u=unit(Rinv@(T[el]-T[sh])); fo=unit(Rinv@(hand-T[el]))
        ru=REST_UPPER if side=='L' else mirror(REST_UPPER); rf=REST_FORE if side=='L' else mirror(REST_FORE)
        Ru=arc(ru,u); fl=Ru.T@fo; Rf=arc(rf,fl)
        row['upq'+side]=mat2q(Ru); row['foq'+side]=mat2q(Rf)
        err.append(('upper',ang(Ru@ru,u))); err.append(('fore',ang(Ru@Rf@rf,fo)))
    return row,err
def clip(name):
    return [frame(fr) for fr in sel[name]['fr']]
def qstep(rows,key):
    n=len(rows); m=0
    for i in range(n):
        a=rows[i][0][key]; b=rows[(i+1)%n][0][key]; d=abs(float(a@b)); m=max(m,2*math.degrees(math.acos(min(1,d))))
    return m
if __name__=='__main__':
    for nm in ('lie','crawl'):
        rows=clip(nm); worst={}
        for r,e in rows:
            for k,v in e: worst[k]=max(worst.get(k,0),v)
        print(nm,len(rows),'max FK dir error deg',{k:round(v,1) for k,v in worst.items()})
        print('  max quat step deg/frame',{k:round(qstep(rows,k),1) for k in ('thqL','thqR','upqL','upqR','foqL','foqR')})
        for k in ('lkL','lkR'):
            v=[r[0][k] for r in rows]; print('  ',k,'%.2f..%.2f'%(min(v),max(v)))
