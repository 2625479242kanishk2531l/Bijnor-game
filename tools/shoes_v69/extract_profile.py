#!/usr/bin/env python3
"""extract_profile.py - one-off: measures the survivor's OWN foot envelope (slice hulls along z) and writes foot_profile.json.
Only numbers (an outline per 3 mm slice) are stored - no vertex of the licensed character mesh is copied.
Needs the character files unscrambled to a temp folder (python3 tools/protect_character.py restore -> source_assets/character_restored)."""
import sys, os, json, numpy as np
from scipy.spatial import ConvexHull
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'source_assets', 'character_restored')
m = json.load(open(os.path.join(src, 'survivor.json'))); b = open(os.path.join(src, 'bin_05.bin'), 'rb').read()
p = m['prims'][9]; n = p['n']
pos = np.frombuffer(b, '<f4', n * 3, p['pos']).reshape(n, 3).astype(float)
idx = np.frombuffer(b, '<u2', p['i'], p['idx']).reshape(-1, 3)
R = pos[:, 0] > 0                                   # right foot (bone 4); left foot is its mirror
keep = R[idx].all(1); tri = idx[keep]
a, bb, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
pts = np.concatenate([pos[R], (a + bb + c) / 3, (a + bb) / 2, (bb + c) / 2, (c + a) / 2,
                      (2 * a + bb) / 3, (a + 2 * bb) / 3, (2 * bb + c) / 3, (bb + 2 * c) / 3, (2 * c + a) / 3, (c + 2 * a) / 3])
zs = np.arange(-0.2235, 0.0945, 0.003); out = []
for z in zs:
    s = pts[np.abs(pts[:, 2] - z) <= 0.0032]
    if len(s) < 6: continue
    xy = s[:, :2]
    try: h = ConvexHull(xy)
    except Exception: continue
    out.append(dict(z=round(float(z), 4), hull=[[round(float(x), 5), round(float(y), 5)] for x, y in xy[h.vertices]]))
json.dump(dict(note='right-foot slice hulls (x,y) every 3 mm along z; toe = -z', slices=out), open(os.path.join(os.path.dirname(__file__), 'foot_profile.json'), 'w'), separators=(',', ':'))
print(len(out), 'slices', out[0]['z'], out[-1]['z'])
