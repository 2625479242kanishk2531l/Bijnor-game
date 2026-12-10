#!/usr/bin/env python3
"""verify_store2.py - checks the packed store.json: old items byte-identical to the pre-pack copy (arg1), new items structurally valid,
and renders every shoe together with the jeans straight from the packed blob (arg2 = png)."""
import sys, os, json, base64, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tops_v15'))
import rp
from PIL import Image
new = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app/src/main/assets/store/store.json')))
old = json.load(open(sys.argv[1])); nb = base64.b64decode(new['bin']); ob = base64.b64decode(old['bin'])
def seg(it, b):
    n, ni = it['n'], it['i']; r = [(it['idx'], ni * 2), (it['si'], n * 4), (it['sw'], n * 4), (it['col'], n * 3)] + [(o, n * 12) for o in it['fit'].values()]
    return [bytes(b[o:o + l]) for o, l in r]
oi = {i['id']: i for i in old['items']}; ni_ = {i['id']: i for i in new['items']}
ok = True
for k, it in oi.items():
    same = seg(it, ob) == seg(ni_[k], nb) and {a: b for a, b in it.items() if a not in ('idx', 'si', 'sw', 'col', 'fit')} == {a: b for a, b in ni_[k].items() if a not in ('idx', 'si', 'sw', 'col', 'fit')}
    print('old item', k, 'byte-identical:', same); ok &= same
for k in ni_:
    if k in oi: continue
    it = ni_[k]; n = it['n']; idx = np.frombuffer(nb, '<u2', it['i'], it['idx']); si = np.frombuffer(nb, 'u1', n * 4, it['si']).reshape(n, 4); sw = np.frombuffer(nb, 'u1', n * 4, it['sw']).reshape(n, 4)
    pos = np.frombuffer(nb, '<f4', n * 3, it['fit']['survivor']).reshape(n, 3)
    chk = dict(cat=it['cat'] == 'shoes', idx_in_range=int(idx.max()) < n, tri_multiple_of_3=it['i'] % 3 == 0, aligned=all(o % 4 == 0 for o in [it['idx'], it['si'], it['sw'], it['col'], it['fit']['survivor']]),
               bones_only_3_4=set(np.unique(si[:, 0])) == {3, 4}, weights_255=bool((sw[:, 0] == 255).all() and (sw[:, 1:] == 0).all()), finite=bool(np.isfinite(pos).all()),
               in_blob=max(it['idx'] + it['i'] * 2, it['fit']['survivor'] + n * 12, it['col'] + n * 3) <= len(nb), thumb=len(it['thumb']) > 500,
               pic=os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app/src/main/assets/store', k + '.jpg')),
               ground_y=round(float(pos[:, 1].min()), 4), top_y=round(float(pos[:, 1].max()), 4))
    print('new item', k, chk); ok &= all(v for v in chk.values() if isinstance(v, bool))
print('ALL OK' if ok else 'PROBLEM')
if len(sys.argv) > 2:
    j = ni_['jeans_blue_denim']; jp = np.frombuffer(nb, '<f4', j['n'] * 3, j['fit']['survivor']).reshape(-1, 3); ji = np.frombuffer(nb, '<u2', j['i'], j['idx']).reshape(-1, 3).astype(int)
    jc = np.frombuffer(nb, 'u1', j['n'] * 3, j['col']).reshape(-1, 3).astype(float) / 255
    ims = []
    for sid in [i for i in ni_ if ni_[i].get('cat') == 'shoes']:
        s = ni_[sid]; sp = np.frombuffer(nb, '<f4', s['n'] * 3, s['fit']['survivor']).reshape(-1, 3); si_ = np.frombuffer(nb, '<u2', s['i'], s['idx']).reshape(-1, 3).astype(int)
        sc = np.frombuffer(nb, 'u1', s['n'] * 3, s['col']).reshape(-1, 3).astype(float) / 255
        P = np.concatenate([jp, sp]); I = np.concatenate([ji, si_ + len(jp)]); C = np.concatenate([jc, sc]); nor = rp.normals(P, I)
        cv = rp.Canvas(420, 420, ss=2); cv.draw(P, nor, I, C, dict(yaw=math.pi * 0.8, pitch=-0.2, dist=4.0, center=(0.0, 0.25, -0.03), scale=1.5 * 420 * 2)); ims.append(cv.save('/tmp/_w.png'))
    W = Image.new('RGB', (420 * len(ims), 420))
    for i, im in enumerate(ims): W.paste(im, (i * 420, 0))
    W.save(sys.argv[2])
