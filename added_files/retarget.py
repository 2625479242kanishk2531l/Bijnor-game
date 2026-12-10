import json, numpy as np
from parse_native import meshes, PAR, PV, H
S=2.15/1.78   # 1.2079 -> use 1.2048 below
S=1.2048
SV=json.load(open('/home/claude/survivor_dec.json'))
BIND={k:np.array(v[12:15]) for k,v in SV['bind'].items()}
F=np.diag([-1.0,1.0,-1.0])
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def rot_from_to(a,b):
    a=unit(a); b=unit(b); v=np.cross(a,b); c=float(np.dot(a,b)); s=np.linalg.norm(v)
    if s<1e-9: return np.eye(3)
    k=v/s; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    th=np.arctan2(s,c); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*(K@K)
# survivor pivots
ELB={'L':BIND['foreL']-BIND['upperL'],'R':BIND['foreR']-BIND['upperR']}
# native bone -> game bone
MAP={0:0,1:0,2:0,3:0,4:11,5:11,6:0,9:0,7:5,10:6,8:7,11:8,12:1,15:2,13:3,14:3,16:4,17:4}
def build_T():
    T={}
    base=S*F
    for i in (0,1,2,3,4,5,6,9): T[i]=(base.copy(),np.zeros(3))
    hipY=PV[12][1]*S; kneeY=PV[13][1]*S
    ky1=(1.04-0.54)/(hipY-kneeY); ky2=0.54/kneeY
    for side,(th,sh,ft,key) in {'L':(12,13,14,'L'),'R':(15,16,17,'R')}.items():
        sgn=-1 if side=='L' else 1   # survivor L = -x
        px=BIND['thigh'+side][0]
        # thigh
        A=np.diag([-S,S*ky1,-S]); t=np.array([0.0,1.04-hipY*ky1,0.0])
        # shift x so hip pivot lands on survivor hip x
        cur=A@PV[th]+t; t[0]+=px-cur[0]; t[2]+=0.0-cur[2]
        T[th]=(A,t)
        A2=np.diag([-S,S*ky2,-S]); t2=np.array([0.0,0.54-kneeY*ky2,0.0])
        cur=A2@PV[sh]+t2; t2[0]+=BIND['shin'+side][0]-cur[0]; t2[2]+=BIND['shin'+side][2]-cur[2]
        T[sh]=(A2,t2); T[ft]=(A2,t2)
    # arms
    for side,(up,fo,key) in {'L':(7,8,'L'),'R':(10,11,'R')}.items():
        xs=1 if side=='L' else -1   # native left = +x
        Ps=BIND['upper'+side]; Es=BIND['fore'+side]
        dk_up=F@(PV[fo]-PV[up]); u_k=unit(dk_up)
        u_s=unit(Es-Ps); l_s=np.linalg.norm(Es-Ps); l_k=np.linalg.norm(dk_up)*S
        a1=l_s/l_k
        D=S*np.eye(3)+(a1-1)*S*np.outer(u_k,u_k)
        R=rot_from_to(u_k,u_s)
        A=R@D@F
        t=Ps-A@PV[up]
        T[up]=(A,t)
        # forearm: native axis (shader ax), survivor direction = same as upper arm
        ax_k=unit(F@np.array([xs*.888,-.458,.034]))
        R2=rot_from_to(ax_k,u_s)
        A2=R2@(S*np.eye(3))@F
        t2=Es-A2@PV[fo]
        T[fo]=(A2,t2)
    return T
T=build_T()
def retarget_mesh(m):
    n=m['n']; P=np.zeros((n,3)); N=np.zeros((n,3))
    for k in range(4):
        for i in np.unique(m['j'][:,k]):
            sel=(m['j'][:,k]==i)&(m['w'][:,k]>0)
            if not sel.any(): continue
            A,t=T[int(i)]
            P[sel]+=m['w'][sel,k][:,None]*(m['p'][sel]@A.T+t)
            An=np.linalg.inv(A).T
            N[sel]+=m['w'][sel,k][:,None]*(m['nr'][sel]@An.T)
    nl=np.linalg.norm(N,axis=1,keepdims=True); N=N/np.where(nl<1e-9,1,nl)
    # weights -> game bones
    gj=np.zeros((n,4),np.uint8); gw=np.zeros((n,4))
    for v in range(n):
        acc={}
        for k in range(4):
            if m['w'][v,k]>0:
                b=MAP[int(m['j'][v,k])]; acc[b]=acc.get(b,0)+m['w'][v,k]
        items=sorted(acc.items(),key=lambda x:-x[1])[:4]
        tot=sum(w for _,w in items)
        for k,(b,w) in enumerate(items): gj[v,k]=b; gw[v,k]=w/tot
    return P,N,gj,gw
if __name__=='__main__':
    for i in sorted(T): 
        A,t=T[i]; print(i,np.round(A@PV[i]+t,3))
