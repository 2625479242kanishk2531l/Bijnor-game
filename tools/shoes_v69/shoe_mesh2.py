"""shoe_mesh2.py - TWO MORE shoes for the store (v71), different from the two runners of shoe_mesh.py:
   BROWN LEATHER BOOT   (boot_brown_leather)  chunky work boot: thick lug sole + heel block, tan leather, stitched toe cap, brass eyelets
   OXBLOOD FORMAL SHOE  (derby_oxblood)       slim formal derby: thin welted sole + stacked heel, burnished toe cap with perforations
Same loft machinery + same measured foot envelope (foot_profile.json) as shoe_mesh.py, so they fit exactly like the runners:
right foot = bone 4 (shinR), left foot = mirror (bone 3), toe = -z, sole bottom at the character's own ground contact (y = -0.0045).
Only the sole thickness / lip / lugs / lacing / toe shape and the vertex colours differ."""
import os, json, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
import shoe_mesh as base
from shoe_mesh import dense_ring, per_ring, ss, mix, M0, DZ, NB, NU, ZSTART, TOE_CAP, HEEL_EXT, HEEL_YMAX, LOW, HERE, sm_ring_count

BOOT = dict(base=0.0225, heel=0.0090, lip0=0.0014, lip1=0.0040, lug=0.0022, lug_pitch=0.0150, toebulb=0.0016,
            lace_amp=0.0030, lace_pitch=0.0110, lace_z0=-0.125, lace_z1=-0.014, lace_hw=0.034)
DERBY = dict(base=0.0135, heel=0.0070, lip0=0.0007, lip1=0.0016, lug=0.0, lug_pitch=0.015, toebulb=0.0,
             lace_amp=0.0012, lace_pitch=0.0140, lace_z0=-0.118, lace_z1=-0.028, lace_hw=0.026)

def sole_line_st(st, z):
    return st['base'] + 0.0125 * ss(-0.15, 0.045, z) + 0.020 * ss(-0.175, -0.215, z) + st['heel'] * ss(0.030, 0.050, z)

def build_right(st):
    prof = json.load(open(os.path.join(HERE, 'foot_profile.json')))['slices']
    prof = [s for s in prof if s['z'] >= ZSTART]
    prof = prof + [dict(z=round(prof[-1]['z'] + HEEL_EXT, 4), hull=[[x, min(y, HEEL_YMAX)] for x, y in prof[-1]['hull']])]          # the character's heel wall reaches ~1.6 mm past the last measured slice: one more slice (clipped below the trouser hem) so the heel is covered right to its back wall
    z0 = np.array([s['z'] for s in prof]); A = np.stack([dense_ring(s['hull']) for s in prof])
    A = gaussian_filter1d(A, 1.3, axis=0, mode='nearest'); A = gaussian_filter1d(A, 1.5, axis=1, mode='wrap')
    zs = np.arange(z0[0], z0[-1] + 1e-9, DZ); zs = zs if z0[-1] - zs[-1] < 1e-4 else np.append(zs, z0[-1]); Af = CubicSpline(z0, A, axis=0)(zs); K = len(zs)
    rings = []; norms = []; ysl = []
    for k in range(K):
        R = Af[k]; Rc, L, tot, ytop, ybot, co, ci = per_ring(R); ys = sole_line_st(st, zs[k])
        lo = ybot + 0.0012; hi = ytop - 0.0012
        lev = [float(np.clip(ys + d, lo, hi)) for d in LOW]
        so = [co(v) for v in lev]; si_ = [ci(v) for v in lev]
        for q in range(1, len(so)): so[q] = max(so[q], so[q - 1] + 1e-5)
        for q in range(1, len(si_)): si_[q] = min(si_[q], si_[q - 1] - 1e-5)
        s_list = [0.0] + list(np.linspace(0, so[0], NB + 2)[1:-1]) + so + list(np.linspace(so[-1], si_[-1], NU + 2)[1:-1]) + si_[::-1] + list(np.linspace(si_[0], tot, NB + 2)[1:-1])
        s = np.array(s_list); s = np.clip(s, 0, tot - 1e-6)
        P = np.stack([np.interp(s, L, Rc[:, 0]), np.interp(s, L, Rc[:, 1])], 1)
        t = np.roll(R, -2, 0) - np.roll(R, 2, 0); nd = np.stack([t[:, 1], -t[:, 0]], 1); nd /= np.maximum(np.linalg.norm(nd, axis=1, keepdims=True), 1e-9)
        ndc = np.vstack([nd, nd[:1]]); Nn = np.stack([np.interp(s, L, ndc[:, 0]), np.interp(s, L, ndc[:, 1])], 1); Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
        rings.append(P); norms.append(Nn); ysl.append(ys)
    A2 = np.stack(rings); N = np.stack(norms); Mn = A2.shape[1]
    Y = A2[:, :, 1]; X = A2[:, :, 0]; cx = X.mean(1, keepdims=True); Z = np.repeat(zs[:, None], Mn, 1); YS = np.repeat(np.array(ysl)[:, None], Mn, 1); T = Y - YS
    # ---- shape: midsole lip, nothing grows downwards, shrink towards the collar (same safety rules as the runners: sits inside the trouser hem)
    d = st['lip0'] + st['lip1'] * (1 - ss(0.0, 0.0016, T))
    d = d * (1 - ss(0.4, 0.9, -N[:, :, 1]))
    d = d * (1 - 0.7 * ss(0.095, 0.14, Y)) - 0.0030 * ss(0.080, 0.112, Y)
    # lacing ribs
    lacew = (N[:, :, 1] > 0.35) * (T > 0.012) * (np.abs(X - cx) < st['lace_hw'])
    lm = lacew * ss(0.35, 0.6, N[:, :, 1]) * (1 - ss(st['lace_hw'] - 0.014, st['lace_hw'], np.abs(X - cx))) * ss(st['lace_z0'], st['lace_z0'] + 0.011, Z) * (1 - ss(st['lace_z1'] - 0.012, st['lace_z1'], Z))
    ph = (Z - st['lace_z0']) / st['lace_pitch']
    bar = gaussian_filter1d(((np.abs((ph % 1.0) - 0.5)) < 0.24).astype(float), 0.6, axis=0)
    d = d + st['lace_amp'] * lm * bar
    if st['lug'] > 0:      # rubber lug ribs round the outsole edge (sides only)
        lug = 0.5 - 0.5 * np.cos(2 * np.pi * Z / st['lug_pitch'])
        m = ss(-0.0098, -0.0084, T) * (1 - ss(-0.0016, -0.0005, T)) * ss(0.15, 0.5, np.abs(N[:, :, 0])) * (1 - ss(0.4, 0.9, -N[:, :, 1]))
        d = d + st['lug'] * lug * m
    if st['toebulb'] > 0:  # fuller, rounder boot toe box
        d = d + st['toebulb'] * ss(-0.150, -0.190, Z) * ss(-0.2, 0.3, N[:, :, 1]) * (1 - ss(0.4, 0.9, -N[:, :, 1])) * (1 - ss(0.050, 0.095, Y))
    P2 = A2 + N * d[:, :, None]
    P2[:, :, 1] = np.maximum(P2[:, :, 1], A2[:, :, 1].min())                       # lugs / lips never go below the character's own ground contact
    V = np.zeros((K, Mn, 3)); V[:, :, 0] = P2[:, :, 0]; V[:, :, 1] = P2[:, :, 1]; V[:, :, 2] = Z
    ctr = np.stack([P2[:, :, 0].mean(1), (P2[:, :, 1].min(1) + P2[:, :, 1].max(1)) / 2], 1)
    def cap(k, sign, a, steps=10):
        out = []
        for stp in range(1, steps):
            ph_ = stp / steps * np.pi / 2; Rg = V[k].copy()
            Rg[:, 0] = ctr[k, 0] + (Rg[:, 0] - ctr[k, 0]) * np.cos(ph_); Rg[:, 1] = ctr[k, 1] + (Rg[:, 1] - ctr[k, 1]) * np.cos(ph_)
            Rg[:, 2] = V[k][:, 2] + sign * a * np.sin(ph_); out.append(Rg)
        return out
    toe = cap(0, -1, TOE_CAP); heel = cap(K - 1, +1, 0.0025)
    Rr = np.stack(toe[::-1] + [V[k] for k in range(K)] + heel); S = len(Rr)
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
    def pad(a, nt, nh): return np.concatenate([np.repeat(a[:1], nt, 0), a, np.repeat(a[-1:], nh, 0)])
    cxv = np.concatenate([pad(np.repeat(ctr[:, :1], Mn, 1), len(toe), len(heel)).reshape(-1), [ctr[0, 0], ctr[-1, 0]]])
    tp = verts[tris]; fn = np.cross(tp[:, 1] - tp[:, 0], tp[:, 2] - tp[:, 0]); n3 = np.zeros_like(verts)
    for q in range(3): np.add.at(n3, tris[:, q], fn)
    n3 /= np.maximum(np.linalg.norm(n3, axis=1, keepdims=True), 1e-12)
    return verts, tris, n3[:, :2].copy(), cxv

def stitch(v, w=0.0011, soft=0.0006): return 1 - ss(w, w + soft, v)

# ---------------------------------------------------------------- BOOT paint
PAL_BOOT = dict(tan=(152, 99, 56), dark=(108, 66, 33), rim=(78, 48, 26), cream=(232, 212, 172), lace=(236, 220, 184), gap=(52, 32, 18),
                brass=(206, 160, 58), mid=(224, 206, 170), out=(34, 30, 28))
def paint_boot(v, nn, cxv, pal=PAL_BOOT, st=BOOT):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    ys = sole_line_st(st, z); t = y - ys; ax = np.abs(x - cxv)
    C = {k: np.array(c, float) for k, c in pal.items()}
    col = np.tile(C['tan'], (len(v), 1))
    side = ss(0.30, 0.55, np.abs(nn[:, 0]))
    # leather grain shading: slightly darker low on the side, lighter on the vamp top
    col = mix(col, C['tan'] * 0.82, side * (1 - ss(0.020, 0.060, t)))
    # toe cap + stitched seam
    col = mix(col, C['dark'], ss(-0.152, -0.158, z) * ss(0.003, 0.007, t))
    col = mix(col, C['cream'], stitch(np.abs(z + 0.1475), 0.0008, 0.0006) * ss(0.003, 0.007, t) * (z > -0.1535))
    # heel counter + stitch + pull tab
    col = mix(col, C['dark'], ss(0.040, 0.046, z) * ss(0.003, 0.007, t))
    col = mix(col, C['cream'], stitch(np.abs(z - 0.0385), 0.0008, 0.0006) * ss(0.003, 0.007, t) * (z < 0.0445))
    col = mix(col, C['rim'], ss(0.062, 0.068, z) * ss(0.100, 0.106, y) * (1 - ss(0.010, 0.016, ax)))
    # quarter stay strips either side of the lace panel
    stay = ss(0.30, 0.45, nn[:, 1]) * ss(0.010, 0.014, t) * ss(0.026, 0.030, ax) * (1 - ss(0.039, 0.043, ax)) * ss(-0.134, -0.128, z) * (1 - ss(-0.010, -0.004, z))
    col = mix(col, C['dark'], stay)
    # brass eyelets (one per lace crossing on both stays)
    ph = ((z - st['lace_z0']) / st['lace_pitch']) % 1.0
    eye = stay * (1 - ss(0.0020, 0.0032, np.sqrt((ax - 0.0335) ** 2 + ((ph - 0.5) * st['lace_pitch']) ** 2)))
    col = mix(col, C['brass'], eye)
    # laces: cream bars on a dark tongue
    lace = ss(0.30, 0.45, nn[:, 1]) * ss(0.010, 0.014, t) * (1 - ss(0.026, 0.030, ax)) * ss(-0.126, -0.120, z) * (1 - ss(-0.016, -0.010, z))
    col = mix(col, C['gap'], lace); col = mix(col, C['lace'], lace * (1 - ss(0.10, 0.30, np.abs(ph - 0.5))))
    # padded collar + stitch line below it
    col = mix(col, C['rim'], ss(0.136, 0.144, y))
    col = mix(col, C['cream'], stitch(np.abs(y - 0.128), 0.0007, 0.0005) * side * 0.9)
    # welt stitching above the sole
    col = mix(col, C['cream'], stitch(np.abs(t - 0.0050), 0.0008, 0.0006) * (t > 0.0015))
    # cream midsole, near-black lug outsole below it
    mid = 1 - ss(0.0003, 0.0010, t); col = mix(col, C['mid'], mid)
    col = mix(col, C['out'], (1 - ss(-0.0052, -0.0040, t)) * (t < 0.0))
    col = mix(col, C['out'], 1 - ss(0.0004, 0.0016, y))
    return np.clip(np.round(col), 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- DERBY paint
PAL_DERBY = dict(up=(92, 27, 31), burn=(66, 18, 21), stay=(86, 25, 28), tongue=(126, 42, 44), lace=(26, 20, 20), seam=(176, 118, 96),
                 weltc=(196, 156, 112), sole=(44, 29, 24), sole2=(88, 62, 46), rim=(58, 16, 19), perf=(40, 9, 12))
def paint_derby(v, nn, cxv, pal=PAL_DERBY, st=DERBY):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    ys = sole_line_st(st, z); t = y - ys; ax = np.abs(x - cxv)
    C = {k: np.array(c, float) for k, c in pal.items()}
    col = np.tile(C['up'], (len(v), 1))
    side = ss(0.30, 0.55, np.abs(nn[:, 0]))
    # burnished (hand-antiqued) darker edges: toe, heel and low on the sides
    col = mix(col, C['burn'], 0.55 * ss(-0.165, -0.205, z) + 0.45 * ss(0.062, 0.085, z))
    col = mix(col, C['burn'], 0.45 * side * (1 - ss(0.004, 0.030, t)))
    # toe cap seam + perforation row along it + medallion dots on the tip
    capz = -0.128
    col = mix(col, C['burn'], 0.5 * ss(capz - 0.002, capz - 0.012, z) * ss(0.003, 0.008, t))
    col = mix(col, C['seam'], stitch(np.abs(z - capz), 0.0007, 0.0005) * ss(0.003, 0.007, t))
    perf = (np.abs(((x - cxv) / 0.0066) % 1.0 - 0.5) < 0.22) * (np.abs(z - (capz - 0.0055)) < 0.0017) * ss(0.012, 0.016, t)
    col = mix(col, C['perf'], perf.astype(float))
    med = (np.abs(((x - cxv) / 0.0066) % 1.0 - 0.5) < 0.22) * (np.abs(((z + 0.172) / 0.0066) % 1.0 - 0.5) < 0.22) * (np.abs(z + 0.172) < 0.0140) * (ax < 0.020) * ss(0.012, 0.016, t)
    col = mix(col, C['perf'], med.astype(float))
    # heel counter + seam
    col = mix(col, C['burn'], ss(0.052, 0.056, z) * ss(0.003, 0.007, t) * 0.7)
    col = mix(col, C['seam'], stitch(np.abs(z - 0.0505), 0.0007, 0.0005) * ss(0.003, 0.007, t) * (z < 0.0545))
    # eyelet stays + 4 eyelets per side, flat dark laces over a lighter tongue
    stay = ss(0.30, 0.45, nn[:, 1]) * ss(0.010, 0.014, t) * ss(0.018, 0.021, ax) * (1 - ss(0.029, 0.033, ax)) * ss(st['lace_z0'] - 0.004, st['lace_z0'] + 0.002, z) * (1 - ss(st['lace_z1'] - 0.004, st['lace_z1'] + 0.002, z))
    col = mix(col, C['stay'], stay)
    col = mix(col, C['seam'], stay * stitch(np.abs(ax - 0.0305), 0.0005, 0.0004))
    lace = ss(0.30, 0.45, nn[:, 1]) * ss(0.010, 0.014, t) * (1 - ss(0.018, 0.021, ax)) * ss(st['lace_z0'] - 0.002, st['lace_z0'] + 0.004, z) * (1 - ss(st['lace_z1'] - 0.002, st['lace_z1'] + 0.004, z))
    ph = ((z - st['lace_z0']) / st['lace_pitch']) % 1.0
    col = mix(col, C['tongue'], lace); col = mix(col, C['lace'], lace * (1 - ss(0.12, 0.24, np.abs(ph - 0.5))))
    col = mix(col, C['lace'], stay * (1 - ss(0.0020, 0.0030, np.sqrt((ax - 0.0245) ** 2 + ((ph - 0.5) * st['lace_pitch']) ** 2))))
    # collar rim
    col = mix(col, C['rim'], ss(0.138, 0.146, y))
    # welt: slim tan stitched welt just above the sole, then the dark leather sole, stacked heel layers
    col = mix(col, C['weltc'], (1 - ss(0.0024, 0.0034, t)) * (t > 0.0010))
    col = mix(col, C['seam'], stitch(np.abs(t - 0.0017), 0.0004, 0.0003) * (t > 0.0008) * 0.0)
    soleb = 1 - ss(0.0003, 0.0010, t); col = mix(col, C['sole'], soleb)
    layer = ((np.floor(np.maximum(-t, 0) / 0.0028)) % 2) * ss(0.034, 0.040, z) * soleb
    col = mix(col, C['sole2'], layer * 0.9)
    col = mix(col, C['sole'], 1 - ss(0.0004, 0.0016, y))
    return np.clip(np.round(col), 0, 255).astype(np.uint8)

def paint_aa(fn, v, nn, cxv, f=4):
    """anti-aliased vertex colours (same supersampling as shoe_mesh.paint_aa) for any paint function."""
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
    Hcol = fn(Hv.reshape(-1, 3), Hn.reshape(-1, 2), Hc.reshape(-1)).astype(float).reshape(shp + (3,))
    out = np.zeros((S, Mn, 3)); h = f // 2; cnt = 0
    for ds in range(-h, h + 1):
        sidx = np.clip(np.arange(S) * f + ds, 0, shp[0] - 1)
        for dj in range(-h, h + 1):
            jidx = (np.arange(Mn) * f + dj) % shp[1]
            out += Hcol[sidx][:, jidx]; cnt += 1
    out /= cnt
    apex = fn(v[n0:], nn[n0:], np.asarray(cxv)[n0:]).astype(float)
    return np.clip(np.round(np.concatenate([out.reshape(-1, 3), apex])), 0, 255).astype(np.uint8)

STYLES = {'boot': (BOOT, paint_boot), 'derby': (DERBY, paint_derby)}

def build_pair(name):
    st, fn = STYLES[name]
    v, tr, nn, cxv = build_right(st); col = paint_aa(fn, v, nn, cxv); nR = len(v)
    vL = v.copy(); vL[:, 0] = -vL[:, 0]; trL = tr[:, [0, 2, 1]] + nR
    pos = np.concatenate([v, vL]); idx = np.concatenate([tr, trL]); cols = np.concatenate([col, col])
    si = np.zeros((2 * nR, 4), np.uint8); sw = np.zeros((2 * nR, 4), np.uint8)
    si[:nR, 0] = 4; sw[:nR, 0] = 255        # right foot -> shinR
    si[nR:, 0] = 3; sw[nR:, 0] = 255        # left  foot -> shinL
    return pos, idx, cols, si, sw

if __name__ == '__main__':
    for nm in STYLES:
        pos, idx, cols, si, sw = build_pair(nm)
        print(nm, 'verts', len(pos), 'tris', len(idx), pos.min(0).round(4), pos.max(0).round(4))
