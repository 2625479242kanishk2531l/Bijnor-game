import sys, os, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tops_v15'))
import rp
from shoe_mesh import build_pair
def render(views, size=420, ss=2, out='preview.png', pairs=None):
    pos, idx, cols, si, sw = build_pair(); nor = rp.normals(pos, idx)
    from PIL import Image
    ims = []
    for (yaw, pitch, center, scale) in views:
        cv = rp.Canvas(size, size, ss=ss)
        cv.draw(pos, nor, idx, cols / 255.0, dict(yaw=yaw, pitch=pitch, dist=4.0, center=center, scale=scale * size * ss))
        ims.append(cv.save('/tmp/_v.png'))
    W = Image.new('RGB', (size * len(ims), size))
    for i, im in enumerate(ims): W.paste(im, (i * size, 0))
    W.save(out); return W
if __name__ == '__main__':
    c = (0.0, 0.06, -0.03)
    render([(math.pi / 2, 0.0, (0.156, 0.07, -0.065), 2.3), (math.pi, -0.3, c, 2.4), (math.pi * 0.78, -0.45, c, 2.0)], out='/tmp/shoe_preview.png')
