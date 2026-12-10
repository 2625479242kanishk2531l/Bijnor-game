#!/usr/bin/env python3
"""pack_shoes.py - appends the BLACK RED RUNNER sneaker (cat "shoes") to assets/store/store.json + store picture + thumb,
then syncs manifest.txt sizes. Idempotent: an existing item with the same id is replaced (the blob is rebuilt without it).
usage: python3 tools/shoes_v69/pack_shoes.py            (needs numpy scipy Pillow)"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp
from shoe_mesh import build_pair, PAL_RED, PAL_BLUE

PRICE = 299
SHOES = [('sneaker_black_red', 'BLACK RED RUNNER', PAL_RED), ('sneaker_white_blue', 'WHITE BLUE RUNNER', PAL_BLUE)]
IDS = [x[0] for x in SHOES]
ASSETS = os.path.join(ROOT, 'app', 'src', 'main', 'assets'); STORE = os.path.join(ASSETS, 'store')

def render_pic(ID, pos, idx, cols, size=264, ss=3):
    nor = rp.normals(pos, idx)
    cv = rp.Canvas(size, size, ss=ss)
    # both shoes, 3/4 front view, slightly from above
    cv.draw(pos, nor, idx, cols / 255.0, dict(yaw=math.pi * 0.80, pitch=-0.32, dist=4.0, center=(0.0, 0.06, -0.04), scale=1.30 * size * ss))
    return cv.save(os.path.join(STORE, 'tmp_pic.png'))

def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = base64.b64decode(d['bin'])
    new_blob = bytearray(); new_items = []
    def align():
        while len(new_blob) % 4: new_blob.append(0)
    for it in d['items']:
        if it['id'] in IDS: continue                       # re-run: drop the old copy
        nit = dict(it); nn, ni = it['n'], it['i']
        align(); idx_off = len(new_blob); new_blob += bytes(blob[it['idx']:it['idx'] + ni * 2])
        si_off = len(new_blob); new_blob += bytes(blob[it['si']:it['si'] + nn * 4])
        sw_off = len(new_blob); new_blob += bytes(blob[it['sw']:it['sw'] + nn * 4])
        col_off = len(new_blob); new_blob += bytes(blob[it['col']:it['col'] + nn * 3])
        fits = {}
        for k, o in it['fit'].items():
            align(); fits[k] = len(new_blob); new_blob += bytes(blob[o:o + nn * 12])
        nit.update(idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit=fits); new_items.append(nit)
    shared = None            # both shoes have the SAME geometry (only vertex colours differ): idx / si / sw / pos are stored once
    for ID, NAME, pal in SHOES:
        pos, idx, cols, si, sw = build_pair(pal)
        n = len(pos); assert n < 65535 and idx.max() < n
        if shared is None:
            align(); idx_off = len(new_blob); new_blob += idx.astype('<u2').reshape(-1).tobytes()
            si_off = len(new_blob); new_blob += si.astype('u1').reshape(-1).tobytes()
            sw_off = len(new_blob); new_blob += sw.astype('u1').reshape(-1).tobytes()
            align(); pos_off = len(new_blob); new_blob += pos.astype('<f4').reshape(-1).tobytes()
            shared = (idx_off, si_off, sw_off, pos_off, pos.copy(), idx.copy())
        else:
            idx_off, si_off, sw_off, pos_off, p0, i0 = shared; assert np.array_equal(p0, pos) and np.array_equal(i0, idx)
        col_off = len(new_blob); new_blob += cols.astype('u1').reshape(-1).tobytes()
        im = render_pic(ID, pos, idx, cols)
        jp = os.path.join(STORE, ID + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        new_items.append(dict(id=ID, name=NAME, cat='shoes', price=PRICE, new=True, thumb=base64.b64encode(buf.getvalue()).decode(),
                              n=int(n), i=int(len(idx) * 3), idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off}))
    align()
    out = dict(d); out['items'] = new_items; out['bin'] = base64.b64encode(bytes(new_blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('shoe verts', n, 'tris', len(idx), '| store.json', os.path.getsize(sj), 'bytes | items', len(new_items))

if __name__ == '__main__':
    main()
