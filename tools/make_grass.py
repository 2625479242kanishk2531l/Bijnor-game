"""v93: grass.glb (Sketchfab, node 'Grass_Reeds_LOD0_Grass_Reeds_0') -> assets/models/grass/reeds.bin + reeds.png
Usage: python3 tools/make_grass.py path/to/grass.glb
reeds.bin = int32 nv, int32 ni, nv * 12 float32 (pos3 nor3 uv2 col3 flex1, same layout as TreeSystem), ni * uint32 indices.
Tuft is centred, 1.0 m tall (instance scale = height in metres), colour = baked root(dark green) -> tip(yellow) gradient, flex = height 0..1."""
import sys, json, struct, numpy as np
from PIL import Image
d = open(sys.argv[1], 'rb').read(); l = struct.unpack('<I', d[12:16])[0]
j = json.loads(d[20:20 + l]); B = d[20 + l + 8:]; bv = j['bufferViews']
def acc(i):
    a = j['accessors'][i]; v = bv[a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = np.dtype({5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]); st = v.get('byteStride') or dt.itemsize * n
    base = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    o = np.stack([np.frombuffer(B, dt, n, base + k * st) for k in range(a['count'])])
    return o if n > 1 else o[:, 0]
nm = lambda n: np.array(n['matrix'], float).reshape(4, 4).T if 'matrix' in n else np.eye(4)
N = j['nodes']; M = nm(N[0]) @ nm(N[1]) @ nm(N[2]) @ nm(N[3])
P = acc(0).astype(float); I = acc(5).astype('<u4'); UV = acc(3).astype(float); NO = acc(1).astype(float)
W = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]; NW = NO @ M[:3, :3].T; NW /= np.linalg.norm(NW, axis=1, keepdims=True)
W[:, 0] -= (W[:, 0].min() + W[:, 0].max()) / 2; W[:, 2] -= (W[:, 2].min() + W[:, 2].max()) / 2
W[:, 1] = np.maximum(W[:, 1], 0); W /= W[:, 1].max()
h = np.clip(W[:, 1], 0, 1); NW = NW * .35 + np.array([0, 1, 0.]) * .65; NW /= np.linalg.norm(NW, axis=1, keepdims=True)
col = np.array([.34, .40, .14])[None] * (1 - h[:, None] ** .8) + np.array([.80, .76, .38])[None] * h[:, None] ** .8
V = np.zeros((len(W), 12), '<f4'); V[:, 0:3] = W; V[:, 3:6] = NW; V[:, 6:8] = UV; V[:, 8:11] = col; V[:, 11] = h
open('app/src/main/assets/models/grass/reeds.bin', 'wb').write(struct.pack('<II', len(W), len(I)) + V.tobytes() + I.tobytes())
img = j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']; v = bv[j['images'][j['textures'][img]['source']]['bufferView']]
open('/tmp/_reeds.png', 'wb').write(B[v['byteOffset']:v['byteOffset'] + v['byteLength']])
Image.open('/tmp/_reeds.png').convert('RGBA').resize((512, 512), Image.LANCZOS).save('app/src/main/assets/models/grass/reeds.png', optimize=True)
