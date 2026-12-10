#!/usr/bin/env python3
"""hair_styles_v81.py - two NEW hairstyles (v81) for STORE > FASHION > CAPS, next to the BLONDE QUIFF FADE (hair_mesh.py, unchanged):
  * 'crew' = BLACK CREW CUT   : short, even, flat-top crew; tight tapered sides, pure black with a soft grey-brown skin-fade at the hairline.
  * 'part' = BROWN SIDE PART  : medium length, clear side parting (left), thick swept top that falls over the forehead on the right, tapered neat sides, ears free,
                                chestnut-brown strands with lighter tips.
Same method as hair_mesh.py: a shell grown out of the survivor's own scalp (skin prim 0 with the same FaceTune reshape as the game), 100 % on head bone 11.
The character's own hair is hidden while a hairstyle is worn (WearCfg.hairHide) and both styles stay LOWER than the original hair -> every cap fits over them.
build(style) -> pos, idx, cols (0..255), si, sw"""
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hair_mesh as HM
from hair_mesh import ss, noise, hairline, rad, field
NH = 192                 # azimuth samples of the hairstyle shell (twice the scalp field) -> smooth hairline, no saw-tooth
from cap_mesh import Mesh

STYLES = {
    'crew': dict(id='hair_black_crew', name='BLACK CREW CUT', price=249),
    'part': dict(id='hair_brown_sidepart', name='BROWN SIDE PART', price=349),
}
PART_X = 0.026          # parting line: x of the part (head's left = +x as seen from the front the hair falls to -x ... see build)

def _hl_part(a):
    """side part: the fringe comes much lower on the right side of the forehead (a<0 -> -x); sides/back neat, ears free"""
    return float(hairline(a)) - 0.0090 * math.exp(-((a + 0.30) / 0.50) ** 2) - 0.004 * math.exp(-((a - 0.45) / 0.35) ** 2)
def _hl_crew(a):
    """high & tight: temples and nape shaved higher up than the normal hairline"""
    b = abs(a); return float(hairline(a)) + 0.0045 + 0.010 * float(ss(0.9, 1.6, b)) + 0.022 * float(ss(1.9, 2.9, b))

def build(style, verbose=False):
    F = field(); ytop = F['ys'][-1]; ths = np.arange(NH) * 2 * math.pi / NH
    us = np.concatenate([np.linspace(0, 0.5, 8)[:-1], np.linspace(0.5, 0.9, 8)[:-1], np.linspace(0.9, 1.0, 6)])
    rows, cols, skin_edge = [], [], []
    for u in us:
        row, crow = [], []
        for th in ths:
            a = th if th <= math.pi else th - 2 * math.pi
            wob = 0.0016 * math.sin(a * 7 + 0.6) * math.cos(a * 3) + 0.0010 * math.sin(a * 13 + 1.1)     # gentle, low-frequency only
            if style == 'crew':
                hl = _hl_crew(a) + wob * 0.25
            else:
                hl = _hl_part(a) + wob * 0.5
            y = hl + (ytop - hl) * u; r, c = rad(th, y, ) if False else rad(th, y); d = y - hl
            nz = float(noise(c[0] + r * math.sin(th), y, c[1] - r * math.cos(th)))
            # point on the scalp (for part line / strand direction)
            px0 = c[0] + r * math.sin(th); pz0 = c[1] - r * math.cos(th)
            tp = float(ss(2.040, 2.092, y))                              # 0 at the sides -> 1 on top
            if style == 'crew':
                # flat-top crew: length grows fast from the fade to the top, then stays EVEN (flat) - short everywhere
                t = (0.0020 + 0.0016 * float(ss(0, 0.05, d)) + 0.0030 * tp) * (1.0 + 0.10 * nz)
                lift = 0.0; zshift = 0.0
                f = float(ss(0.0, 0.040, d))                              # skin fade: grey-brown stubble -> black
                stub = np.array([0.30, 0.25, 0.22]); blk = np.array([0.030, 0.027, 0.028])
                col = stub * (1 - f) + blk * f
                col = col * (1.0 + 0.30 * math.sin(px0 * 620 + pz0 * 330 + nz * 3) * (0.5 + 0.5 * float(ss(0.0, 0.3, u))))
                top = np.array([0.050, 0.046, 0.048]); col = col * (1 - tp * 0.5) + top * tp * 0.5 * (1.0 + 0.5 * math.sin(px0 * 900 + pz0 * 500))
            else:
                # side part: thick on top, the right half (x<PART) is swept forward / over, left half short to the part line
                xs = px0 - (-PART_X)                                      # >0 = to the left of the parting (as seen from the front)
                side = float(ss(-0.012, 0.012, -xs))                      # 1 on the big (right) side, 0 on the small side
                groove = math.exp(-(xs / 0.0022) ** 2) * float(ss(2.045, 2.07, y)) * (1.0 if pz0 < 0.045 else 0.0)
                fr = math.exp(-(a / 0.95) ** 2) * float(ss(2.030, 2.075, y)) * (1.0 if abs(a) < 1.4 else 0.0)
                body = 0.0038 + 0.0035 * float(ss(0, 0.04, d)) + 0.0070 * tp
                t = (body + 0.0090 * tp * side + 0.0020 * tp * (1 - side) + 0.0055 * fr * (0.25 + 0.75 * side) - 0.0060 * groove) * (1.0 + 0.12 * nz)
                t = max(t, 0.0012)
                lift = 0.0090 * fr * side * float(ss(2.050, 2.095, y)); zshift = -0.0050 * fr * side * (1.0 - float(ss(2.040, 2.090, y)))
                # strand colours: dark chestnut roots -> lighter tips, flowing from the part (stripes radiate along x)
                base = np.array([0.105, 0.060, 0.038]); tip = np.array([0.255, 0.150, 0.080])
                k = float(ss(0.003, 0.016, t)) * (0.55 + 0.45 * side)
                col = base * (1 - k) + tip * k
                col = col * (1.0 + 0.26 * math.sin(xs * 760 + pz0 * 210 + nz * 2.5) * float(ss(0.0, 0.2, u)))
                f = float(ss(0.0, 0.030, d)); col = np.array([0.20, 0.14, 0.10]) * (1 - f) + col * f           # soft taper at the hairline
                col = col * (1 - groove) + np.array([0.42, 0.31, 0.25]) * groove                             # parting line shows scalp
            rr = r + t + 0.0021
            crown = 0.0032 * float(ss(0.70, 1.0, u))          # the skin apex is higher than the last scalp ring: hair covers it
            p = np.array([c[0] + rr * math.sin(th), y + lift + crown, c[1] - rr * math.cos(th) + zshift])
            row.append(p); crow.append(col)
            if u == 0: skin_edge.append(np.array([c[0] + (r - 0.0008) * math.sin(th), y, c[1] - (r - 0.0008) * math.cos(th)]))
        rows.append(row); cols.append(crow)
    top = np.mean(rows[-1], axis=0); rows[-1] = [top.copy() for _ in rows[-1]]
    M = Mesh(); M.grid(rows, cols, wrap=True)
    edge_col = (np.array([0.28, 0.23, 0.20]) if style == 'crew' else np.array([0.16, 0.11, 0.08])) * 0.7
    M.grid([rows[0], skin_edge], [cols[0], [edge_col] * NH], wrap=True)   # skirt down onto the scalp: no see-through gap at the hairline
    pos = np.array(M.p); cl = (np.array(M.c) * 255).clip(0, 255).astype('u1'); idx = np.array(M.t, int); n = len(pos)
    si = np.tile(np.array((11, 0, 0, 0), 'u1'), (n, 1)); sw = np.tile(np.array((255, 0, 0, 0), 'u1'), (n, 1))
    if verbose: print('%s: %d vertices %d triangles' % (style, n, len(idx)))
    return pos.astype('f4'), idx, cl, si, sw

if __name__ == '__main__':
    for s in STYLES: build(s, True)
