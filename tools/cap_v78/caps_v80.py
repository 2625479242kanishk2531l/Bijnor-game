#!/usr/bin/env python3
"""caps_v80.py - THREE DIFFERENT CAPS fitted to the survivor's own head (hair included, measured with head_lib):
  RED BASEBALL CAP  - structured round crown, 6 panels, star badge, long curved visor
  BROWN FLAT CAP    - low wide 8-panel newsboy cap: tight band, crown balloons outwards + sags forward, short stiff brim, tweed weave
  GREY WOOL BEANIE  - slouchy knit beanie: folded cuff low on the forehead, crown slumps backwards, pom-pom
Method: polar outline of head+hair (dilated + smoothed) + clearance; crown = superellipse closing ABOVE the highest hair level. 100 % on bone 11.
build(style, verbose) -> pos f4, idx, cols u8, si, sw"""
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72'))
import head_lib as H
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from cap_mesh import Mesh, dirv
NT = 96; A = np.array
def ss(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
STYLES = {
 'red_baseball': dict(id='cap_red_baseball', name='RED BASEBALL CAP', price=299, clr_in=0.0026, clr_out=0.0068, p=2.3, lower=0.0, band=0.0, bulge=0.0, shift=0.0, tipx=0.0,
        crown=A([.56, .05, .07]), crown_d=A([.30, .025, .045]), seam=A([.30, .025, .045]), lining=A([.12, .085, .09]), panels=6, weave=0.0, badge='star', pom=0.0, cuff=0.0,
        brim=dict(L=.100, droop=.030, span=52, curve=.016, thick=.0026, fexp=1.1, top=A([.52, .05, .07]), bot=A([.13, .10, .11]))),
 'brown_flat': dict(id='cap_brown_flat', name='BROWN FLAT CAP', price=349, clr_in=0.0026, clr_out=0.0070, p=3.2, lower=0.0, band=0.020, bulge=0.026, shift=-0.016, tipx=0.0,
        crown=A([.40, .27, .16]), crown_d=A([.27, .17, .09]), seam=A([.22, .14, .08]), lining=A([.14, .10, .07]), panels=8, weave=0.16, badge=None, pom=0.0, cuff=0.0,
        brim=dict(L=.050, droop=.014, span=58, curve=.006, thick=.0034, fexp=0.8, top=A([.25, .16, .09]), bot=A([.12, .08, .05]))),
 'grey_beanie': dict(id='cap_grey_beanie', name='GREY WOOL BEANIE', price=249, clr_in=0.0020, clr_out=0.0062, p=2.0, lower=-0.017, band=0.034, bulge=0.026, shift=0.020, tipx=0.012,
        crown=A([.50, .51, .55]), crown_d=A([.17, .18, .23]), seam=A([.30, .31, .33]), lining=A([.20, .20, .21]), panels=0, weave=0.0, badge=None, pom=0.026, cuff=0.034, brim=None),
}
FILT = dict(az=7, y=3, sm_az=2.4, sm_y=1.2)
_cache = {}
def field():
    if _cache: return _cache
    prim = H.load(); pts = []
    for i in (0, 5):
        pos, idx = prim(i); pts.append(H.dense(pos, idx, 1.84, 2.25))
    P = np.concatenate(pts); P = P[np.abs(P[:, 0]) < 0.13]
    ys = np.arange(1.975, float(P[:, 1].max()) + 0.002, 0.004); NY = len(ys); cen = np.zeros((NY, 2)); R = np.zeros((NY, NT))
    for j, y in enumerate(ys):
        q = P[np.abs(P[:, 1] - y) < 0.005]
        if len(q) < 5: cen[j] = cen[j - 1] if j else (0, -0.054); R[j] = 0; continue
        cen[j] = ((q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2)
        dx, dz = q[:, 0] - cen[j, 0], q[:, 2] - cen[j, 1]; a = np.arctan2(dx, -dz) % (2 * math.pi); r = np.hypot(dx, dz); b = (a / (2 * math.pi) * NT).astype(int) % NT
        for k in range(NT):
            m = b == k; R[j, k] = r[m].max() if m.any() else 0
    for j in range(NY):
        if R[j].max() > 0 and (R[j] == 0).any():
            nz = np.where(R[j] > 0)[0]; R[j] = np.interp(np.arange(NT), nz, R[j][nz], period=NT)
    cen = gaussian_filter1d(cen, 1.5, axis=0, mode='nearest')
    R = maximum_filter1d(R, size=FILT['az'], axis=1, mode='wrap'); R = maximum_filter1d(R, size=FILT['y'], axis=0, mode='nearest')
    R = gaussian_filter1d(R, FILT['sm_az'], axis=1, mode='wrap'); R = gaussian_filter1d(R, FILT['sm_y'], axis=0, mode='nearest')
    for j in range(len(ys) - 2, -1, -1): R[j] = np.maximum(R[j], R[j + 1])
    _cache.update(ys=ys, cen=cen, R=R, P=P, YS=2.05, B={}); return _cache
def Bfor(p, extra=0.0):
    """common crown height so the INNER superellipse stays >= 1 mm above every hair level (extra = additional radial room of the style)"""
    F = field(); key = (p, round(extra, 4))
    if key in F['B']: return F['B'][key]
    ys, R = F['ys'], F['R']; jS = int(round((F['YS'] - ys[0]) / 0.004)); B = 0.05
    for j in range(jS + 1, len(ys)):
        for k in range(NT):
            a = R[jS, k] + 0.0026 + extra; m = R[j, k] + 0.0010
            if m >= a: continue
            B = max(B, (ys[j] - ys[jS]) / (1 - (m / a) ** p) ** (1.0 / p))
    F['B'][key] = B; return B
def rad(th, y, off=0.0):
    F = field(); ys, R, cen = F['ys'], F['R'], F['cen']
    y = np.clip(y, ys[0], ys[-1]); jf = (y - ys[0]) / (ys[1] - ys[0]); j0 = int(math.floor(jf)); j1 = min(j0 + 1, len(ys) - 1); fy = jf - j0
    kf = (th % (2 * math.pi)) / (2 * math.pi) * NT; k0 = int(math.floor(kf)) % NT; k1 = (k0 + 1) % NT; fk = kf - math.floor(kf)
    r = lambda j: R[j, k0] * (1 - fk) + R[j, k1] * fk
    return r(j0) * (1 - fy) + r(j1) * fy + off, cen[j0] * (1 - fy) + cen[j1] * fy
def yb(th, lower=0.0): return 2.02375 + 0.0225 * np.cos(th) - 0.01125 * np.cos(2 * th) + lower
def extras(st, y):
    """style shaping by absolute height: radial bulge + z shift (+ = back); ramps from the band top up to the crown level YS, full strength above it"""
    t = ss(2.0 + st['lower'] + st['band'], 2.051, y) if st['bulge'] > 0 else 0.0
    return st['bulge'] * t, st['shift'] * t
def dome_pt(th, u, off, st):
    """u 0..1 lower edge -> level YS (follows head); u 1..2 superellipse closing above"""
    F = field(); YS = F['YS']; y0 = yb(th, st['lower']); p = st['p']; d = dirv(th)
    if u <= 1.0:
        y = y0 + (YS - y0) * u; r, c = rad(th, y, off); e, sz = extras(st, y); r = r + e; c = c + A([0, sz])
    else:
        s = u - 1.0; r0, c = rad(th, YS, off); e, sz = extras(st, YS); B = Bfor(p, max(0.0, st['bulge'] - abs(st['shift']))) + off * 0.8 + st['tipx'] * s * s
        y = YS + B * s; r = (r0 + e) * max(0.0, 1 - s ** p) ** (1.0 / p); c = c + A([0, sz])
    return A([c[0] + r * d[0], y, c[1] + r * d[1 - 1 + 2]]) if False else A([c[0] + r * d[0], y, c[1] + r * d[2]])
def dome_y(th, y, off, st):
    F = field(); YS = F['YS']; y0 = yb(th, st['lower'])
    if y <= YS: return dome_pt(th, (y - y0) / (YS - y0), off, st)
    B = Bfor(st['p'], max(0.0, st['bulge'] - abs(st['shift']))) + off * 0.8; s = min(1.0, (y - YS) / B); return dome_pt(th, 1.0 + s, off, st)
def sphere(M, c, r, col, nu=8, nv=14, col2=None):
    rings = []; cols = []
    for a_ in np.linspace(-math.pi / 2, math.pi / 2, nu):
        rr = r * math.cos(a_); y = r * math.sin(a_); rings.append([c + A([rr * math.cos(t), y, rr * math.sin(t)]) for t in np.arange(nv) * 2 * math.pi / nv])
        cols.append([(col if (k % 2 == 0 or col2 is None) else col2) * (0.8 + 0.2 * (a_ + math.pi / 2) / math.pi) for k in range(nv)])
    M.grid(rings, cols, wrap=True, flip=True)
def build(style, verbose=False):
    st = STYLES[style]; M = Mesh(); ths = np.arange(NT) * 2 * math.pi / NT; F = field(); YS = F['YS']
    us = np.concatenate([np.linspace(0, 0.5, 7)[:-1], np.linspace(0.5, 1.0, 6)[:-1], 1.0 + np.linspace(0, 1, 15) ** 0.9]); OUT, INN = st['clr_out'], st['clr_in']
    out = [[dome_pt(th, u, OUT, st) for th in ths] for u in us]; inn = [[dome_pt(th, u, INN, st) for th in ths] for u in us]
    apex_o = np.mean(out[-1], axis=0); apex_i = np.mean(inn[-1], axis=0)
    out[-1] = [apex_o.copy() for _ in ths]; inn[-1] = [apex_i.copy() for _ in ths]
    C_out = [[st['crown'] * (0.92 + 0.10 * min(1, u * 2)) for _ in ths] for u in us]
    if st['weave'] > 0:     # tweed: small woven checker + darker leather-like band
        for iu, u in enumerate(us):
            for k in range(NT):
                f = 1.0 - st['weave'] * (((k // 2) + iu) % 2); C_out[iu][k] = C_out[iu][k] * f
                th = ths[k]; hh = out[iu][k][1] - yb(th, st['lower'])
                if hh < st['band'] and u <= 1.0: C_out[iu][k] = st['crown_d'] * (0.9 + 0.1 * (k % 2))
    if st['cuff'] > 0:      # beanie: ribbed knit crown + thicker folded cuff
        for iu, u in enumerate(us):
            for k in range(NT):
                C_out[iu][k] = st['crown'] * (0.92 + 0.10 * min(1, u)) * (1.0 if (k % 2 == 0) else 0.86)
                th = ths[k]; y0 = yb(th, st['lower']); hgt = out[iu][k][1] - y0
                if hgt <= st['cuff'] + 1e-6 and u <= 1.0:
                    d = dirv(th); f = math.sin(math.pi * min(1.0, hgt / st['cuff'])) ** 0.7
                    out[iu][k] = out[iu][k] + A([d[0], 0, d[2]]) * 0.0040 * f
                    cc = st['crown_d'] * (1.35 if (k % 4 < 2) else 1.0); w = ss(0.0, 0.008, st['cuff'] - hgt)
                    C_out[iu][k] = C_out[iu][k] * (1 - w) + cc * w
    M.grid(out, C_out, wrap=True)
    M.grid(inn, [[st['lining']] * NT for _ in us], wrap=True, flip=True)
    M.grid([out[0], inn[0]], [[st['crown_d']] * NT, [st['lining']] * NT], wrap=True)
    for k in range(st['panels']):
        sth = math.radians(360.0 / st['panels'] * k); rowL, rowR = [], []
        for u in us[:-3]:
            pnt = dome_pt(sth, u, OUT + 0.0022, st); t = A([math.cos(sth), 0, math.sin(sth)]); rowL.append(pnt - t * 0.0014); rowR.append(pnt + t * 0.0014)
        M.grid([[a_, b_] for a_, b_ in zip(rowL, rowR)], [[st['seam'], st['seam']] for _ in rowL])
    if st['pom'] > 0:       # pom-pom
        sphere(M, apex_o + A([0, st['pom'] * 0.55, 0]), st['pom'], A([.80, .81, .86]), 8, 16, A([.68, .69, .74]))
    else:                   # top button
        rb = 0.0068; rings = []; cols = []
        for a_ in np.linspace(0, math.pi / 2, 5):
            r = rb * math.cos(a_); y = rb * 0.75 * math.sin(a_) - 0.0012
            rings.append([apex_o + A([r * math.cos(t), y, r * math.sin(t)]) for t in np.arange(16) * 2 * math.pi / 16]); cols.append([st['crown_d'] * 1.4 + 0.04] * 16)
        M.grid(rings, cols, wrap=True, flip=True)
    if st['badge'] == 'star':
        RF = 0.115; WHITE = A([.90, .89, .86]); RED = A([.56, .05, .07]); n = 24
        def onshell(X, V, lift): return dome_y(X / RF, 2.088 + V, OUT + lift, st)
        rows = [[onshell(0, 0, 0.0030)] * n]
        for f_ in (0.5, 1.0): rows.append([onshell(0.027 * f_ * math.cos(t), 0.020 * f_ * math.sin(t), 0.0030) for t in np.arange(n) * 2 * math.pi / n])
        M.grid(rows, [[WHITE] * n for _ in rows], wrap=True)
        sr = [(0.0125 if i_ % 2 == 0 else 0.0050) for i_ in range(10)]
        pts = [onshell(sr[i_] * math.sin(i_ * math.pi / 5), sr[i_] * math.cos(i_ * math.pi / 5) * 0.8, 0.0036) for i_ in range(10)]
        c0 = M.v(onshell(0, 0, 0.0036), RED); ids = [M.v(p_, RED) for p_ in pts]
        for i_ in range(10): M.t.append((c0, ids[i_], ids[(i_ + 1) % 10]))
    if st['brim']:
        b = st['brim']; NB = 33; NL = 14; phis = np.linspace(-1, 1, NB); ls = np.linspace(0, 1, NL)
        top = [[None] * NB for _ in range(NL)]; bot = [[None] * NB for _ in range(NL)]
        for i_, ph in enumerate(phis):
            th = ph * math.radians(b['span']); cph = math.cos(ph * math.pi / 2); f = max(cph, 0.0) ** b['fexp']
            base = dome_pt(th, 0.05, OUT - 0.004, st); d = dirv(th); dd = d * 0.5 + A([0, 0, -1.0]) * 0.5; dd /= np.linalg.norm(dd)
            thick = max(b['thick'] * max(cph, 0.0) ** 0.5, 0.0006)
            for j, l in enumerate(ls):
                q = base + dd * (b['L'] * f * l + 0.0045 * f)
                q[1] -= b['droop'] * (l ** 1.35) * (0.45 + 0.55 * f) + b['curve'] * (ph ** 2) * l * f
                top[j][i_] = q + A([0, thick * 0.5, 0]); bot[j][i_] = q - A([0, thick * 0.5, 0])
        BT, BB = b['top'], b['bot']
        M.grid(top, [[BT * (0.92 + 0.10 * j / NL)] * NB for j in range(NL)], flip=True); M.grid(bot, [[BB] * NB for j in range(NL)])
        M.grid([top[-1], bot[-1]], [[BT * 0.75] * NB, [BB] * NB])
        M.grid([[top[j][0] for j in range(NL)], [bot[j][0] for j in range(NL)]], [[BT * 0.75] * NL, [BB] * NL])
        M.grid([[top[j][-1] for j in range(NL)], [bot[j][-1] for j in range(NL)]], [[BT * 0.75] * NL, [BB] * NL], flip=True)
    pos = np.array(M.p); cols = (np.array(M.c) * 255).clip(0, 255); idx = np.array(M.t, int); n = len(pos)
    si = np.tile(A((11, 0, 0, 0), 'u1'), (n, 1)); sw = np.tile(A((255, 0, 0, 0), 'u1'), (n, 1))
    # inner shell rows are returned for the verifier (not part of the item)
    build.last_inner = (inn, us)
    if verbose: print('%s: %d vertices %d triangles' % (style, n, len(idx)))
    return pos.astype('f4'), idx, cols.astype('u1'), si, sw
if __name__ == '__main__':
    for s in STYLES: build(s, True)
