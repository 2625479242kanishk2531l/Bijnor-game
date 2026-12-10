"""shoe_mesh.py - procedural sneaker (BLACK RED RUNNER) lofted around the survivor's foot envelope (foot_profile.json).
Right foot = bone 4 (shinR, x>0); left foot = the mirror image (x -> -x, bone 3). Toe points to -z.
The sole bottom stays at the character's own ground contact (y = -0.0045), nothing grows downwards."""
import os, json, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
HERE = os.path.dirname(os.path.abspath(__file__))
M0 = 240                    # dense ring (stage 1)
DZ = 0.0025                 # slice step of the final loft
NB, NU = 8, 56              # bottom-arc / upper-arc points per side
ZSTART = -0.2145             # first slice of the loft (see build_right)
HEEL_YMAX = 0.092            # the extra heel slice stays below the own-trouser hem (y ~ 0.092 .. 0.10)
HEEL_EXT = 0.002             # extra heel slice (see build_right)
TOE_CAP = 0.0105            # length of the rounded toe cap
LOW = [-0.0085, -0.0075, -0.0062, -0.0043, -0.0030, 0.0, 0.0007, 0.0016]   # anchor rows around the midsole line (relative to the sole line)
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sole_line(z): return 0.0185 + 0.0125 * ss(-0.15, 0.045, z) + 0.020 * ss(-0.175, -0.215, z)

def dense_ring(h, m=M0):
    h = np.asarray(h, float); xc = (h[:, 0].min() + h[:, 0].max()) / 2
    P = np.vstack([h, h[:1]]); best = None
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        if (a[0] - xc) * (b[0] - xc) <= 0 and a[0] != b[0]:
            t = (xc - a[0]) / (b[0] - a[0]); y = a[1] + t * (b[1] - a[1])
            if best is None or y < best[0]: best = (y, i)
    y, i = best
    Q = np.array([[xc, y]] + [P[(i + 1 + k) % (len(P) - 1)] for k in range(len(P) - 1)] + [[xc, y]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = np.linspace(0, L[-1], m, endpoint=False)
    return np.stack([np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])], 1)

def per_ring(R):
    """R (M0,2) dense CCW polygon starting at the bottom centre -> anchored ring (n,2), outward normals (n,2), y-levels used."""
    m = len(R); Rc = np.vstack([R, R[:1]]); seg = np.linalg.norm(np.diff(Rc, axis=0), axis=1); L = np.concatenate([[0], np.cumsum(seg)]); tot = L[-1]
    ytop = R[:, 1].max(); ybot = R[:, 1].min(); itop = int(np.argmax(R[:, 1]))
    def cross_out(level):          # first upward crossing on the outer (rising) side
        for i in range(1, itop + 1):
            if Rc[i, 1] >= level:
                a, b = Rc[i - 1], Rc[i]; t = (level - a[1]) / max(b[1] - a[1], 1e-9); return L[i - 1] + t * seg[i - 1]
        return L[itop]
    def cross_in(level):           # last downward crossing on the inner side
        for i in range(m, itop, -1):
            if Rc[i - 1, 1] >= level:
                a, b = Rc[i - 1], Rc[i]; den = b[1] - a[1]; t = (level - a[1]) / den if abs(den) > 1e-9 else 0.0; return L[i - 1] + float(np.clip(t, 0, 1)) * seg[i - 1]
        return L[itop]
    return Rc, L, tot, ytop, ybot, cross_out, cross_in

def build_right():
    prof = json.load(open(os.path.join(HERE, 'foot_profile.json')))['slices']
    prof = [s for s in prof if s['z'] >= ZSTART]          # the first 3 slices (z < -0.2145) are a 22-46 mm wide pointed nub of the old sneaker: dropped, the cap rounds the toe instead
    prof = prof + [dict(z=round(prof[-1]['z'] + HEEL_EXT, 4), hull=[[x, min(y, HEEL_YMAX)] for x, y in prof[-1]['hull']])]          # the character's heel wall reaches ~1.6 mm past the last measured slice: one more slice (clipped below the trouser hem) so the heel is covered right to its back wall
    z0 = np.array([s['z'] for s in prof]); A = np.stack([dense_ring(s['hull']) for s in prof])
    A = gaussian_filter1d(A, 1.3, axis=0, mode='nearest'); A = gaussian_filter1d(A, 1.5, axis=1, mode='wrap')
    zs = np.arange(z0[0], z0[-1] + 1e-9, DZ); zs = zs if z0[-1] - zs[-1] < 1e-4 else np.append(zs, z0[-1]); Af = CubicSpline(z0, A, axis=0)(zs); K = len(zs)
    rings = []; norms = []; ysl = []
    for k in range(K):
        R = Af[k]; Rc, L, tot, ytop, ybot, co, ci = per_ring(R); ys = sole_line(zs[k])
        lo = ybot + 0.0012; hi = ytop - 0.0012
        lev = [float(np.clip(ys + d, lo, hi)) for d in LOW]
        so = [co(v) for v in lev]; si_ = [ci(v) for v in lev]
        for q in range(1, len(so)): so[q] = max(so[q], so[q - 1] + 1e-5); 
        for q in range(1, len(si_)): si_[q] = min(si_[q], si_[q - 1] - 1e-5)
        s_list = [0.0] + list(np.linspace(0, so[0], NB + 2)[1:-1]) + so + list(np.linspace(so[-1], si_[-1], NU + 2)[1:-1]) + si_[::-1] + list(np.linspace(si_[0], tot, NB + 2)[1:-1])
        s = np.array(s_list); s = np.clip(s, 0, tot - 1e-6)
        P = np.stack([np.interp(s, L, Rc[:, 0]), np.interp(s, L, Rc[:, 1])], 1)
        # normals from the dense polygon (smooth)
        t = np.roll(R, -2, 0) - np.roll(R, 2, 0); nd = np.stack([t[:, 1], -t[:, 0]], 1); nd /= np.maximum(np.linalg.norm(nd, axis=1, keepdims=True), 1e-9)
        ndc = np.vstack([nd, nd[:1]]); Nn = np.stack([np.interp(s, L, ndc[:, 0]), np.interp(s, L, ndc[:, 1])], 1); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
        rings.append(P); norms.append(Nn); ysl.append(ys)
    A2 = np.stack(rings); N = np.stack(norms); Mn = A2.shape[1]
    Y = A2[:, :, 1]; X = A2[:, :, 0]; cx = X.mean(1, keepdims=True); Z = np.repeat(zs[:, None], Mn, 1); YS = np.repeat(np.array(ysl)[:, None], Mn, 1); T = Y - YS
    # ---- shape tweaks
    d = 0.0012 + 0.0034 * (1 - ss(0.0, 0.0016, T))                               # midsole lip: a real step at the sole line
    d = d * (1 - ss(0.4, 0.9, -N[:, :, 1]))                                      # nothing grows downwards
    d = d * (1 - 0.7 * ss(0.095, 0.14, Y)) - 0.0030 * ss(0.080, 0.112, Y)         # shrink towards the collar (sits inside the trouser hem, no poke-through)
    lacew = (N[:, :, 1] > 0.35) * (T > 0.012) * (np.abs(X - cx) < 0.034)
    lm = lacew * ss(0.35, 0.6, N[:, :, 1]) * (1 - ss(0.020, 0.034, np.abs(X - cx))) * ss(-0.125, -0.114, Z) * (1 - ss(-0.026, -0.014, Z))
    ph = (Z + 0.125) / 0.0105
    bar = gaussian_filter1d(((np.abs((ph % 1.0) - 0.5)) < 0.24).astype(float), 0.6, axis=0)
    d = d + 0.0027 * lm * bar
    P2 = A2 + N * d[:, :, None]
    V = np.zeros((K, Mn, 3)); V[:, :, 0] = P2[:, :, 0]; V[:, :, 1] = P2[:, :, 1]; V[:, :, 2] = Z
    ctr = np.stack([P2[:, :, 0].mean(1), (P2[:, :, 1].min(1) + P2[:, :, 1].max(1)) / 2], 1)
    def cap(k, sign, a, steps=10):
        out = []
        for st in range(1, steps):
            ph_ = st / steps * np.pi / 2; Rg = V[k].copy()
            Rg[:, 0] = ctr[k, 0] + (Rg[:, 0] - ctr[k, 0]) * np.cos(ph_); Rg[:, 1] = ctr[k, 1] + (Rg[:, 1] - ctr[k, 1]) * np.cos(ph_)
            Rg[:, 2] = V[k][:, 2] + sign * a * np.sin(ph_); out.append(Rg)
        return out
    toe = cap(0, -1, TOE_CAP); heel = cap(K - 1, +1, 0.0025)
    Rr = np.stack(toe[::-1] + [V[k] for k in range(K)] + heel); S = len(Rr)
    # relax the cap rows (the rings bunch up towards the toe / heel tip -> radial shading spokes): light grid Laplacian, the body rows stay untouched
    def relax(Rg, lo, hi, it=6, w=0.5):
        for _ in range(it):
            Up = Rg[np.clip(np.arange(lo, hi) - 1, 0, S - 1)]; Dn = Rg[np.clip(np.arange(lo, hi) + 1, 0, S - 1)]
            Lf = np.roll(Rg[lo:hi], 1, 1); Rt = np.roll(Rg[lo:hi], -1, 1)
            Rg[lo:hi] = (1 - w) * Rg[lo:hi] + w * 0.25 * (Up + Dn + Lf + Rt)
        return Rg
    relax(Rr, 0, len(toe) + 4); relax(Rr, S - len(heel) - 3, S)
    apex0 = Rr[0].mean(0); apex1 = Rr[-1].mean(0)
    verts = np.concatenate([Rr.reshape(-1, 3), apex0[None], apex1[None]])
    tris = []
    for s in range(S - 1):
        for j in range(Mn):
            a = s * Mn + j; b = s * Mn + (j + 1) % Mn; c = (s + 1) * Mn + j; e = (s + 1) * Mn + (j + 1) % Mn
            tris += [(a, b, e), (a, e, c)]
    a0 = S * Mn; a1 = a0 + 1
    for j in range(Mn):
        tris.append((a0, (j + 1) % Mn, j)); tris.append((a1, (S - 1) * Mn + j, (S - 1) * Mn + (j + 1) % Mn))
    tris = np.array(tris)
    p = verts[tris]; vol = np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6
    if vol < 0: tris = tris[:, [0, 2, 1]]
    def pad(a, nt, nh, last=False):
        return np.concatenate([np.repeat(a[:1], nt, 0), a, np.repeat(a[-1:], nh, 0)])
    nn = np.concatenate([pad(N, len(toe), len(heel)).reshape(-1, 2), [[0, -1]], [[0, 1]]])
    cxv = np.concatenate([pad(np.repeat(ctr[:, :1], Mn, 1), len(toe), len(heel)).reshape(-1), [ctr[0, 0], ctr[-1, 0]]])
    tp = verts[tris]; fn = np.cross(tp[:, 1] - tp[:, 0], tp[:, 2] - tp[:, 0]); n3 = np.zeros_like(verts)
    for q in range(3): np.add.at(n3, tris[:, q], fn)
    n3 /= np.maximum(np.linalg.norm(n3, axis=1, keepdims=True), 1e-12)
    nn = n3[:, :2].copy()                                  # outward (winding is fixed above): used by paint() for side / lace masks
    return verts, tris, nn, cxv

def mix(col, new, m): return col * (1 - m[:, None]) + np.asarray(new, float) * m[:, None]
PAL_RED = dict(upper=(24, 24, 28), accent=(206, 30, 42), mid=(240, 240, 234), sole=(32, 32, 36), dk=(44, 44, 50), lace=(246, 246, 242), toe=None, gap=None)
PAL_BLUE = dict(upper=(238, 238, 240), accent=(24, 82, 214), mid=(214, 222, 238), sole=(20, 40, 96), dk=(205, 208, 218), lace=(120, 160, 235), toe=(214, 220, 232), gap=(150, 156, 172))
def paint(v, nn, cxv, pal=PAL_RED):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    ys = sole_line(z); t = y - ys
    BLACK = np.array(pal['upper'], float); RED = np.array(pal['accent'], float); WHITE = np.array(pal['mid'], float); SOLE = np.array(pal['sole'], float)
    DK = np.array(pal['dk'], float); LACE = np.array(pal['lace'], float)
    TOE = np.array(pal['toe'], float) if pal['toe'] else BLACK * 1.7; GAP = np.array(pal['gap'], float) if pal['gap'] else BLACK * 0.7
    col = np.tile(BLACK, (len(v), 1))
    side = ss(0.30, 0.55, np.abs(nn[:, 0]))
    # heel counter (slightly lighter) + white heel tab
    col = mix(col, DK, ss(0.030, 0.044, z) * ss(0.002, 0.006, t))
    col = mix(col, WHITE, ss(0.056, 0.064, z) * ss(0.026, 0.030, t) * (1 - ss(0.020, 0.030, np.abs(x - cxv))))
    # diagonal stripe, thin white edge, both sides
    tc = 0.085 * (0.06 - z) / 0.12; dd = np.abs(t - tc); zok = ss(-0.100, -0.092, z) * (1 - ss(0.070, 0.078, z)) * ss(0.001, 0.004, t)
    col = mix(col, WHITE, side * zok * (1 - ss(0.0110, 0.0152, dd)))
    col = mix(col, RED, side * zok * (1 - ss(0.0075, 0.0112, dd)))
    # toe cap shade
    col = mix(col, TOE, ss(-0.152, -0.158, z) * ss(0.002, 0.006, t))
    # lace panel: white laces / dark gaps
    lace = ss(0.30, 0.45, nn[:, 1]) * ss(0.010, 0.014, t) * (1 - ss(0.028, 0.034, np.abs(x - cxv))) * ss(-0.126, -0.120, z) * (1 - ss(-0.016, -0.010, z))
    ph = ((z + 0.125) / 0.0105) % 1.0
    col = mix(col, GAP, lace); col = mix(col, LACE, lace * (1 - ss(0.10, 0.30, np.abs(ph - 0.5))))
    # collar rim grey
    col = mix(col, DK, ss(0.138, 0.146, y))
    # midsole white, thin red line, black outsole
    mid = 1 - ss(0.0003, 0.0010, t); col = mix(col, WHITE, mid)
    col = mix(col, RED, mid * side * ss(-0.0078, -0.0070, t) * (1 - ss(-0.0052, -0.0045, t)) * 0 + mid * side * (ss(-0.0072, -0.0064, t) * (1 - ss(-0.0050, -0.0042, t))))
    col = mix(col, SOLE, 1 - ss(0.0004, 0.0016, y))
    return np.clip(np.round(col), 0, 255).astype(np.uint8)

def paint_aa(v, nn, cxv, pal, f=4):
    """anti-aliased vertex colours: the colour field is evaluated f x f times per grid cell (slice x ring) and box-filtered back to the vertex.
    A sharp stripe / lace edge sampled once per vertex gives a saw-tooth edge; this gives a smooth one."""
    Mn = sm_ring_count(); S = (len(v) - 2) // Mn; n0 = S * Mn
    def grid(a): return np.asarray(a, float)[:n0].reshape((S, Mn) + np.asarray(a).shape[1:])
    Gv, Gn, Gc = grid(v), grid(nn), np.asarray(cxv, float)[:n0].reshape(S, Mn)
    si_ = np.linspace(0, S - 1, (S - 1) * f + 1); ji_ = np.arange(Mn * f) / f
    s0 = np.minimum(np.floor(si_).astype(int), S - 2); ts = (si_ - s0)[:, None]
    j0 = np.floor(ji_).astype(int) % Mn; j1 = (j0 + 1) % Mn; tj = (ji_ - np.floor(ji_))[None, :]
    def up(G):
        extra = (1,) * (G.ndim - 2)
        a00 = G[s0][:, j0]; a01 = G[s0][:, j1]; a10 = G[s0 + 1][:, j0]; a11 = G[s0 + 1][:, j1]
        T = ts.reshape(ts.shape + extra); U = tj.reshape(tj.shape + extra)
        return a00 * (1 - T) * (1 - U) + a01 * (1 - T) * U + a10 * T * (1 - U) + a11 * T * U
    Hv, Hn, Hc = up(Gv), up(Gn), up(Gc)
    Hn = Hn / np.maximum(np.linalg.norm(Hn, axis=-1, keepdims=True), 1e-9)
    shp = Hv.shape[:2]
    Hcol = paint(Hv.reshape(-1, 3), Hn.reshape(-1, 2), Hc.reshape(-1), pal).astype(float).reshape(shp + (3,))
    out = np.zeros((S, Mn, 3)); h = f // 2; cnt = 0
    for ds in range(-h, h + 1):
        sidx = np.clip(np.arange(S) * f + ds, 0, shp[0] - 1)
        for dj in range(-h, h + 1):
            jidx = (np.arange(Mn) * f + dj) % shp[1]
            out += Hcol[sidx][:, jidx]; cnt += 1
    out /= cnt
    apex = paint(v[n0:], nn[n0:], np.asarray(cxv)[n0:], pal).astype(float)
    return np.clip(np.round(np.concatenate([out.reshape(-1, 3), apex])), 0, 255).astype(np.uint8)

def sm_ring_count(): return NB * 2 + len(LOW) * 2 + NU + 1

def build_pair(pal=PAL_RED):
    v, tr, nn, cxv = build_right(); col = paint_aa(v, nn, cxv, pal); nR = len(v)
    vL = v.copy(); vL[:, 0] = -vL[:, 0]; trL = tr[:, [0, 2, 1]] + nR
    pos = np.concatenate([v, vL]); idx = np.concatenate([tr, trL]); cols = np.concatenate([col, col])
    si = np.zeros((2 * nR, 4), np.uint8); sw = np.zeros((2 * nR, 4), np.uint8)
    si[:nR, 0] = 4; sw[:nR, 0] = 255        # right foot -> shinR
    si[nR:, 0] = 3; sw[nR:, 0] = 255        # left  foot -> shinL
    return pos, idx, cols, si, sw

if __name__ == '__main__':
    pos, idx, cols, si, sw = build_pair()
    print('verts', len(pos), 'tris', len(idx), pos.min(0).round(4), pos.max(0).round(4))
