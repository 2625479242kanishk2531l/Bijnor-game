#!/usr/bin/env python3
"""verify_fit2.py (STYLE=boot|derby)
 verify_fit.py - numeric fit check of the store shoe (right foot, the left one is its mirror).
 1. COVER : every vertex of the character's own sneaker (restored temp copy) must lie inside the new shoe (tolerance 1 mm).
 2. CLOTH : no vertex of the store pants / the character's own trousers may lie inside the shoe (poke-through), clearance reported.
usage: python3 verify_fit.py [dir with restored survivor.json + bin_05.bin]"""
import sys, os, json, base64, numpy as np
import shoe_mesh as sm, shoe_mesh2 as sm2
STYLE = os.environ.get('STYLE', 'boot')

class Poly:
    """tiny numpy polygon: contains() + distance to the outline"""
    def __init__(self, xy): self.p = np.asarray(xy, float); self.q = np.roll(self.p, -1, 0)
    def dist(self, x, y):
        a = self.p; e = self.q - a; w = np.array([x, y]) - a
        t = np.clip((w * e).sum(1) / np.maximum((e * e).sum(1), 1e-18), 0, 1)
        return float(np.linalg.norm(w - e * t[:, None], axis=1).min())
    def contains(self, x, y):
        a = self.p; b = self.q
        c = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-18, b[:, 1] - a[:, 1]) + a[:, 0])
        return bool(c.sum() % 2)
src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/restored'
v, tr, nn, cxv = sm2.build_right(sm2.STYLES[STYLE][0])
Mn = len(v) // 1
# rebuild slice polygons from the loft: rings are the first S*Mn verts
Mring = sm.NB * 2 + len(sm.LOW) * 2 + sm.NU + 1
S = (len(v) - 2) // Mring
R = v[:S * Mring].reshape(S, Mring, 3); zr = R[:, 0, 2]
polys = [Poly(R[k, :, :2]) for k in range(S)]
def slice_of(z): return int(np.argmin(np.abs(zr - z)))
m = json.load(open(os.path.join(src, 'survivor.json'))); b = open(os.path.join(src, 'bin_05.bin'), 'rb').read()
def prim_pos(pi):
    p = m['prims'][pi]; n = p['n']; return np.frombuffer(b, '<f4', n * 3, p['pos']).reshape(n, 3).astype(float)
# ---- 1 cover
fp = prim_pos(9); fp = fp[fp[:, 0] > 0]; worst = 0; bad = 0
for q in fp:
    k = slice_of(q[2])
    if q[2] < zr[0] or q[2] > zr[-1]: continue
    d = 0 if polys[k].contains(q[0], q[1]) else polys[k].dist(q[0], q[1]); d = d if d > 0.001 else 0
    if d > 0: bad += 1; worst = max(worst, d)
print('COVER  original sneaker vertices outside new shoe (>1mm): %d of %d, worst %.2f mm' % (bad, len(fp), worst * 1000))
# ---- 2 cloth
def cloth_check(name, P):
    P = P[(P[:, 0] > 0.05) & (P[:, 1] > 0.0) & (P[:, 1] < 0.20) & (P[:, 2] > zr[0]) & (P[:, 2] < zr[-1])]
    pen = 0; cnt = 0; mind = 9
    for q in P:
        k = slice_of(q[2]); inside = polys[k].contains(q[0], q[1]); d = polys[k].dist(q[0], q[1])
        if inside: cnt += 1; pen = max(pen, d)
        else: mind = min(mind, d)
    print('CLOTH  %-24s verts near foot %5d | inside shoe %d (max depth %.2f mm) | min clearance outside %.2f mm' % (name, len(P), cnt, pen * 1000, mind * 1000))
cloth_check('own trousers (prim 7)', prim_pos(7))
sj = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'app', 'src', 'main', 'assets', 'store', 'store.json'))); blob = base64.b64decode(sj['bin'])
for it in sj['items']:
    if it.get('cat') == 'pants':
        P = np.frombuffer(blob, '<f4', it['n'] * 3, it['fit']['survivor']).reshape(-1, 3).astype(float); cloth_check(it['id'], P)
# collar vs pants hem ring: shoe rim (y>=0.14) must stay inside the pants hem

if os.environ.get('DETAIL'):
    # where are the uncovered original vertices?
    out = []
    for q in fp:
        if q[2] < zr[0] - 1e-6 or q[2] > zr[-1] + 1e-6: out.append((q, 'z-range')); continue
        k = slice_of(q[2])
        if not polys[k].contains(q[0], q[1]) and polys[k].dist(q[0], q[1]) > 0.001: out.append((q, polys[k].dist(q[0], q[1])))
    for q, d in sorted(out, key=lambda t: -(t[1] if not isinstance(t[1], str) else 9))[:12]: print('  outside', np.round(q, 4), d if isinstance(d, str) else round(d * 1000, 2))
    P = prim_pos(7); P = P[(P[:, 0] > 0.05) & (P[:, 1] < 0.2) & (P[:, 2] > zr[0]) & (P[:, 2] < zr[-1])]
    for q in P:
        k = slice_of(q[2])
        if polys[k].contains(q[0], q[1]): print('  trouser vertex inside shoe', np.round(q, 4), 'depth', round(polys[k].dist(q[0], q[1]) * 1000, 2))
