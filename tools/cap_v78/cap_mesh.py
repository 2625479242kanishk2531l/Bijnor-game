#!/usr/bin/env python3
"""cap_mesh.py - RED BASEBALL CAP (v78), fitted to the survivor's own head (hair included, measured with head_lib).
Dome = polar outline of the hair (dilated + smoothed + monotonic) + clearance; lower edge follows a tilted band (front high, back low, ears free);
curved visor in front; piping on 6 panel seams; top button; front badge. 100 % on bone 11 (head bone), same as the glasses.
build() -> pos (n,3), idx (m,3), cols (n,3) 0..255, si (n,4) u1, sw (n,4) u1"""
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72'))
import head_lib as H
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

NT = 96                      # azimuth samples
CLR_OUT, CLR_IN = 0.0078, 0.0032   # outer / inner shell clearance to the hair (m)
Y_TOP_PAD = 0.0
RED = np.array([0.56, 0.05, 0.07]); RED_D = np.array([0.30, 0.025, 0.045]); WHITE = np.array([0.90, 0.89, 0.86])
BRIM_TOP = np.array([0.52, 0.05, 0.07]); BRIM_BOT = np.array([0.13, 0.10, 0.11]); LINING = np.array([0.12, 0.085, 0.09])
def yb(th): return 2.02375 + 0.0225 * np.cos(th) - 0.01125 * np.cos(2 * th)     # lower edge height (th=0 front = -z)
BRIM_L, BRIM_T, BRIM_DROOP, BRIM_SPAN = 0.090, 0.0024, 0.030, math.radians(64)

def dirv(th): return np.array([math.sin(th), 0.0, -math.cos(th)])    # th=0 -> -z (face), +th -> +x

_cache = {}
def field():
    if _cache: return _cache
    prim = H.load(); pts = []
    for i in (0, 5):
        pos, idx = prim(i); pts.append(H.dense(pos, idx, 1.84, 2.2))
    P = np.concatenate(pts); P = P[np.abs(P[:, 0]) < 0.13]
    ys = np.arange(1.975, 2.1445, 0.004); NY = len(ys)
    cen = np.zeros((NY, 2)); R = np.zeros((NY, NT))
    ths = np.arange(NT) * 2 * math.pi / NT
    for j, y in enumerate(ys):
        q = P[np.abs(P[:, 1] - y) < 0.005]
        if len(q) < 5: cen[j] = cen[j - 1] if j else (0, -0.054); R[j] = 0; continue
        cen[j] = ((q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2)
        dx, dz = q[:, 0] - cen[j, 0], q[:, 2] - cen[j, 1]
        a = np.arctan2(dx, -dz) % (2 * math.pi); r = np.hypot(dx, dz)
        b = (a / (2 * math.pi) * NT).astype(int) % NT
        for k in range(NT):
            m = b == k
            R[j, k] = r[m].max() if m.any() else 0
    # fill empty bins from neighbours, keep centres smooth
    for j in range(NY):
        if R[j].max() > 0 and (R[j] == 0).any():
            nz = np.where(R[j] > 0)[0]; R[j] = np.interp(np.arange(NT), nz, R[j][nz], period=NT)
    cen = gaussian_filter1d(cen, 1.5, axis=0, mode='nearest')
    # dilate (max filter) then smooth -> always >= hair, round and clean; monotone: lower levels never smaller than higher ones
    R = maximum_filter1d(R, size=11, axis=1, mode='wrap'); R = maximum_filter1d(R, size=5, axis=0, mode='nearest')
    R = gaussian_filter1d(R, 3.0, axis=1, mode='wrap'); R = gaussian_filter1d(R, 1.6, axis=0, mode='nearest')
    for j in range(NY - 2, -1, -1): R[j] = np.maximum(R[j], R[j + 1])
    _cache.update(ys=ys, cen=cen, R=R, P=P, ths=ths); return _cache

def rad(th, y, off):
    """outline radius + centre at azimuth th, height y (bilinear), + offset"""
    F = field(); ys, R, cen = F['ys'], F['R'], F['cen']
    y = np.clip(y, ys[0], ys[-1]); jf = (y - ys[0]) / (ys[1] - ys[0]); j0 = int(math.floor(jf)); j1 = min(j0 + 1, len(ys) - 1); fy = jf - j0
    kf = (th % (2 * math.pi)) / (2 * math.pi) * NT; k0 = int(math.floor(kf)) % NT; k1 = (k0 + 1) % NT; fk = kf - math.floor(kf)
    r = lambda j: R[j, k0] * (1 - fk) + R[j, k1] * fk
    rr = r(j0) * (1 - fy) + r(j1) * fy; c = cen[j0] * (1 - fy) + cen[j1] * fy
    return rr + off, c

class Mesh:
    def __init__(s): s.p = []; s.c = []; s.t = []
    def v(s, p, c): s.p.append(np.asarray(p, float)); s.c.append(np.asarray(c, float)); return len(s.p) - 1
    def grid(s, P, C, wrap=False, flip=False):
        """P[rows][cols] points, C colours -> quads (own vertices)"""
        nr, nc = len(P), len(P[0]); ids = [[s.v(P[i][k], C[i][k]) for k in range(nc)] for i in range(nr)]
        for i in range(nr - 1):
            for k in range(nc if wrap else nc - 1):
                k2 = (k + 1) % nc; a, b, c, d = ids[i][k], ids[i][k2], ids[i + 1][k2], ids[i + 1][k]
                s.t += ([(a, c, b), (a, d, c)] if flip else [(a, b, c), (a, c, d)])

def dome_pt(th, u, off):
    y0 = yb(th); ytop = field()['ys'][-1] + 0.0
    y = y0 + (ytop - y0) * u; r, c = rad(th, y, off)
    d = dirv(th); sq = 1.0
    return np.array([c[0] + r * d[0], y, c[1] + r * d[2]]), r

def build(verbose=False):
    F = field(); M = Mesh(); ths = np.arange(NT) * 2 * math.pi / NT
    NU = 22; us = np.concatenate([np.linspace(0, 0.5, 9)[:-1], np.linspace(0.5, 0.92, 9)[:-1], np.linspace(0.92, 1.0, 6)])
    NU = len(us); ytop = F['ys'][-1]
    # --- outer shell: rows go up; at u=1 each ring is shrunk to a point by a smooth cap (so the apex is closed)
    def shell(off, shrink_to_apex=True):
        rows = []
        for u in us:
            row = []
            for th in ths:
                p, r = dome_pt(th, u, off); row.append(p)
            rows.append(row)
        # close the top: collapse the last row onto its centre
        top = np.mean(rows[-1], axis=0)
        rows[-1] = [top + (p - top) * 0.0 for p in rows[-1]]
        return rows
    out = shell(CLR_OUT); inn = shell(CLR_IN)
    # outer colours: red, slightly darker towards the bottom edge (ambient look)
    C_out = [[RED * (0.92 + 0.10 * min(1, u * 2)) for th in ths] for u in us]
    M.grid(out, C_out, wrap=True)                          # outward normals follow winding; shader is double sided anyway
    M.grid(inn, [[LINING] * NT for _ in us], wrap=True, flip=True)
    # rolled lower edge: ring strip outer bottom -> inner bottom (dark)
    M.grid([out[0], inn[0]], [[RED_D] * NT, [LINING] * NT], wrap=True)
    # --- seam piping (6 seams, raised 2.2 mm, 2.8 mm wide)
    for k in range(6):
        sth = math.radians(60 * k)
        rowL, rowR = [], []
        for u in us[:-1]:
            p, r = dome_pt(sth, u, CLR_OUT + 0.0022); t = np.array([math.cos(sth), 0, math.sin(sth)])
            rowL.append(p - t * 0.0014); rowR.append(p + t * 0.0014)
        M.grid([[a_, b_] for a_, b_ in zip(rowL, rowR)], [[RED_D, RED_D] for _ in rowL])
    # --- top button
    ctop = np.mean(out[-1], axis=0); rb = 0.0072; rings = []; cols = []
    for a_ in np.linspace(0, math.pi / 2, 5):
        r = rb * math.cos(a_); y = rb * 0.75 * math.sin(a_) - 0.0012
        rings.append([ctop + np.array([r * math.cos(t), y, r * math.sin(t)]) for t in np.arange(16) * 2 * math.pi / 16]); cols.append([RED_D * 1.4] * 16)
    M.grid(rings, cols, wrap=True, flip=True)
    # --- front badge: solid white oval + red 5-point star, both ABOVE the centre seam piping (3.0 / 3.6 mm)
    HDOME = ytop - yb(0.0); RF = 0.115
    def onshell(X, V, lift): return dome_pt(X / RF, 0.36 + V / HDOME, CLR_OUT + lift)[0]
    n = 24; rows = [[onshell(0.0, 0.0, 0.0030)] * n]
    for f_ in (0.5, 1.0): rows.append([onshell(0.027 * f_ * math.cos(t), 0.020 * f_ * math.sin(t), 0.0030) for t in np.arange(n) * 2 * math.pi / n])
    M.grid(rows, [[WHITE] * n for _ in rows], wrap=True)
    star = [(0.0125 if i_ % 2 == 0 else 0.0050) for i_ in range(10)]
    pts = [onshell(star[i_] * math.sin(i_ * math.pi / 5), star[i_] * math.cos(i_ * math.pi / 5) * 0.8, 0.0036) for i_ in range(10)]
    c0 = M.v(onshell(0, 0, 0.0036), RED); ids = [M.v(p_, RED) for p_ in pts]
    for i_ in range(10): M.t.append((c0, ids[i_], ids[(i_ + 1) % 10]))
    # --- visor: curved plate, tapers to nothing at both ends (no step), rounded front, droops more at the sides
    NB = 33; NL = 14; phis = np.linspace(-1, 1, NB); ls = np.linspace(0, 1, NL)
    top = [[None] * NB for _ in range(NL)]; bot = [[None] * NB for _ in range(NL)]
    for i_, ph in enumerate(phis):
        th = ph * BRIM_SPAN; cph = math.cos(ph * math.pi / 2); f = max(cph, 0.0) ** 0.62
        base, r = dome_pt(th, 0.05, CLR_OUT - 0.004); d = dirv(th)
        dd = d * 0.5 + np.array([0, 0, -1.0]) * 0.5; dd /= np.linalg.norm(dd)
        thick = max(BRIM_T * max(cph, 0.0) ** 0.5, 0.0006)
        for j, l in enumerate(ls):
            q = base + dd * (BRIM_L * f * l + 0.0045 * f)
            q[1] -= BRIM_DROOP * (l ** 1.35) * (0.45 + 0.55 * f) + 0.016 * (ph ** 2) * l * f
            top[j][i_] = q + np.array([0, thick * 0.5, 0]); bot[j][i_] = q - np.array([0, thick * 0.5, 0])
    M.grid(top, [[BRIM_TOP * (0.92 + 0.10 * j / NL)] * NB for j in range(NL)], flip=True)
    M.grid(bot, [[BRIM_BOT] * NB for j in range(NL)])
    M.grid([top[-1], bot[-1]], [[BRIM_TOP * 0.75] * NB, [BRIM_BOT] * NB])
    M.grid([[top[j][0] for j in range(NL)], [bot[j][0] for j in range(NL)]], [[BRIM_TOP * 0.75] * NL, [BRIM_BOT] * NL])
    M.grid([[top[j][-1] for j in range(NL)], [bot[j][-1] for j in range(NL)]], [[BRIM_TOP * 0.75] * NL, [BRIM_BOT] * NL], flip=True)
    pos = np.array(M.p); cols = (np.array(M.c) * 255).clip(0, 255); idx = np.array(M.t, int)
    n = len(pos); si = np.tile(np.array((11, 0, 0, 0), 'u1'), (n, 1)); sw = np.tile(np.array((255, 0, 0, 0), 'u1'), (n, 1))
    if verbose: print('cap: %d vertices %d triangles' % (n, len(idx)))
    return pos.astype('f4'), idx, cols.astype('u1'), si, sw
if __name__ == '__main__': build(True)
