"""v94: grass__1_.glb (Sketchfab 'Grass' by Cosmic_dust, CC-BY-4.0) -> assets/models/grass/blades.bin + blades.png
Takes the 4 'GrassLawnAutumn' layers, cuts out the blades (strips) growing inside one small circle, simplifies every blade to 5 rows
(8 triangles) and keeps ~13 blades per layer -> one ~1 m tuft of ~400 triangles. 4 blade photos are packed side by side in one atlas.
Usage: python3 tools/make_grass2.py path/to/grass__1_.glb      (same .bin layout as reeds.bin)"""
import sys, json, struct, numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
d = open(sys.argv[1], 'rb').read(); l = struct.unpack('<I', d[12:16])[0]
j = json.loads(d[20:20 + l]); B = d[20 + l + 8:]; bv = j['bufferViews']; raw = np.frombuffer(B, np.uint8)
def acc(i):
    a = j['accessors'][i]; v = bv[a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = np.dtype({5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]); sz = dt.itemsize * n; st = v.get('byteStride') or sz
    base = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    o = raw[base + np.arange(a['count'])[:, None] * st + np.arange(sz)[None, :]].copy().view(dt).reshape(a['count'], n)
    return o if n > 1 else o[:, 0]
nm = lambda n: np.array(n['matrix'], float).reshape(4, 4).T if 'matrix' in n else np.eye(4)
N = j['nodes']; parent = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
def world(i):
    M = nm(N[i])
    while i in parent: i = parent[i]; M = nm(N[i]) @ M
    return M
node_of = {n['mesh']: i for i, n in enumerate(N) if 'mesh' in n}
def tex_src(mat):
    return j['textures'][j['materials'][mat]['extensions']['KHR_materials_pbrSpecularGlossiness']['diffuseTexture']['index']]['source']
def img(src):
    v = bv[j['images'][src]['bufferView']]
    import io; return Image.open(io.BytesIO(B[v['byteOffset']:v['byteOffset'] + v['byteLength']])).convert('RGBA')
LAYERS = [3, 4, 5, 6]; PER = 13; RADIUS = 0.62; ROWS = [0, .22, .5, .78, 1.0]; WIDEN = 1.7
imgs = [img(tex_src(j['meshes'][m]['primitives'][0]['material'])) for m in LAYERS]
tw = [im.width for im in imgs]; AW = sum(tw); atlas = Image.new('RGBA', (AW, 1024), (0, 0, 0, 0)); xo = 0; offs = []
for im in imgs: atlas.paste(im.resize((im.width, 1024)), (xo, 0)); offs.append(xo); xo += im.width
rng = np.random.default_rng(94); verts = []; idx = []
for li, mi in enumerate(LAYERS):
    m = j['meshes'][mi]; at = m['primitives'][0]['attributes']
    P = acc(at['POSITION']).astype(float); UV = acc(at['TEXCOORD_0']).astype(float); I = acc(m['primitives'][0]['indices']).astype(int).reshape(-1, 3)
    W = (np.c_[P, np.ones(len(P))] @ world(node_of[mi]).T)[:, :3]
    n = len(P); g = coo_matrix((np.ones(len(I) * 2), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n)); nc, lab = connected_components(g, directed=False)
    cen = np.array([0.0, 0.0])                     # lawn centre (x, z)
    roots = np.array([W[lab == c][np.argmin(W[lab == c][:, 1])] for c in range(nc)])
    near = [c for c in range(nc) if np.hypot(roots[c, 0] - cen[0], roots[c, 2] - cen[1]) < RADIUS]
    rng.shuffle(near); picked = 0
    for c in near:
        vs = np.where(lab == c)[0]
        L = vs[UV[vs, 0] < .5]; R = vs[UV[vs, 0] >= .5]
        if len(L) != len(R) or len(L) < 4: continue
        L = L[np.argsort(UV[L, 1])]; R = R[np.argsort(UV[R, 1])]
        # nearest source row for each wanted v (v = 0..1 along the blade)
        sel = [int(np.argmin(np.abs(UV[L, 1] - r))) for r in ROWS]
        base = len(verts); u0 = offs[li] / AW; u1 = (offs[li] + tw[li]) / AW
        for s in sel:
            a, b = W[L[s]], W[R[s]]; mid = (a + b) / 2
            for k, p in enumerate((mid + (a - mid) * WIDEN, mid + (b - mid) * WIDEN)):
                verts.append((p, UV[L[s], 1], u0 if k == 0 else u1))
        for r in range(len(sel) - 1):
            a = base + r * 2; idx += [a, a + 1, a + 2, a + 2, a + 1, a + 3]
        picked += 1
        if picked >= PER: break
V = np.array([v[0] for v in verts]); vv = np.array([v[1] for v in verts]); uu = np.array([v[2] for v in verts])
V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; V[:, 2] -= (V[:, 2].min() + V[:, 2].max()) / 2; V[:, 1] = np.maximum(V[:, 1], 0); H = V[:, 1].max(); V /= H     # 1.0 m tall tuft, centred on the lawn centre
h = np.clip(V[:, 1], 0, 1)
col = np.array([.62, .68, .38])[None] * (1 - h[:, None]) + np.array([1.0, 0.98, 0.62])[None] * h[:, None]
nor = np.tile([0, 1., 0], (len(V), 1)); out = np.zeros((len(V), 12), '<f4')
out[:, 0:3] = V; out[:, 3:6] = nor; out[:, 6] = uu; out[:, 7] = vv; out[:, 8:11] = col; out[:, 11] = h
idx = np.array(idx, '<u4')
open('app/src/main/assets/models/grass/blades.bin', 'wb').write(struct.pack('<II', len(V), len(idx)) + out.tobytes() + idx.tobytes())
atlas.save('app/src/main/assets/models/grass/blades.png', optimize=True)
print('verts', len(V), 'tris', len(idx) // 3, 'height m (before scale)', H, 'width', V[:, 0].max() - V[:, 0].min(), 'atlas', atlas.size)
