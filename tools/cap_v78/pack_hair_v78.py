#!/usr/bin/env python3
"""pack_hair_v78.py - appends the BLONDE QUIFF FADE hairstyle (cat "cap") to assets/store/store.json + store picture + thumb (same format/pipeline as pack_glasses.py).
Older items stay byte-for-byte untouched: new data is only APPENDED to the blob. Idempotent (re-run cuts the blob back to this item only if nothing was packed after it).
usage: python3 tools/cap_v78/pack_cap_v78.py   (needs numpy scipy matplotlib Pillow + restored character, see tools/glasses_v72/head_lib.py), then tools/sync_manifest.py"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72')); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp, hair_mesh as C
ID, NAME, PRICE = 'hair_blonde_quiff', 'BLONDE QUIFF FADE', 399
STORE = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'store')
def render_pic(pos, idx, cols, size=264, ss=3):
    import render_head as RH, head_lib as H
    prim = H.load(); Pp = []; I = []; Cc = []; off = 0
    for i in (0, 1, 2, 3, 4):
        p, ix = prim(i); keep = (p[ix][:, :, 1] > 1.82).all(1) & (np.abs(p[ix][:, :, 0]) < 0.13).all(1); Pp.append(p); I.append(ix[keep] + off); Cc.append(np.tile(RH.COL[i], (len(p), 1))); off += len(p)
    hp = np.concatenate(Pp); P = np.concatenate([hp, pos]); Ix = np.concatenate([np.concatenate(I), idx + len(hp)]); Cl = np.concatenate([np.concatenate(Cc), cols / 255.0])
    nor = rp.normals(P, Ix); cv = rp.Canvas(size, size, ss=ss)
    cv.draw(P, nor, Ix, Cl, dict(yaw=math.pi * 0.82, pitch=0.08, dist=4.0, center=(0.004, 2.0, -0.07), scale=3.6 * size * ss))
    return cv.save(os.path.join(STORE, 'tmp_pic.png'))
def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = bytearray(base64.b64decode(d['bin']))
    old = [it for it in d['items'] if it['id'] == ID]
    if old:
        cut = min(min(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) for it in old)
        late = [it['id'] for it in d['items'] if it['id'] != ID and max(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) >= cut]
        if late: sys.exit('ERROR: items %s were packed after the cap; refusing to cut the blob.' % late)
        del blob[cut:]
    items = [it for it in d['items'] if it['id'] != ID]
    def align():
        while len(blob) % 4: blob.append(0)
    pos, idx, cols, si, sw = C.build(True); n = len(pos); assert n < 65535 and int(idx.max()) < n
    align(); idx_off = len(blob); blob += idx.astype('<u2').tobytes()
    si_off = len(blob); blob += si.astype('u1').tobytes()
    sw_off = len(blob); blob += sw.astype('u1').tobytes()
    col_off = len(blob); blob += cols.astype('u1').reshape(-1).tobytes()
    align(); pos_off = len(blob); blob += pos.astype('<f4').reshape(-1).tobytes()
    im = render_pic(pos.astype(float), idx, cols); jp = os.path.join(STORE, ID + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
    buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
    items.append(dict(id=ID, name=NAME, cat='cap', price=PRICE, new=True, thumb=base64.b64encode(buf.getvalue()).decode(),
                      n=int(n), i=int(len(idx) * 3), idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off}))
    align()
    out = dict(d); out['items'] = items; out['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('items', len(items), '| store.json', os.path.getsize(sj), 'bytes | caps:', [i['id'] for i in items if i.get('cat') == 'cap'])
if __name__ == '__main__': main()
