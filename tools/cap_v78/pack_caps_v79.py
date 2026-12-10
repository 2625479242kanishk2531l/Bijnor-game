#!/usr/bin/env python3
"""pack_caps_v79.py (v80 designs) - re-packs the tail of assets/store/store.json: RED BASEBALL CAP (re-fitted), NEW BROWN FLAT CAP, GREY WOOL BEANIE, then the BLONDE QUIFF hairstyle (re-fitted).
All items packed BEFORE the red cap stay byte-for-byte unchanged (blob is cut at the red cap's first byte and appended again). Then run tools/sync_manifest.py.
usage: python3 tools/cap_v78/pack_caps_v79.py"""
import sys, os, io, json, base64, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72')); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import rp, caps_v80 as K, hair_mesh as HM, pack_cap_v78 as PC, pack_hair_v78 as PH
STORE = PC.STORE
def render_cap(pos, idx, cols, size=264, ss=3):
    nor = rp.normals(pos, idx); cv = rp.Canvas(size, size, ss=ss)
    cv.draw(pos, nor, idx, cols / 255.0, dict(yaw=math.pi * 0.86, pitch=0.22, dist=4.0, center=(0.0, 2.08, -0.09), scale=3.0 * size * ss))
    return cv.save(os.path.join(STORE, 'tmp_pic.png'))
def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = bytearray(base64.b64decode(d['bin']))
    mine = ['cap_red_baseball', 'cap_black_snapback', 'cap_brown_flat', 'cap_grey_beanie', 'hair_blonde_quiff']
    old = [it for it in d['items'] if it['id'] in mine]
    cut = min(min(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) for it in old)
    late = [it['id'] for it in d['items'] if it['id'] not in mine and max(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) >= cut]
    if late: sys.exit('ERROR: items %s sit after the cap data; refusing to cut the blob.' % late)
    del blob[cut:]; items = [it for it in d['items'] if it['id'] not in mine]
    def align():
        while len(blob) % 4: blob.append(0)
    def add(id_, name, price, cat, geo, render):
        pos, idx, cols, si, sw = geo; n = len(pos); assert n < 65535 and int(idx.max()) < n
        align(); idx_off = len(blob); blob.extend(idx.astype('<u2').tobytes()); si_off = len(blob); blob.extend(si.astype('u1').tobytes())
        sw_off = len(blob); blob.extend(sw.astype('u1').tobytes()); col_off = len(blob); blob.extend(cols.astype('u1').reshape(-1).tobytes())
        align(); pos_off = len(blob); blob.extend(pos.astype('<f4').reshape(-1).tobytes())
        im = render(pos.astype(float), idx, cols); jp = os.path.join(STORE, id_ + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        items.append(dict(id=id_, name=name, cat=cat, price=price, new=True, thumb=base64.b64encode(buf.getvalue()).decode(), n=int(n), i=int(len(idx) * 3),
                          idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off})); align()
    for key in ('red_baseball', 'brown_flat', 'grey_beanie'):
        st = K.STYLES[key]; add(st['id'], st['name'], st['price'], 'cap', K.build(key, True), render_cap)
    add('hair_blonde_quiff', 'BLONDE QUIFF FADE', 399, 'cap', HM.build(True), PH.render_pic)
    out = dict(d); out['items'] = items; out['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('items', len(items), '| store.json', os.path.getsize(sj), 'bytes | cap-section:', [i['id'] for i in items if i.get('cat') == 'cap'])
if __name__ == '__main__': main()
