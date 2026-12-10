#!/usr/bin/env python3
"""pack_glasses_v73.py - appends two more glasses (cat "glasses") to assets/store/store.json + store pictures + thumbs, then run tools/sync_manifest.py.
  GOLD AVIATOR SHADES  (style gold_aviator: gold wire teardrop frame, amber -> orange lens)
  RED ROUND SHADES     (style red_round:    glossy red round frame, cyan / teal mirror lens)
Both are fitted to the survivor's own face exactly like the v72 BLACK WAYFARER SHADES (glasses_mesh.py, style numbers in STYLES).
All other items (incl. the wayfarer) stay byte-for-byte untouched: new data is only APPENDED to the blob. Idempotent: if one of the two ids already exists
the blob is cut back to the first of them and both are written again. Safety: if any OTHER item was packed after them (later glasses),
the script stops with an error instead of destroying that data - only the newest pack_glasses_v*.py may be re-run.
usage: python3 tools/glasses_v72/pack_glasses_v73.py   (needs numpy scipy matplotlib Pillow and the restored character, see head_lib.py)"""
import sys, os, io, json, base64
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'tops_v15'))
import numpy as np
from PIL import Image
import pack_glasses as P, glasses_mesh as G
NEW = [('gold_aviator', 'sunglasses_gold_aviator', 'GOLD AVIATOR SHADES', 299),
       ('red_round', 'sunglasses_red_round', 'RED ROUND SHADES', 299)]
STORE = P.STORE

def main():
    sj = os.path.join(STORE, 'store.json'); d = json.load(open(sj)); blob = bytearray(base64.b64decode(d['bin']))
    ids = [n[1] for n in NEW]
    old = [it for it in d['items'] if it['id'] in ids]
    if old:
        cut = min(min(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) for it in old)
        others = [it for it in d['items'] if it['id'] not in ids]
        late = [it['id'] for it in others if max(it['idx'], it['si'], it['sw'], it['col'], *it['fit'].values()) >= cut]
        if late: sys.exit('ERROR: refusing to cut the blob back to %d: items %s were packed AFTER the item(s) being re-packed and their data would be destroyed.\n'
                          'Only the LAST packed glasses can be re-packed (run the newest pack_glasses_v*.py).' % (cut, late))
        del blob[cut:]
    items = [it for it in d['items'] if it['id'] not in ids]
    def align():
        while len(blob) % 4: blob.append(0)
    for style, ID, NAME, PRICE in NEW:
        G.use(style)
        pos, idx, cols, si, sw, tag, fit = G.build(True); n = len(pos); assert n < 65535 and int(idx.max()) < n
        align(); idx_off = len(blob); blob += idx.astype('<u2').tobytes()
        si_off = len(blob); blob += si.astype('u1').tobytes()
        sw_off = len(blob); blob += sw.astype('u1').tobytes()
        col_off = len(blob); blob += cols.astype('u1').reshape(-1).tobytes()
        align(); pos_off = len(blob); blob += pos.astype('<f4').reshape(-1).tobytes()
        im = P.render_pic(pos.astype(float), idx, cols); jp = os.path.join(STORE, ID + '.jpg'); im.convert('RGB').save(jp, 'JPEG', quality=90)
        buf = io.BytesIO(); Image.open(jp).convert('RGB').resize((132, 132), Image.LANCZOS).save(buf, 'JPEG', quality=80)
        items.append(dict(id=ID, name=NAME, cat='glasses', price=PRICE, new=True, thumb=base64.b64encode(buf.getvalue()).decode(),
                          n=int(n), i=int(len(idx) * 3), idx=idx_off, si=si_off, sw=sw_off, col=col_off, fit={'survivor': pos_off}))
    align()
    out = dict(d); out['items'] = items; out['bin'] = base64.b64encode(bytes(blob)).decode()
    json.dump(out, open(sj, 'w'), separators=(',', ':'))
    tp = os.path.join(STORE, 'tmp_pic.png')
    if os.path.exists(tp): os.remove(tp)
    print('items', len(items), '| store.json', os.path.getsize(sj), 'bytes | glasses:', [i['id'] for i in items if i.get('cat') == 'glasses'])
if __name__ == '__main__': main()
