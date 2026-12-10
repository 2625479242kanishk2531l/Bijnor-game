#!/usr/bin/env python3
"""pack_cap_v78.py - appends the RED BASEBALL CAP (cat "cap") to assets/store/store.json + store picture + thumb (same format/pipeline as pack_glasses.py).
Older items stay byte-for-byte untouched: new data is only APPENDED to the blob. Idempotent (re-run cuts the blob back to this item only if nothing was packed after it).
usage: python3 tools/cap_v78/pack_cap_v78.py   (needs numpy scipy matplotlib Pillow + restored character, see tools/glasses_v72/head_lib.py), then tools/sync_manifest.py"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72')); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp, cap_mesh as C
ID, NAME, PRICE = 'cap_red_baseball', 'RED BASEBALL CAP', 299
STORE = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'store')
def render_pic(pos, idx, cols, size=264, ss=3):
    nor = rp.normals(pos, idx); cv = rp.Canvas(size, size, ss=ss)
    cv.draw(pos, nor, idx, cols / 255.0, dict(yaw=math.pi * 0.86, pitch=0.22, dist=4.0, center=(0.004, 2.05, -0.095), scale=4.6 * size * ss))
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
