import sys, math, numpy as np
sys.path.insert(0,'.')
import io; _o=sys.stdout; sys.stdout=io.StringIO()
from gen_prone_kotlin import lie, cr
sys.stdout=_o
def Rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def qm(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
RU=np.array([-0.05835415947889361,-0.36471349674308495,0.021882809804585093]); RF_=np.array([-0.095,-0.994,-0.045])*0.36+np.array([0,0,0])
def pose(v,hipY):
    lean,roll,tw,rr=v[:4]
    root=np.array([0,hipY,0.0]); R0=Rx(-math.pi/2)@Rz(rr)
    def W(R,p): return root+R0@(R@p+np.array([0,0,0]) - np.array([0,1.04,0])) if False else None
    out={}
    # model-space -> world: p_w = root + R0 @ (p - hip(0,1.04,0))
    def tw(p,R=R0): return root + R0@(p-np.array([0,1.04,0]))
    Rup=R0@np.eye(3)  # upper = R0 around hip then lean
    Ru_t=Rx(lean)@Rz(roll)@Ry(tw_:=tw_ if False else 0) if False else None
    Rt=Rx(lean)@Rz(roll)@Ry(v[2])
    pts={}
    off={'L':4,'R':17}
    for s,sx in (('L',-0.12),('R',0.12)):
        o=off[s]; thq=v[o:o+4]; lk=v[o+4]; upq=v[o+5:o+9]; foq=v[o+9:o+13]
        hip=np.array([sx,1.04,0]); Rth=qm(thq)
        knee=hip+Rth@np.array([0,-0.5,-0.015]); Rsh=Rth@Rx(lk)
        foot=knee+Rsh@np.array([0,-0.54,0])
        pts['knee'+s]=tw(knee,R0); pts['foot'+s]=tw(foot,R0)
        # arms: relative to torso (lean): origin shoulder
        shm=np.array([ (-0.27 if s=='L' else 0.27),1.67,0])
        sh_rel=shm-np.array([0,1.04,0]); shw=root+R0@(Rt@sh_rel)   # torso rotates about hip
        Ra=R0@Rt@qm(upq); el=shw+Ra@(RU if s=='L' else np.array([-RU[0],RU[1],RU[2]]))
        Rf=Ra@qm(foq); fd=(RF_ if s=='L' else np.array([-RF_[0],RF_[1],RF_[2]]))
        hand=el+Rf@fd
        pts['elbow'+s]=el; pts['hand'+s]=hand; pts['sh'+s]=shw
    # head / chest centre
    pts['chest']=root+R0@(Rt@(np.array([0,1.5,0])-np.array([0,1.04,0])))
    pts['head']=root+R0@(Rt@(np.array([0,1.76,0])-np.array([0,1.04,0])))
    return pts
def report(name,tab,hipY):
    mn={}
    for v in tab:
        for k,p in pose(v,hipY).items(): mn.setdefault(k,[]).append(p)
    print(name,'hipY',hipY)
    for k,a in mn.items():
        a=np.array(a); print('  %-8s y %.2f..%.2f   z %.2f..%.2f   x %.2f..%.2f'%(k,a[:,1].min(),a[:,1].max(),a[:,2].min(),a[:,2].max(),a[:,0].min(),a[:,0].max()))
for h in (0.17,):
    report('LIE',lie,h); report('CRAWL',cr,h)
