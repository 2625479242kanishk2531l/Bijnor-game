#!/usr/bin/env python3
"""pack_hair_v81.py - appends the 2 new hairstyles (BLACK CREW CUT, BROWN SIDE PART; cat "cap" = CAPS section) to assets/store/store.json + store pictures + thumbs.
Everything already in store.json stays byte-for-byte unchanged (new data is only APPENDED to the blob). Idempotent: if the two items are already packed AT THE END of the blob they are cut off and packed again.
usage: python3 tools/cap_v78/pack_hair_v81.py  (needs the restored character, see protect_character.py), then python3 tools/sync_manifest.py"""
import sys, os, io, json, base64
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'glasses_v72')); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import hair_styles_v81 as HS, pack_hair_v78 as PH
STORE = PH.STORE
def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = bytearray(base64.b64decode(d['bin']))
    mine = [HS.STYLES[k]['id'] for k in HS.STYLES]
    old = [it for it in d['items'] if it['id'] in mine]
    if old:
        cut = min(min(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) for it in old)
        late = [it['id'] for it in d['items'] if it['id'] not in mine and max(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) >= cut]
        if late: sys.exit('ERROR: items %s sit after the new hairstyles; refusing to cut the blob.' % late)
        del blob[cut:]
    items = [it for it in d['items'] if it['id'] not in mine]
    def align():
        while len(blob) % 4: blob.append(0)
    for key in HS.STYLES:
        st = HS.STYLES[key]; pos, idx, cols, si, sw = HS.build(key, True); n = len(pos); assert n < 65535 and int(idx.max()) < n
        align(); idx_off = len(blob); blob.extend(idx.astype('<u2').tobytes()); si_off = len(blob); blob.extend(si.astype('u1').tobytes())
        sw_off = len(blob); blob.extend(sw.astype('u1').tobytes()); col_off = len(blob); blob.extend(cols.astype('u1').reshape(-1).tobytes())
        align(); pos_off = len(blob); blob.extend(pos.astype('<f4').reshape(-1).tobytes())
        im = PH.render_pic(pos.astype(float), idx, cols); jp = os.path.join(STORE, st['id'] + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        items.append(dict(id=st['id'], name=st['name'], cat='cap', price=st['price'], new=True, thumb=base64.b64encode(buf.getvalue()).decode(),
                          n=int(n), i=int(len(idx) * 3), idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off})); align()
    out = dict(d); out['items'] = items; out['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('items', len(items), '| store.json', os.path.getsize(sj), 'bytes | cap-section:', [i['id'] for i in items if i.get('cat') == 'cap'])
if __name__ == '__main__': main()
