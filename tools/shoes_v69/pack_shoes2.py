#!/usr/bin/env python3
"""pack_shoes2.py - appends the 2 NEW shoes (BROWN LEATHER BOOT, OXBLOOD FORMAL SHOE; cat "shoes") to assets/store/store.json
+ store picture + thumb, then run tools/sync_manifest.py. The 12 existing items (incl. the 2 runners) stay byte-for-byte untouched:
new data is only APPENDED to the blob. Idempotent: if the ids already exist the blob is cut back to where they started first.
usage: python3 tools/shoes_v69/pack_shoes2.py   (needs numpy scipy Pillow)"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp
from shoe_mesh2 import build_pair
PRICE = 299
SHOES = [('boot_brown_leather', 'BROWN LEATHER BOOT', 'boot'), ('derby_oxblood', 'OXBLOOD FORMAL SHOE', 'derby')]
IDS = [s[0] for s in SHOES]
STORE = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'store')

def render_pic(pos, idx, cols, size=264, ss=3):
    nor = rp.normals(pos, idx); cv = rp.Canvas(size, size, ss=ss)
    cv.draw(pos, nor, idx, cols / 255.0, dict(yaw=math.pi * 0.80, pitch=-0.32, dist=4.0, center=(0.0, 0.06, -0.04), scale=1.30 * size * ss))
    return cv.save(os.path.join(STORE, 'tmp_pic.png'))

def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = bytearray(base64.b64decode(d['bin']))
    old = [it for it in d['items'] if it['id'] in IDS]
    if old:                                                   # re-run: cut the blob back to the first byte of the old copy
        cut = min(min(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) for it in old); del blob[cut:]
    items = [it for it in d['items'] if it['id'] not in IDS]
    def align():
        while len(blob) % 4: blob.append(0)
    shared = None
    for ID, NAME, style in SHOES:
        pos, idx, cols, si, sw = build_pair(style); n = len(pos); assert n < 65535 and int(idx.max()) < n
        topo = (idx.astype('<u2').tobytes(), si.astype('u1').tobytes(), sw.astype('u1').tobytes())
        if shared is not None and shared[0] == topo:      # same loft topology + bone weights as the previous new shoe: stored once (like the two runners)
            idx_off, si_off, sw_off = shared[1]
        else:
            align(); idx_off = len(blob); blob += topo[0]
            si_off = len(blob); blob += topo[1]
            sw_off = len(blob); blob += topo[2]
            shared = (topo, (idx_off, si_off, sw_off))
        col_off = len(blob); blob += cols.astype('u1').reshape(-1).tobytes()
        align(); pos_off = len(blob); blob += pos.astype('<f4').reshape(-1).tobytes()
        im = render_pic(pos, idx, cols); jp = os.path.join(STORE, ID + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        items.append(dict(id=ID, name=NAME, cat='shoes', price=PRICE, new=True, thumb=base64.b64encode(buf.getvalue()).decode(),
                          n=int(n), i=int(len(idx) * 3), idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off}))
    align()
    out = dict(d); out['items'] = items; out['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('items', len(items), '| store.json', os.path.getsize(sj), 'bytes | shoes:', [i['id'] for i in items if i.get('cat') == 'shoes'])
if __name__ == '__main__': main()
