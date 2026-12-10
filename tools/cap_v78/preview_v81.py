import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import hair_styles_v81 as HS, hair_mesh as HM, caps_v80 as K, head_lib as H, render_head as RH, rp
from PIL import Image
prim=H.load(); Pp=[];I=[];Cc=[];off=0
for i in (0,1,2,3,4):
    p,ix=prim(i); keep=(p[ix][:,:,1]>1.82).all(1)&(np.abs(p[ix][:,:,0])<0.13).all(1); Pp.append(p); I.append(ix[keep]+off); Cc.append(np.tile(RH.COL[i],(len(p),1))); off+=len(p)
hp=np.concatenate(Pp);hi=np.concatenate(I);hc=np.concatenate(Cc)
def sheet(out,hair,cap=None,S=340):
    p=np.concatenate([hp,hair[0].astype(float)]);i=np.concatenate([hi,hair[1]+len(hp)]);c=np.concatenate([hc,hair[2]/255.0])
    if cap:
        cp,ci,cc,_,_=K.build(cap); i=np.concatenate([i,ci+len(p)]); p=np.concatenate([p,cp.astype(float)]); c=np.concatenate([c,cc/255.0])
    n=rp.normals(p,i); Wd=Image.new('RGB',(S*5,S))
    for k,(yaw,pit) in enumerate(((math.pi,0.0),(math.pi*0.78,0.1),(math.pi*0.5,0.0),(math.pi*0.22,0.1),(0.0,0.1))):
        cv=rp.Canvas(S,S,ss=2); cv.draw(p,n,i,c,dict(yaw=yaw,pitch=pit,dist=4.0,center=(0.004,2.0,-0.07),scale=3.4*S*2)); Wd.paste(cv.save('/tmp/h.png'),(k*S,0))
    Wd.save(out)
if __name__=='__main__':
    O=sys.argv[1]
    for s in HS.STYLES:
        sheet(O+'/%s.png'%s,HS.build(s))
    sheet(O+'/quiff.png',HM.build())
