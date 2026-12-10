#!/usr/bin/env python3
"""hair_mesh.py - BLONDE QUIFF FADE hairstyle (v78b). A shell grown out of the survivor's own scalp (skin prim 0, same FaceTune reshape as the game),
so it follows the skull exactly. Short faded sides + back (stubble -> black), longer blonde top with a swept-up quiff at the front.
The character's own hair (prim 5) is hidden while it is worn (WearCfg.hairHide). Always lower than the original hair -> a cap still fits over it.
100 % on bone 11 (head bone). build() -> pos, idx, cols (0..255), si, sw"""
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72')); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import head_lib as H, rp
CX, CZ = 0.0, -0.054
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# hairline height by azimuth (0 = front, +-180 = back): forehead, temple, above the ear (ear top 2.048), behind the ear, nape
_AZ = np.radians([0, 38, 62, 90, 112, 135, 160, 180]); _HL = np.array([2.034, 2.046, 2.058, 2.060, 2.020, 1.975, 1.945, 1.938])
def hairline(az): return np.interp(np.abs(az), _AZ, _HL)
def noise(x, y, z):
    return (np.sin(x * 310 + 1.3) * np.sin(y * 270 + .4) + np.sin(z * 290 + 2.1) * np.sin(x * 190 + y * 220 + .7) + np.sin((x + z) * 400 + y * 150)) / 3.0
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
NT = 96; _F = {}
def field():
    """polar outline of the SCALP (skin prim 0 only, hair prim 5 ignored): R[level, azimuth] around a per-level centre, dilated + smoothed"""
    if _F: return _F
    pr = H.load(); p0, i0 = pr(0); Pn = H.dense(p0, i0, 1.90, 2.2); Pn = Pn[(np.abs(Pn[:, 0]) < 0.12) & (Pn[:, 2] < 0.06)]
    ys = np.arange(1.93, 2.1135, 0.004); NY = len(ys); cen = np.zeros((NY, 2)); R = np.zeros((NY, NT))
    for j, y in enumerate(ys):
        q = Pn[np.abs(Pn[:, 1] - y) < 0.005]
        if len(q) < 8: cen[j] = cen[j - 1] if j else (CX, CZ); continue
        cen[j] = ((q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2)
        dx, dz = q[:, 0] - cen[j, 0], q[:, 2] - cen[j, 1]; a = np.arctan2(dx, -dz) % (2 * math.pi); r = np.hypot(dx, dz)
        b = (a / (2 * math.pi) * NT).astype(int) % NT
        for k in range(NT):
            m = b == k; R[j, k] = r[m].max() if m.any() else 0
    for j in range(NY):
        if R[j].max() > 0 and (R[j] == 0).any():
            nz = np.where(R[j] > 0)[0]; R[j] = np.interp(np.arange(NT), nz, R[j][nz], period=NT)
    cen = gaussian_filter1d(cen, 1.5, axis=0, mode='nearest')
    R = maximum_filter1d(R, size=5, axis=1, mode='wrap'); R = gaussian_filter1d(R, 2.0, axis=1, mode='wrap'); R = gaussian_filter1d(R, 1.0, axis=0, mode='nearest')
    for j in range(NY - 2, -1, -1): R[j] = np.maximum(R[j], R[j + 1])
    _F.update(ys=ys, cen=cen, R=R, P=Pn); return _F
def rad(th, y):
    F = field(); ys, R, cen = F['ys'], F['R'], F['cen']; y = np.clip(y, ys[0], ys[-1])
    jf = (y - ys[0]) / (ys[1] - ys[0]); j0 = int(math.floor(jf)); j1 = min(j0 + 1, len(ys) - 1); fy = jf - j0
    kf = (th % (2 * math.pi)) / (2 * math.pi) * NT; k0 = int(math.floor(kf)) % NT; k1 = (k0 + 1) % NT; fk = kf - math.floor(kf)
    r = lambda j: R[j, k0] * (1 - fk) + R[j, k1] * fk
    return r(j0) * (1 - fy) + r(j1) * fy, cen[j0] * (1 - fy) + cen[j1] * fy
def build(verbose=False):
    F = field(); ytop = F['ys'][-1]; ths = np.arange(NT) * 2 * math.pi / NT
    us = np.concatenate([np.linspace(0, 0.5, 8)[:-1], np.linspace(0.5, 0.9, 8)[:-1], np.linspace(0.9, 1.0, 6)]); rows = []; cols = []; skin_edge = []
    stub = np.array([0.26, 0.19, 0.15]); base = np.array([0.050, 0.040, 0.036]); blonde = np.array([0.62, 0.50, 0.27]); root = np.array([0.28, 0.20, 0.09])
    for u in us:
        row = []; crow = []
        for th in ths:
            a = th if th <= math.pi else th - 2 * math.pi
            hl = float(hairline(a)) + 0.0035 * math.sin(a * 23 + 0.6) * math.cos(a * 9) + 0.0025 * math.sin(a * 41); y = hl + (ytop - hl) * u; r, c = rad(th, y); d = y - hl
            fr = math.exp(-(a / 0.62) ** 2) * float(ss(2.04, 2.075, y)) * (1.0 if abs(a) < 1.2 else 0.0)
            tp = float(ss(2.045, 2.095, y))
            nz = float(noise(c[0] + r * math.sin(th), y, c[1] - r * math.cos(th)))
            t = (0.0014 + 0.0035 * float(ss(0, 0.03, d)) + 0.0085 * tp + 0.0080 * fr) * (1.0 + 0.16 * nz)
            lift = 0.012 * fr * float(ss(2.06, 2.10, y))
            rr = r + t + 0.0021
            p = np.array([c[0] + rr * math.sin(th), y + lift * 0.9 * 0 + lift, c[1] - rr * math.cos(th) - lift * 0.35])
            row.append(p)
            fade = float(ss(0.0, 0.028, d)); col = stub * (1 - fade) + base * fade
            bl = float(ss(2.058, 2.092, y)) * (0.55 + 0.45 * float(ss(-0.15, 0.02, p[2])))
            tt = float(ss(0.002, 0.016, t)); tone = blonde * (0.70 + 0.30 * tt) + root * (1 - tt) * 0.35
            col = col * (1 - bl) + tone * bl; col = col * (1.0 + 0.22 * (1 - float(ss(0.8, 1.0, u))) * math.sin(p[0] * 520 + p[2] * 260 + nz * 3)); crow.append(col)
            if u == 0: skin_edge.append(np.array([c[0] + (r - 0.0008) * math.sin(th), y, c[1] - (r - 0.0008) * math.cos(th)]))
        rows.append(row); cols.append(crow)
    top = np.mean(rows[-1], axis=0); rows[-1] = [top.copy() for _ in rows[-1]]
    from cap_mesh import Mesh
    M = Mesh(); M.grid(rows, cols, wrap=True)
    M.grid([rows[0], skin_edge], [cols[0], [stub * 0.7] * NT], wrap=True)            # skirt down onto the scalp: no see-through gap at the hairline
    pos = np.array(M.p); cl = (np.array(M.c) * 255).clip(0, 255).astype('u1'); idx = np.array(M.t, int); n = len(pos)
    si = np.tile(np.array((11, 0, 0, 0), 'u1'), (n, 1)); sw = np.tile(np.array((255, 0, 0, 0), 'u1'), (n, 1))
    if verbose: print('hair: %d vertices %d triangles' % (n, len(idx)))
    return pos.astype('f4'), idx, cl, si, sw
if __name__ == '__main__': build(True)
