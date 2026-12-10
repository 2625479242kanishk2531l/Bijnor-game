#!/usr/bin/env python3
"""verify_glasses.py - numeric fit check: distance of every glasses vertex to the survivor's own head (skin, eyes, brows, lashes, hair, ears)
and a poke-through test (does a glasses vertex lie INSIDE the head?  ray parity test on the head skin surface is overkill here: we test
'in front of the face' for the frame/lens and the clearance of arms + pads)."""
import sys, numpy as np
from scipy.spatial import cKDTree
import head_lib as H, glasses_mesh as G
STYLE = sys.argv[1] if len(sys.argv) > 1 else 'black_wayfarer'   # v73: black_wayfarer | gold_aviator | red_round
G.use(STYLE); print('style', STYLE)
pos, idx, cols, si, sw, tag, fit = G.build(True)
cl = H.head_cloud(parts=(0, 1, 2, 3, 4, 5))
allp = np.concatenate([cl[k] for k in cl]); T = cKDTree(allp)
d, _ = T.query(pos.astype(float)); tg = np.array(tag)
for name in sorted(set(tag)):
    m = tg == name
    print('%-7s verts %5d  min distance to head %.2f mm   p5 %.2f mm' % (name, m.sum(), d[m].min() * 1000, np.percentile(d[m], 5) * 1000))
face = np.concatenate([cl[0], cl[1], cl[2], cl[3]]); D = H.Depth(face)
# frame / lens / bridge: back face must stay IN FRONT of the face surface (smaller z) by >= 3 mm
bad = 0; worst = 9
for i in np.where(np.isin(tg, ['front', 'inner', 'back', 'outer', 'lens', 'bridge']))[0]:
    x, y, z = pos[i]
    f = D.front(abs(x), y, 0.004)
    if np.isnan(f): continue
    gap = f - z            # >0: the vertex is in front of the face
    worst = min(worst, gap)
    if gap < 0.003: bad += 1
print('frame/lens vs face front: worst gap %.2f mm, vertices closer than 3 mm: %d' % (worst * 1000, bad))
# arms: nothing inside hair / skin: distance to nearest head point >= (half thickness)
m = tg == 'arm'
print('arm: vertices closer than 2.0 mm to head: %d of %d (min %.2f mm)' % ((d[m] < 0.002).sum(), m.sum(), d[m].min() * 1000))
m = tg == 'pad'
print('pad: min distance to nose %.2f mm  max %.2f mm (they touch the nose, <1 mm is wanted)' % (d[m].min() * 1000, d[m].max() * 1000))
print('bounding box', pos.min(0).round(4), pos.max(0).round(4))
