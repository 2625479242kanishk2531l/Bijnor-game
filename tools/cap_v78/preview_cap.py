import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import cap_mesh as C, render_head as RH, rp
from PIL import Image
out=sys.argv[1]; pos,idx,cols,si,sw=C.build(False)
hp,hi,hc=RH.head_geo()
p=np.concatenate([hp,pos.astype(float)]); i=np.concatenate([hi,idx+len(hp)]); c=np.concatenate([hc,cols/255.0]); nor=rp.normals(p,i)
views=[('front',math.pi,0.0),('front-3/4',math.pi*0.78,0.12),('side',math.pi*0.5,0.0),('back-3/4',math.pi*0.2,0.1),('top-front',math.pi*0.9,0.55),('low-front',math.pi*0.9,-0.3)]
S=380; W=Image.new('RGB',(S*3,S*2))
for k,(n,yaw,pitch) in enumerate(views):
    cv=rp.Canvas(S,S,ss=2); cv.draw(p,nor,i,c,dict(yaw=yaw,pitch=pitch,dist=4.0,center=(0.004,2.02,-0.08),scale=4.6*S*2)); W.paste(cv.save('/tmp/_p.png'),((k%3)*S,(k//3)*S))
W.save(out)
