import json, numpy as np
K=1.046   # v84: Kanishk is drawn K times bigger so he is as tall as the Survivor (2.045 -> 2.139)
S=1.2048*K
SV=json.load(open('dec/survivor.json')); KN=json.load(open('dec/kn_native.json'))
PV=np.array(KN['pv']); PAR=KN['parents']
BIND={k:np.array(v[12:15]) for k,v in SV['bind'].items()}
F=np.diag([-1.0,1.0,-1.0])
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def rot_from_to(a,b):
    a=unit(a); b=unit(b); v=np.cross(a,b); c=float(np.dot(a,b)); s=np.linalg.norm(v)
    if s<1e-9: return np.eye(3)
    k=v/s; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]])
    th=np.arctan2(s,c); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*(K@K)
def build_T():
    T={}
    base=S*F
    for i in (0,1,2,3,4,5,6,9): T[i]=(base.copy(),np.zeros(3))
    hipY=PV[12][1]*S; kneeY=PV[13][1]*S
    ky1=(1.04-0.54)/(hipY-kneeY); ky2=0.54/kneeY
    for side,(th,sh,ft,key) in {'L':(12,13,14,'L'),'R':(15,16,17,'R')}.items():
        px=BIND['thigh'+side][0]
        A=np.diag([-S,S*ky1,-S]); t=np.array([0.0,1.04-hipY*ky1,0.0])
        cur=A@PV[th]+t; t[0]+=px-cur[0]; t[2]+=0.0-cur[2]
        T[th]=(A,t)
        A2=np.diag([-S,S*ky2,-S]); t2=np.array([0.0,0.54-kneeY*ky2,0.0])
        cur=A2@PV[sh]+t2; t2[0]+=BIND['shin'+side][0]-cur[0]; t2[2]+=BIND['shin'+side][2]-cur[2]
        T[sh]=(A2,t2); T[ft]=(A2,t2)
    for side,(up,fo,key) in {'L':(7,8,'L'),'R':(10,11,'R')}.items():
        xs=1 if side=='L' else -1
        Ps=BIND['upper'+side]; Es=BIND['fore'+side]
        dk_up=F@(PV[fo]-PV[up]); u_k=unit(dk_up)
        u_s=unit(Es-Ps); l_s=np.linalg.norm(Es-Ps); l_k=np.linalg.norm(dk_up)*S
        a1=l_s/l_k
        D=S*np.eye(3)+(a1-1)*S*np.outer(u_k,u_k)
        R=rot_from_to(u_k,u_s)
        A=R@D@F
        t=Ps-A@PV[up]
        T[up]=(A,t)
        ax_k=unit(F@np.array([xs*.888,-.458,.034]))
        R2=rot_from_to(ax_k,u_s)
        A2=R2@(S*np.eye(3))@F
        t2=Es-A2@PV[fo]
        T[fo]=(A2,t2)
    return T
T=build_T()
SB2N=[2,12,15,13,16,7,10,8,11,8,11,5]
if __name__=='__main__':
    rows=[]
    for b,n in enumerate(SB2N):
        A,t=T[n]; Ai=np.linalg.inv(A); ti=-Ai@t
        rows.append(list(Ai.flatten())+list(ti))
    print('val TINV = arrayOf(')
    for r in rows: print('    floatArrayOf(%s),'%', '.join('%.6ff'%v for v in r))
    print(')')
    print({i:np.round(T[i][1],3).tolist() for i in T})
