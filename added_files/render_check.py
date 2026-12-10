import io, numpy as np
from PIL import Image
from retarget import *
def tex_arr(m):
    im=Image.open(io.BytesIO(m['tex'])).convert('RGBA'); return np.array(im)
def render(P_list, W=500,Hh=900, scale=380, cx=0.0, cy=1.05, view='front'):
    img=np.zeros((Hh,W,3),np.uint8)+40; zb=np.full((Hh,W),1e9)
    for m,P in P_list:
        tex=tex_arr(m); th,tw=tex.shape[:2]
        tri=m['idx'].reshape(-1,3)
        # sample vertex color per vertex
        uv=m['t']; px=(uv[:,0]*(tw-1)).astype(int); py=(uv[:,1]*(th-1)).astype(int)
        col=tex[py,px]
        if view=='front': X=-P[:,0]; Z=-P[:,2]   # camera at -z looking +z -> sees face (survivor faces -z)
        else: X=P[:,2]; Z=P[:,0]
        sx=(cx*0+X*scale+W/2).astype(int); sy=(Hh-(P[:,1]-cy)*scale-Hh/2).astype(int)
        # rasterize triangles by simple per-triangle bbox barycentric (vectorised per tri loop - ok for 30k tris)
        for a,b,c in tri:
            if col[a][3]<128 and col[b][3]<128 and col[c][3]<128: continue
            x0,y0=sx[a],sy[a];x1,y1=sx[b],sy[b];x2,y2=sx[c],sy[c]
            minx=max(min(x0,x1,x2),0);maxx=min(max(x0,x1,x2),W-1);miny=max(min(y0,y1,y2),0);maxy=min(max(y0,y1,y2),Hh-1)
            if minx>maxx or miny>maxy: continue
            den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
            if den==0: continue
            xs,ys=np.meshgrid(np.arange(minx,maxx+1),np.arange(miny,maxy+1))
            l0=((y1-y2)*(xs-x2)+(x2-x1)*(ys-y2))/den; l1=((y2-y0)*(xs-x2)+(x0-x2)*(ys-y2))/den; l2=1-l0-l1
            ins=(l0>=-0.01)&(l1>=-0.01)&(l2>=-0.01)
            z=l0*Z[a]+l1*Z[b]+l2*Z[c]
            ok=ins&(z<zb[ys,xs])
            cc=(l0[...,None]*col[a][:3]+l1[...,None]*col[b][:3]+l2[...,None]*col[c][:3])
            zb[ys[ok],xs[ok]]=z[ok]; img[ys[ok],xs[ok]]=cc[ok].astype(np.uint8)
    return Image.fromarray(img)
if __name__=='__main__':
    import sys
    L=[]
    for m in meshes:
        P,N,gj,gw=retarget_mesh(m); L.append((m,P))
    render(L).save('/home/claude/conv/rest_front.png')
    render(L,view='side').save('/home/claude/conv/rest_side.png')
    # native for comparison: flip like game space
    L2=[(m,m['p']*np.array([-1,1,-1])*S) for m in meshes]
    render(L2).save('/home/claude/conv/native_front.png')
