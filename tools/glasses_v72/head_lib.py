"""head_lib.py - measures the survivor's OWN head (skin + brows + lashes + eyes + hair) for the glasses fit.
Needs the character files restored to a temp folder (python3 tools/protect_character.py restore -> source_assets/character_restored).
Only numbers are used (depth map); nothing of the licensed mesh is copied into the game or into the repo."""
import os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, 'source_assets', 'character_restored')

def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def _g3(x, y, z, cx, cy, cz, sx, sy, sz):
    return np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2 + ((z - cz) / sz) ** 2))

def facetune_warp(P):
    """exact numpy port of FaceTune.warp() (Kotlin): the game reshapes the head ONCE at load, so the glasses must be fitted to the reshaped face"""
    P = P.copy(); x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    gate = _ss(1.78, 1.83, y)
    wj = _ss(1.80, 1.85, y) * (1 - _ss(1.93, 2.00, y)) * _ss(0.04, -0.06, z)
    x = x * (1 - 0.055 * wj * gate)
    wc = _g3(x, y, z, 0, 1.835, -0.12, 0.05, 0.035, 0.06); y = y - 0.006 * wc; z = z - 0.007 * wc
    for sgn in (-1.0, 1.0):
        cx, cy = sgn * 0.0332, 1.9724; dx, dy = x - cx, y - cy
        w = np.exp(-((dx * dx + dy * dy) / (0.030 * 0.030))) * _ss(-0.08, -0.14, z)
        x = x + dx * 0.05 * w; y = y + dy * 0.05 * w
    wn = _g3(x, y, z, 0, 1.935, -0.19, 0.030, 0.028, 0.04); x = x * (1 - 0.06 * wn)
    wl = _g3(x, y, z, 0, 1.891, -0.186, 0.030, 0.011, 0.05); z = z - 0.0025 * wl
    out = np.stack([x, y, z], 1); m = gate > 0          # vertices below the neck are not touched
    P[m] = out[m]; return P

def load():
    m = json.load(open(os.path.join(SRC, 'survivor.json'))); b = open(os.path.join(SRC, 'bin_05.bin'), 'rb').read()
    def prim(i):
        p = m['prims'][i]; n = p['n']
        pos = np.frombuffer(b, '<f4', n * 3, p['pos']).reshape(n, 3).astype(float)
        if i in (0, 1, 2, 3, 4, 5): pos = facetune_warp(pos)      # same reshape as the game applies at load
        idx = np.frombuffer(b, '<u2', p['i'], p['idx']).reshape(-1, 3).astype(int)
        return pos, idx
    return prim

def dense(pos, idx, ymin=1.78, ymax=2.2):
    """vertices + triangle samples (centroid, edge mids, 1/3 points) of the head part"""
    keep = (pos[idx][:, :, 1] > ymin).all(1) & (pos[idx][:, :, 1] < ymax).all(1) & (np.abs(pos[idx][:, :, 0]) < 0.2).all(1)
    t = idx[keep]; a, b, c = pos[t[:, 0]], pos[t[:, 1]], pos[t[:, 2]]
    pts = [pos[(pos[:, 1] > ymin) & (pos[:, 1] < ymax) & (np.abs(pos[:, 0]) < 0.2)], (a + b + c) / 3, (a + b) / 2, (b + c) / 2, (c + a) / 2,
           (2 * a + b) / 3, (a + 2 * b) / 3, (2 * b + c) / 3, (b + 2 * c) / 3, (2 * c + a) / 3, (c + 2 * a) / 3]
    return np.concatenate(pts)

def head_cloud(parts=(0, 1, 2, 3, 5)):
    prim = load(); out = {}
    for i in parts:
        pos, idx = prim(i); out[i] = dense(pos, idx)
    return out

class Depth:
    """front depth D(x,y) = smallest z of the head (skin / brows / lashes / eyes; NOT hair) within r of (x,y); also back depth and side depth"""
    def __init__(self, pts, r=0.0035):
        from scipy.spatial import cKDTree
        self.pts = pts; self.t = cKDTree(pts[:, :2]); self.r = r
    def front(self, x, y, r=None):
        r = r or self.r
        ids = self.t.query_ball_point([x, y], r)
        return float(self.pts[ids, 2].min()) if ids else np.nan
