#!/usr/bin/env python3
"""v77 - adds 2 more store tops (4 -> 6): VIOLET PLAID TEE and DESERT CAMO TEE.

Both re-use the geometry, skin indices / weights and the 'survivor' fit of an existing, already verified top (so they fit the
character exactly like the others and animate on the same 11-bone rig); only the baked vertex colours (+ pictures) are new.
Old items and their bytes in the blob are untouched, the new colour arrays are appended at the end of the blob.

    python3 tools/tops_v77/make_two_tees.py            (needs numpy Pillow; run from the project root or anywhere)
"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
from lib import load, item, ROOT
import rp

ASSETS = os.path.join(ROOT, 'app', 'src', 'main', 'assets'); STORE = os.path.join(ASSETS, 'store')
LUM = np.array([.299, .587, .114])

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def split(col, lo, hi):
    """body weight t (1 = main fabric, 0 = trim / sleeve) + shading factor that keeps the old folds / ambient occlusion."""
    lum = col @ LUM
    t = sstep(lo, hi, lum)
    rb = np.median(lum[t > .95]); rt = np.median(lum[t < .05])
    shade = np.clip(lum / np.maximum(t * rb + (1 - t) * rt, 1), .72, 1.14)
    return t, shade

def mix(a, b, w):  # w in 0..1 per vertex, a where w=1; a / b = one colour (3,) or one colour per vertex (n,3)
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.ndim == 1: a = a[None, :]
    if b.ndim == 1: b = b[None, :]
    return a * w[:, None] + b * (1 - w[:, None])

def band(y, y0, y1, soft=.004):
    return sstep(y0 - soft, y0 + soft, y) * (1 - sstep(y1 - soft, y1 + soft, y))

def split_inv(col, lo, hi):
    """for HENLEY: dark body = 1, bright sleeves = 0"""
    lum = col @ LUM
    t = 1 - sstep(lo, hi, lum)
    rb = np.median(lum[t > .95]); rt = np.median(lum[t < .05])
    shade = np.clip(lum / np.maximum(t * rb + (1 - t) * rt, 1), .72, 1.14)
    return t, shade

# ---------------------------------------------------------------- 1) VIOLET PLAID TEE (cut of HENLEY TEE)
def violet_plaid(it):
    col = it['col'].astype(float); p = it['pos']
    t, sh = split_inv(col, 90, 140)
    VIO = np.array([104, 52, 168.]); DARK = np.array([40, 22, 84.]); LILAC = np.array([176, 136, 232.]); PLUM = np.array([26, 14, 44.])
    y, x = p[:, 1], p[:, 0]
    h = band(np.mod(y - 1.0, 0.12), 0.0, 0.035, .004)
    v = band(np.mod(x + 0.06, 0.12), 0.0, 0.035, .004)
    c = mix(DARK, VIO, h)
    c = mix(LILAC, c, v * 0.55)
    c = mix(DARK, c, np.minimum(h, v) * 0.7)        # darker where stripes cross
    neck = (np.abs(x) < 0.11) & (y > 1.735)
    c = mix(PLUM, c, neck.astype(float) * 0.9)
    return np.clip(c * sh[:, None], 0, 255)

# ---------------------------------------------------------------- 2) DESERT CAMO TEE (cut of WHITE TEE)
def desert_camo(it):
    col = it['col'].astype(float); p = it['pos']
    t, sh = split(col, 95, 165)
    TAN = np.array([196, 170, 122.]); BROWN = np.array([124, 92, 60.]); KHAKI = np.array([142, 142, 94.]); DK = np.array([66, 52, 38.]); TRIM = np.array([46, 36, 26.])
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1 = np.sin(21 * x + 4 * y + 2) * np.cos(17 * y - 5 * z) + np.sin(29 * z + 9 * x) * np.cos(13 * x + 11 * y + 1)
    n2 = np.sin(15 * y + 6 * x + 1) * np.sin(19 * z - 7 * x) + np.cos(25 * x - 9 * y) * np.sin(11 * z + 14 * y)
    n3 = np.sin(33 * x + 31 * y) * np.sin(27 * y - 29 * z)
    c = np.tile(TAN, (len(p), 1))
    c = mix(KHAKI, c, sstep(0.25, 0.45, n1))
    c = mix(BROWN, c, sstep(0.30, 0.50, n2))
    c = mix(DK, c, sstep(0.55, 0.70, n3))
    out = mix(c, TRIM, t)
    return np.clip(out * sh[:, None], 0, 255)

NEW = [  # id, name, source item (geometry + fit + skin), colour builder
    ('tee_violet_plaid', 'VIOLET PLAID TEE', 't-shirt___lp', violet_plaid),
    ('tee_desert_camo', 'DESERT CAMO TEE', 't-shirt_3d_model_free', desert_camo),
]

def render_pic(pos, idx, col, size=264):
    cv = rp.Canvas(size, size, ss=3)
    cam = dict(yaw=math.pi, pitch=0.0, dist=4.0, center=(0, 1.42, 0), scale=2.05 * size * 3 * 0.45)
    cv.draw(pos, rp.normals(pos, idx), idx, col / 255.0, cam)
    return cv.save(os.path.join(STORE, 'tmp_pic.png'))

def main():
    d, blob = load()
    ids = [x['id'] for x in d['items']]
    blob = bytearray(blob)
    while len(blob) % 4: blob.append(0)
    for nid, name, src, fn in NEW:
        if nid in ids: print('skip (exists)', nid); continue
        it = item(d, bytes(blob), src); si_ = it['it']
        col = np.round(fn(it)).astype('u1')
        col_off = len(blob); blob += col.reshape(-1).tobytes()
        im = render_pic(it['pos'], it['idx'], col.astype(float))
        jp = os.path.join(STORE, nid + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        d['items'].append({'id': nid, 'name': name, 'cat': 'top', 'price': 299, 'new': True, 'thumb': base64.b64encode(buf.getvalue()).decode(),
                           'n': si_['n'], 'i': si_['i'], 'idx': si_['idx'], 'si': si_['si'], 'sw': si_['sw'], 'col': col_off, 'fit': dict(si_['fit'])})
        print('added', nid, 'from', src, 'verts', si_['n'])
    d['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(d, open(os.path.join(STORE, 'store.json'), 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)

if __name__ == '__main__': main()
