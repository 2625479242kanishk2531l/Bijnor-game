import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp, head_lib as H
from PIL import Image
COL = {0: (0.76, 0.55, 0.41), 1: (0.86, 0.84, 0.80), 2: (0.12, 0.08, 0.06), 3: (0.10, 0.07, 0.06), 4: (0.55, 0.22, 0.22), 5: (0.11, 0.075, 0.055)}
def head_geo():
    prim = H.load(); P = []; I = []; C = []; off = 0
    for i in (0, 1, 2, 3, 4, 5):
        pos, idx = prim(i)
        keep = (pos[idx][:, :, 1] > 1.82).all(1) & (np.abs(pos[idx][:, :, 0]) < 0.13).all(1)
        t = idx[keep]; P.append(pos); I.append(t + off); C.append(np.tile(COL[i], (len(pos), 1))); off += len(pos)
    return np.concatenate(P), np.concatenate(I), np.concatenate(C)
def render(gl, out, views, size=360, ss=2, with_glasses=True):
    pos, idx, col = head_geo()
    if with_glasses and gl is not None:
        gp, gi, gc = gl; pos = np.concatenate([pos, gp]); idx = np.concatenate([idx, gi + (len(pos) - len(gp))]); col = np.concatenate([col, gc / 255.0])
    nor = rp.normals(pos, idx); ims = []
    for (yaw, pitch, center, scale) in views:
        cv = rp.Canvas(size, size, ss=ss)
        cv.draw(pos, nor, idx, col, dict(yaw=yaw, pitch=pitch, dist=4.0, center=center, scale=scale * size * ss))
        ims.append(cv.save('/tmp/_v.png'))
    W = Image.new('RGB', (size * len(ims), size))
    for i, im in enumerate(ims): W.paste(im, (i * size, 0))
    W.save(out)
VIEWS = [(math.pi, 0.0, (0, 1.97, -0.1), 6.5), (math.pi * 0.80, -0.08, (0, 1.97, -0.1), 6.5), (math.pi * 0.5, 0.0, (0, 1.97, -0.1), 6.5)]
