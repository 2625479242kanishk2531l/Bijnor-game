#!/usr/bin/env python3
"""glasses_mesh.py - builds the BLACK WAYFARER SHADES (v72) and fits them to the survivor's own face.
Everything is measured from the character's head (head_lib.py): the frame follows the brow / cheek / eye depth, the lens centres sit on the
eyes, the arms ride over the temple (skin or hair, whichever is further out) and over the top of the ear, the pads touch the sides of the nose.
All vertices are 100 % weighted to bone 0 ('body' - the head has no bone of its own in this rig), so the glasses move with every animation.
build() -> pos (n,3) f4, idx (m,3) int, cols (n,3) 0..255, si (n,4) u1, sw (n,4) u1"""
import math, numpy as np
from scipy.optimize import linprog
import head_lib as H

# ---------------------------------------------------------------- design numbers (metres, character space; face looks to -z)
EYE_Y = 1.972          # eye centre height (measured: prim 1)
EYE_X = 0.0385         # lens centre (eye ball centre is 0.033; a little wider so the frame clears the nose)
LW, LH = 0.0275, 0.0205 # lens half width / half height
RIM_SIDE, RIM_TOP, RIM_BOT = 0.0055, 0.0075, 0.0036   # frame thickness (wayfarer: thick brow line)
DEPTH = 0.0075         # frame depth (z)
CLEAR = 0.0060         # frame back <-> face (brow / cheek) clearance
TILT = 0.20            # pantoscopic tilt: the bottom of the frame is closer to the face (dz per dy)
N = 48                 # points per outline
ARM_T, ARM_H = 0.0036, 0.0062   # temple arm cross section (x, y)
BONE0 = (11, 0, 0, 0); W0 = (255, 0, 0, 0)   # bone 11 = the head bone (turns / nods with headYaw / headPitch)
# ---- v73: the shape numbers below are the BLACK WAYFARER defaults; use('gold_aviator' | 'red_round') swaps them (see STYLES at the end of the colour section)
TAPER = 0.0            # lens outline: x scale = 1 + TAPER * (y / half height)  -> >0 = wider at the top (teardrop / aviator)
SHEAR_K = 0.0032       # outer corner of the lens sits higher by SHEAR_K * (x / LW)
LH_EXTRA = 0.0         # extra lens height below the eye line (aviator)
N_IN, N_OUT = 3.4, 3.0 # superellipse exponent of the lens hole / the outer rim (2.0 = circle)
BR_TOP, BR_THK, BR_ARCH, BR_HALF = 1.9918, 0.0078, 0.0030, 0.0075   # bridge bar: top height, thickness, arch, half length
HINGE_DY = None        # None = old wayfarer values (arm starts at y 1.9832, x = rim outer), else (dy above the outer-most rim point)
PAD = (0.0132, 0.0132, 0.0150, 0.0150) # nose pads: x where the pad leaves the frame (top, bottom edge), x where it touches the nose (top, bottom edge)
PAD_COL = (0.60, 0.62, 0.66); HINGE_COL = (0.62, 0.64, 0.67)

class Mesh:
    def __init__(s): s.p = []; s.c = []; s.t = []; s.tag = []
    def v(s, p, c, tag='f'):
        s.p.append(p); s.c.append(c); s.tag.append(tag); return len(s.p) - 1
    def strip(s, A, B, cA, cB, closed=True, tag='f'):
        """two rings of equal length -> quads with their OWN vertices (hard edge)"""
        n = len(A); ia = [s.v(A[i], cA[i], tag) for i in range(n)]; ib = [s.v(B[i], cB[i], tag) for i in range(n)]
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            j = (i + 1) % n
            s.t += [(ia[i], ia[j], ib[j]), (ia[i], ib[j], ib[i])]
    def quad(s, P, C, tag='f'):
        i = [s.v(P[k], C[k], tag) for k in range(4)]; s.t += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]
    def fan(s, c0, cc, ring, cr, tag='f'):
        i0 = s.v(c0, cc, tag); ir = [s.v(ring[k], cr[k], tag) for k in range(len(ring))]
        for k in range(len(ring)): s.t.append((i0, ir[k], ir[(k + 1) % len(ring)]))

def superell(th, w, h_top, h_bot, n):
    c, s_ = math.cos(th), math.sin(th)
    x = w * math.copysign(abs(c) ** (2.0 / n), c)
    y = (h_top if s_ >= 0 else h_bot) * math.copysign(abs(s_) ** (2.0 / n), s_)
    if TAPER: x *= 1.0 + TAPER * (y / (h_top if y >= 0 else h_bot))
    return x, y

def region_points():
    """sample points (|x|, y) that the frame really covers: the outer outline of one rim + the bridge bar (the nose region below the bridge is NOT part of the frame)"""
    from matplotlib.path import Path
    ths = np.linspace(0, 2 * math.pi, 120, endpoint=False); poly = []
    for th in ths:
        xo, yl = superell(th, LW + RIM_SIDE, LH + RIM_TOP, LH + LH_EXTRA + RIM_BOT, N_OUT); poly.append((EYE_X + xo, EYE_Y + yl + SHEAR_K * (xo / LW)))
    pa = Path(np.array(poly)); pts = []
    for x in np.arange(0.0, 0.0801, 0.0025):
        for y in np.arange(1.930, 2.0151, 0.002):
            if pa.contains_point((x, y)) or (x <= BR_HALF + 0.0010 and BR_TOP - BR_THK - 0.0005 <= y <= BR_TOP + 0.0002): pts.append((x, y))
    return pts

class Fit:
    """z of the BACK face of the frame as a function of (|x|, y): a(|x|) + TILT*(EYE_Y - y), a = smooth convex curve under all face points the frame covers."""
    def __init__(s, face):
        s.D = H.Depth(face)
        xs = np.arange(0.0, 0.0801, 0.0025); byx = {}
        for (x, y) in region_points():
            d = s.D.front(x, y, 0.004)
            if np.isnan(d): continue
            b = d - CLEAR - TILT * (EYE_Y - y); k = round(x / 0.0025)
            byx[k] = min(byx.get(k, 9), b)
        ks = sorted(byx); xk = np.array([k * 0.0025 for k in ks]); raw = np.array([byx[k] for k in ks])
        s.xs = xk; s.raw = raw
        A = np.stack([np.ones_like(xk), xk ** 2, xk ** 4, xk ** 6], 1)
        res = linprog(c=-A.sum(0), A_ub=A, b_ub=raw, bounds=[(None, None)] * 4)
        s.coef = res.x
    def a(s, x):
        x = abs(x); return s.coef[0] + s.coef[1] * x ** 2 + s.coef[2] * x ** 4 + s.coef[3] * x ** 6
    def zb(s, x, y): return s.a(x) + TILT * (EYE_Y - y)          # back face
    def zf(s, x, y): return s.zb(x, y) - DEPTH                    # front face

def _frame_wayfarer(y, top_front=False):
    g = 0.045 + 0.10 * np.clip((y - EYE_Y) / 0.03, -0.5, 1.0)
    c = np.array([g, g + 0.003, g + 0.012])
    if top_front: c = np.array([0.018, 0.055, 0.19]) * (0.8 + 0.8 * np.clip((y - 1.985) / 0.02, 0, 1))
    return np.clip(c, 0, 1) * 255

def _lens_wayfarer(xo, y):
    t = np.clip((y - (EYE_Y - LH)) / (2 * LH), 0, 1)                 # 0 bottom .. 1 top
    base = np.array([0.012, 0.016, 0.030]) * (1 - t) + np.array([0.115, 0.150, 0.235]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.006) / 0.0085) ** 2) * 0.20
    return np.clip(base + np.array([0.7, 0.85, 1.0]) * streak, 0, 1) * 255

# ---- v73 GOLD AVIATOR: polished gold wire frame, warm amber -> orange gradient lens with a bright sun streak
def _frame_gold(y, top_front=False):
    k = 0.62 + 0.40 * np.clip((y - (EYE_Y - 0.02)) / 0.04, 0, 1)      # darker at the bottom, bright gold at the top
    c = np.array([0.82, 0.58, 0.15]) * k
    if top_front: c = c * 1.10 + np.array([0.03, 0.02, 0.0])
    return np.clip(c, 0, 1) * 255

def _lens_amber(xo, y):
    t = np.clip((y - (EYE_Y - LH - LH_EXTRA)) / (2 * LH + LH_EXTRA), 0, 1)
    base = np.array([0.30, 0.095, 0.010]) * (1 - t) + np.array([0.93, 0.50, 0.060]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.004) / 0.0080) ** 2) * 0.30
    return np.clip(base + np.array([1.0, 0.85, 0.45]) * streak, 0, 1) * 255

# ---- v73 RED ROUND MIRROR: glossy crimson sport frame, cyan / teal mirror lens
def _frame_red(y, top_front=False):
    k = 0.72 + 0.50 * np.clip((y - (EYE_Y - 0.025)) / 0.05, 0, 1)
    c = np.array([0.80, 0.045, 0.060]) * k
    if top_front: c = c * 1.10 + np.array([0.05, 0.0, 0.0])
    return np.clip(c, 0, 1) * 255

def _lens_mirror(xo, y):
    t = np.clip((y - (EYE_Y - LH)) / (2 * LH), 0, 1)
    base = np.array([0.020, 0.30, 0.42]) * (1 - t) + np.array([0.20, 0.80, 0.88]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.005) / 0.0075) ** 2) * 0.35
    return np.clip(base + np.array([0.85, 1.0, 1.0]) * streak, 0, 1) * 255

# ---- v74 PINK SQUARE: clean white square frame, pink -> purple gradient lens
def _frame_white(y, top_front=False):
    k = 0.80 + 0.22 * np.clip((y - (EYE_Y - 0.025)) / 0.05, 0, 1)
    c = np.array([0.90, 0.90, 0.93]) * k
    if top_front: c = c * 1.05
    return np.clip(c, 0, 1) * 255

def _lens_pink(xo, y):
    t = np.clip((y - (EYE_Y - LH)) / (2 * LH), 0, 1)
    base = np.array([0.33, 0.04, 0.34]) * (1 - t) + np.array([0.92, 0.30, 0.72]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.005) / 0.0080) ** 2) * 0.30
    return np.clip(base + np.array([1.0, 0.8, 1.0]) * streak, 0, 1) * 255

# ---- v75 BLUE CAT-EYE: glossy royal-blue frame with raised outer corners, lime-green gradient lens
def _frame_blue(y, top_front=False):
    k = 0.70 + 0.50 * np.clip((y - (EYE_Y - 0.025)) / 0.055, 0, 1)
    c = np.array([0.06, 0.25, 0.90]) * k
    if top_front: c = c * 1.10 + np.array([0.0, 0.03, 0.06])
    return np.clip(c, 0, 1) * 255

def _lens_lime(xo, y):
    t = np.clip((y - (EYE_Y - LH)) / (2 * LH), 0, 1)
    base = np.array([0.05, 0.28, 0.04]) * (1 - t) + np.array([0.60, 0.92, 0.18]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.005) / 0.0080) ** 2) * 0.30
    return np.clip(base + np.array([0.9, 1.0, 0.7]) * streak, 0, 1) * 255

# ---- v76 SILVER SLIM: polished chrome thin frame, short wide rectangular lens, violet -> deep purple gradient
def _frame_silver(y, top_front=False):
    k = 0.70 + 0.40 * np.clip((y - (EYE_Y - 0.02)) / 0.04, 0, 1)
    c = np.array([0.80, 0.82, 0.88]) * k
    if top_front: c = c * 1.06
    return np.clip(c, 0, 1) * 255

def _lens_violet(xo, y):
    t = np.clip((y - (EYE_Y - LH)) / (2 * LH), 0, 1)
    base = np.array([0.10, 0.02, 0.26]) * (1 - t) + np.array([0.52, 0.28, 0.92]) * t
    streak = np.exp(-(((xo * 1.0 + (y - EYE_Y) * 0.9) - 0.006) / 0.0080) ** 2) * 0.30
    return np.clip(base + np.array([0.8, 0.8, 1.0]) * streak, 0, 1) * 255

_DEFAULTS = {k: globals()[k] for k in ('EYE_Y', 'EYE_X', 'LW', 'LH', 'RIM_SIDE', 'RIM_TOP', 'RIM_BOT', 'DEPTH', 'CLEAR', 'TILT', 'ARM_T', 'ARM_H', 'TAPER', 'SHEAR_K', 'LH_EXTRA',
                                       'N_IN', 'N_OUT', 'BR_TOP', 'BR_THK', 'BR_ARCH', 'BR_HALF', 'HINGE_DY', 'PAD', 'PAD_COL', 'HINGE_COL')}
STYLES = {
    'black_wayfarer': dict(frame=_frame_wayfarer, lens=_lens_wayfarer),
    'gold_aviator': dict(frame=_frame_gold, lens=_lens_amber, LW=0.0285, LH=0.0235, LH_EXTRA=0.0055, RIM_SIDE=0.0024, RIM_TOP=0.0026, RIM_BOT=0.0024, DEPTH=0.0050,
                         TAPER=0.20, SHEAR_K=0.0, N_IN=2.35, N_OUT=2.35, ARM_T=0.0030, ARM_H=0.0044,
                         BR_TOP=1.9895, BR_THK=0.0036, BR_ARCH=0.0028, BR_HALF=0.0102, HINGE_DY=0.0030, PAD=(0.0107, 0.0169, 0.0150, 0.0150), PAD_COL=(0.78, 0.62, 0.24), HINGE_COL=(0.70, 0.52, 0.16)),
    'red_round': dict(frame=_frame_red, lens=_lens_mirror, LW=0.0245, LH=0.0245, RIM_SIDE=0.0034, RIM_TOP=0.0034, RIM_BOT=0.0034, DEPTH=0.0068,
                      SHEAR_K=0.0, N_IN=2.0, N_OUT=2.0, ARM_T=0.0040, ARM_H=0.0056,
                      BR_TOP=1.9815, BR_THK=0.0046, BR_ARCH=0.0020, BR_HALF=0.0140, HINGE_DY=0.0030, PAD=(0.0134, 0.0208, 0.0150, 0.0150), PAD_COL=(0.62, 0.62, 0.66), HINGE_COL=(0.78, 0.78, 0.82)),
    'pink_square': dict(frame=_frame_white, lens=_lens_pink, LW=0.0255, LH=0.0215, RIM_SIDE=0.0042, RIM_TOP=0.0046, RIM_BOT=0.0042, DEPTH=0.0062,
                        SHEAR_K=0.0, N_IN=4.2, N_OUT=3.8, ARM_T=0.0038, ARM_H=0.0056,
                        BR_TOP=1.9840, BR_THK=0.0048, BR_ARCH=0.0015, BR_HALF=0.0112, HINGE_DY=0.0030, PAD=(0.0112, 0.0150, 0.0150, 0.0150), PAD_COL=(0.62, 0.62, 0.66), HINGE_COL=(0.70, 0.70, 0.74)),
    'blue_cateye': dict(frame=_frame_blue, lens=_lens_lime, LW=0.0275, LH=0.0200, RIM_SIDE=0.0040, RIM_TOP=0.0050, RIM_BOT=0.0036, DEPTH=0.0066,
                        SHEAR_K=0.0085, N_IN=2.8, N_OUT=2.6, ARM_T=0.0038, ARM_H=0.0056,
                        BR_TOP=1.9800, BR_THK=0.0046, BR_ARCH=0.0015, BR_HALF=0.0112, HINGE_DY=0.0030, PAD=(0.0090, 0.0108, 0.0150, 0.0150), PAD_COL=(0.62, 0.62, 0.66), HINGE_COL=(0.70, 0.70, 0.74)),
    'silver_slim': dict(frame=_frame_silver, lens=_lens_violet, LW=0.0300, LH=0.0150, RIM_SIDE=0.0026, RIM_TOP=0.0030, RIM_BOT=0.0026, DEPTH=0.0052,
                        SHEAR_K=0.0, N_IN=5.0, N_OUT=4.5, ARM_T=0.0030, ARM_H=0.0042,
                        BR_TOP=1.9800, BR_THK=0.0030, BR_ARCH=0.0012, BR_HALF=0.0073, HINGE_DY=0.0020, PAD=(0.0073, 0.0095, 0.0150, 0.0150), PAD_COL=(0.62, 0.62, 0.66), HINGE_COL=(0.70, 0.70, 0.74)),
}
_S = STYLES['black_wayfarer']
def use(name):
    """switch every design number to the style `name` (all others back to the wayfarer defaults)"""
    global _S
    g = globals(); g.update(_DEFAULTS); st = STYLES[name]
    for k, v in st.items():
        if k not in ('frame', 'lens'): g[k] = v
    _S = st

def frame_col(y, top_front=False): return _S['frame'](y, top_front)
def lens_col(xo, y): return _S['lens'](xo, y)

def build(verbose=False):
    prim = H.load(); cl = H.head_cloud()
    face = np.concatenate([cl[0], cl[1], cl[2], cl[3]]); hair = cl[5]
    fit = Fit(face)
    M = Mesh()
    ths = np.linspace(0, 2 * math.pi, N, endpoint=False)
    for sx in (1, -1):
        cx = sx * EYE_X
        def shear(xo, yl): return yl + SHEAR_K * (xo / LW)
        inner = []; outer = []
        for th in ths:
            xo, yl = superell(th, LW, LH, LH + LH_EXTRA, N_IN); inner.append((cx + sx * xo, shear(xo, EYE_Y + yl)))
            xo2, yl2 = superell(th, LW + RIM_SIDE, LH + RIM_TOP, LH + LH_EXTRA + RIM_BOT, N_OUT); outer.append((cx + sx * xo2, shear(xo2, EYE_Y + yl2)))
        if sx == 1: outer_r = list(outer)   # right-hand outer outline (used for the arm hinge)
        def P(pt, back): x, y = pt; return np.array([x, y, fit.zb(x, y) if back else fit.zf(x, y)])
        oF = [P(p, False) for p in outer]; oB = [P(p, True) for p in outer]; iF = [P(p, False) for p in inner]; iB = [P(p, True) for p in inner]
        cF = [frame_col(p[1], top_front=(p[1] > EYE_Y + LH * 0.55)) for p in oF]
        cFi = [frame_col(p[1]) for p in iF]
        # four strips: front face, inner wall, back face, outer wall (flat shaded each)
        M.strip(oF, iF, cF, [np.array(frame_col(p[1])) * 1.0 for p in iF], tag='front')
        M.strip(iF, iB, cFi, [c * 0.55 for c in cFi], tag='inner')
        M.strip(iB, oB, [c * 0.5 for c in cFi], [c * 0.5 for c in cFi], tag='back')
        M.strip(oB, oF, [frame_col(p[1]) * 0.85 for p in oB], [frame_col(p[1]) * 0.85 for p in oF], tag='outer')
        # lens: rings from the centre (curved like the frame), glossy dark blue gradient, in the middle of the frame depth
        rings = 12
        cpt = (cx, shear(0, EYE_Y))
        def LP(x, y): return np.array([x, y, fit.zb(x, y) - DEPTH * 0.5])
        M.fan(LP(*cpt), lens_col(0, EYE_Y), [LP(cx + (p[0] - cx) * 1 / rings, cpt[1] + (p[1] - cpt[1]) / rings) for p in inner],
              [lens_col((p[0] - cx) * sx / rings, cpt[1] + (p[1] - cpt[1]) / rings) for p in inner], tag='lens')
        for r in range(1, rings):
            f0 = r / rings; f1 = (r + 1) / rings
            A = [LP(cx + (p[0] - cx) * f0, cpt[1] + (p[1] - cpt[1]) * f0) for p in inner]; B = [LP(cx + (p[0] - cx) * f1, cpt[1] + (p[1] - cpt[1]) * f1) for p in inner]
            cA = [lens_col((p[0] - cx) * f0 * sx, cpt[1] + (p[1] - cpt[1]) * f0) for p in inner]; cB = [lens_col((p[0] - cx) * f1 * sx, cpt[1] + (p[1] - cpt[1]) * f1) for p in inner]
            M.strip(A, B, cA, cB, tag='lens')
    # ---- bridge: a smooth bar between the two rims (arched), y 1.9835..1.9915
    seg = 10; xs_b = np.linspace(-BR_HALF, BR_HALF, seg + 1)
    def bridge_y(x, k): return BR_TOP - BR_ARCH * (x / BR_HALF) ** 2 - k * BR_THK
    for (k0, k1, name) in ((0, 1, 'top'),):
        pass
    def sec(x):   # 4 corners of the bar cross section at x: (front-top, front-bottom, back-bottom, back-top)
        yt = bridge_y(x, 0.0); yb = bridge_y(x, 1.0)
        return [np.array([x, yt, fit.zf(x, yt)]), np.array([x, yb, fit.zf(x, yb)]), np.array([x, yb, fit.zb(x, yb)]), np.array([x, yt, fit.zb(x, yt)])]
    secs = [sec(x) for x in xs_b]; bc = frame_col(1.988)
    for side in range(4):
        A = [s_[side] for s_ in secs]; B = [s_[(side + 1) % 4] for s_ in secs]
        col = bc * (1.0 if side == 0 else 0.7)
        M.strip(A, B, [col] * len(A), [col] * len(B), closed=False, tag='bridge')
    # ---- nose pads: thin plates from the lower inner rim back to the side wall of the nose (found by marching until they TOUCH the nose)
    from scipy.spatial import cKDTree
    facetree = cKDTree(face)
    def touch(x, y, z0):
        z = z0
        while z < z0 + 0.05:
            if facetree.query([x, y, z])[0] < 0.0011: return z
            z += 0.0004
        return z0
    for sx in (1, -1):
        xa, xb = sx * PAD[0], sx * PAD[1]; y_hi = 1.9645; y_lo = 1.9525      # where the pad leaves the frame (top / bottom edge)
        a = np.array([xa, y_hi, fit.zb(xa, y_hi)]); b = np.array([xb, y_lo, fit.zb(xb, y_lo)])
        xd, xc = sx * PAD[2], sx * PAD[3]                                     # where it touches the nose (top / bottom edge)
        c = np.array([xc, y_lo, touch(xc, y_lo, b[2])]); d = np.array([xd, y_hi, touch(xd, y_hi, a[2])])
        padc = np.array(PAD_COL) * 255
        t = 0.0016; quad = [a, b, c, d]
        for sgn in (-1, 1):
            Q = [q + np.array([sgn * t * 0.5, 0, 0]) for q in quad]; M.quad(Q, [padc] * 4, tag='pad')
        for i in range(4):
            j = (i + 1) % 4
            Q = [quad[i] + np.array([-t * 0.5, 0, 0]), quad[j] + np.array([-t * 0.5, 0, 0]), quad[j] + np.array([t * 0.5, 0, 0]), quad[i] + np.array([t * 0.5, 0, 0])]
            M.quad(Q, [padc * 0.8] * 4, tag='pad')
    # ---- temple arms
    def env_x(y, z, sx):
        """outer |x| of skin / hair at height y, depth z, on the side sx (the head is NOT symmetric: hair strands differ left / right)"""
        out = []
        for cloud in (cl[0], hair):
            m = (np.abs(cloud[:, 1] - y) < 0.0085) & (np.abs(cloud[:, 2] - z) < 0.004) & (cloud[:, 0] * sx > 0)
            if m.any(): out.append(np.abs(cloud[m, 0]).max())
        return max(out) if out else np.nan
    for sx in (1, -1):
        x_out = EYE_X + LW + RIM_SIDE
        yh = 1.9832
        if HINGE_DY is not None:   # v73: arm starts at the outer-most point of the rim (a little above the middle)
            k_ = int(np.argmax([p[0] for p in outer_r])); x_out = outer_r[k_][0]; yh = outer_r[k_][1] + HINGE_DY
        zh = fit.zb(x_out - 0.002, yh) - DEPTH * 0.5
        zs = np.arange(zh, -0.0345, 0.004)
        ys = []; xs_ = []
        for z in zs:
            u = (z - zh) / (-0.0345 - zh)
            y = yh + (1.9788 - yh) * min(1, u * 1.6) - 0.0   # settles above the ear
            ys.append(y)
        envs = np.array([env_x(y, z, sx) for y, z in zip(ys, zs)])
        # fill gaps, smooth along z (moving average of the envelope), then offset outwards by clearance + half arm thickness
        ok = ~np.isnan(envs); envs = np.interp(zs, zs[ok], envs[ok])
        k = 4; sm = np.array([envs[max(0, i - k):i + k + 1].max() for i in range(len(envs))])
        sm = np.array([sm[max(0, i - 2):i + 3].mean() for i in range(len(sm))])
        xs_ = sm + 0.0052 + ARM_T / 2
        xs_[0] = x_out - 0.0010
        # ear hook: behind the top of the ear the arm bends down along the head
        hook = []
        zl = zs[-1]
        for j, dz in enumerate((0.0035, 0.0070, 0.0100)):
            yy = ys[-1] - [0.0035, 0.0085, 0.0145][j]; zz = zl + dz
            es = [env_x(yy, zz + o, sx) for o in (-0.006, -0.003, 0.0, 0.003, 0.006)]; es = [e for e in es if not np.isnan(e)]
            e = max(es) if es else (xs_[-1] - 0.0044 - ARM_T / 2)
            hook.append((max(e + 0.0070 + ARM_T / 2, xs_[-1] - 0.003), yy, zz))
        path = [np.array([sx * x, y, z]) for x, y, z in zip(xs_, ys, zs)] + [np.array([sx * x, y, z]) for x, y, z in hook]
        # sections
        secs = []
        for i, p in enumerate(path):
            t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t = t / np.linalg.norm(t)
            up = np.array([0, 1.0, 0]); up = up - t * np.dot(up, t); up /= np.linalg.norm(up)
            side = np.cross(t, up); side /= np.linalg.norm(side)
            h = ARM_H / 2; w = ARM_T / 2
            # taper: a little thinner towards the ear
            f = 1.0 - 0.18 * i / (len(path) - 1)
            secs.append([p + up * h * f + side * w, p - up * h * f + side * w, p - up * h * f - side * w, p + up * h * f - side * w])
        cc = frame_col(1.975) * 1.0
        for side in range(4):
            A = [s_[side] for s_ in secs]; B = [s_[(side + 1) % 4] for s_ in secs]
            col = cc * (1.25 if side == 0 else 0.85)
            M.strip(A, B, [col] * len(A), [col] * len(B), closed=False, tag='arm')
        for end in (0, -1):
            Q = secs[end]; M.quad(Q, [cc] * 4, tag='arm')
        # silver hinge block at the frame end piece
        hx = sx * (x_out - 0.0012); hy = yh; hz = zh + 0.0006
        bw, bh, bd = 0.0034, 0.0062, 0.0048
        corners = [np.array([hx + sx * dx, hy + dy, hz + dz]) for dx in (-bw / 2, bw / 2) for dy in (-bh / 2, bh / 2) for dz in (-bd / 2, bd / 2)]
        def cidx(dx, dy, dz): return corners[(dx > 0) * 4 + (dy > 0) * 2 + (dz > 0)]
        sil = np.array(HINGE_COL) * 255
        for ax in range(3):
            for sg in (-1, 1):
                pts = []
                for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    d = [0, 0, 0]; d[ax] = sg; d[(ax + 1) % 3] = a_; d[(ax + 2) % 3] = b_
                    pts.append(cidx(*d))
                M.quad(pts, [sil] * 4, tag='hinge')
    pos = np.array(M.p, dtype='<f4'); idx = np.array(M.t, dtype=int); cols = np.clip(np.array(M.c), 0, 255).astype('u1')
    n = len(pos); si = np.tile(np.array(BONE0, 'u1'), (n, 1)); sw = np.tile(np.array(W0, 'u1'), (n, 1))
    if verbose: print('glasses: %d vertices %d triangles, a(x) coef %s' % (n, len(idx), np.round(fit.coef, 4)))
    return pos, idx, cols, si, sw, M.tag, fit

if __name__ == '__main__':
    build(True)
