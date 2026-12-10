import json, io, base64, os, struct, numpy as np
from PIL import Image
from retarget import *
from parse_surv import descr
ASSETS='/home/claude/proj/app/src/main/assets/'
ORDER=['head','eyeR','eyeL','brow','lash','tong','tup','tlo','shirt','vest','tie','pants','shoes','leg','arm','cap']
byid={m['id']:m for m in meshes}
texfiles=[]; 
def write_asset(rel,data):
    path='models/character/'+rel
    open(ASSETS+path,'wb').write(descr(path,data))
# --- textures
for k,id_ in enumerate(ORDER):
    m=byid[id_]
    im=Image.open(io.BytesIO(m['tex']))
    im=im.convert('RGBA' if m['alpha'] else 'RGB')
    b=io.BytesIO(); im.save(b,'PNG',optimize=True)
    name='kn_%s.png'%id_; texfiles.append(name); write_asset(name,b.getvalue())
# --- game-format 12-bone retargeted
bin_=bytearray(); prims=[]
for k,id_ in enumerate(ORDER):
    m=byid[id_]; P,N,gj,gw=retarget_mesh(m); n=m['n']
    e={'n':n,'i':len(m['idx']),'mat':k}
    e['pos']=len(bin_); bin_+=P.astype('<f4').tobytes()
    e['nor']=len(bin_); bin_+=np.clip(np.round(N*127),-127,127).astype(np.int8).tobytes()
    e['uv']=len(bin_); bin_+=m['t'].astype('<f4').tobytes()
    e['idx']=len(bin_); bin_+=m['idx'].astype('<u2').tobytes()
    e['si']=len(bin_); bin_+=gj.astype(np.uint8).tobytes()
    e['sw']=len(bin_); bin_+=np.clip(np.round(gw*255),0,255).astype(np.uint8).tobytes()
    prims.append(e)
meta={'bones':SV['bones'],'rifle':SV['rifle'],'rel':SV['rel'],'bind':SV['bind'],'prims':prims,'tex':texfiles,'bin':'kanishk.bin'}
write_asset('kanishk.bin',bytes(bin_)); write_asset('kanishk.json',json.dumps(meta).encode())
print('kanishk.bin',len(bin_))
# --- native 18-bone (for the rifle showcase)
nb=bytearray(); nprims=[]
for k,id_ in enumerate(ORDER):
    m=byid[id_]; n=m['n']
    e={'n':n,'i':len(m['idx']),'mat':k}
    e['pos']=len(nb); nb+=m['p'].astype('<f4').tobytes()
    e['nor']=len(nb); nb+=np.clip(np.round(m['nr']*127),-127,127).astype(np.int8).tobytes()
    e['uv']=len(nb); nb+=m['t'].astype('<f4').tobytes()
    e['idx']=len(nb); nb+=m['idx'].astype('<u2').tobytes()
    e['si']=len(nb); nb+=m['j'].astype(np.uint8).tobytes()
    e['sw']=len(nb); nb+=np.clip(np.round(m['w']*255),0,255).astype(np.uint8).tobytes()
    nprims.append(e)
# gun
s=open('/home/claude/preview_js.txt').read()
GV=base64.b64decode(open('/home/claude/gun_b64.txt').read()); GI=base64.b64decode(open('/home/claude/GI64.txt').read()); GT=base64.b64decode(open('/home/claude/GT64.txt').read())
print('gun',len(GV),len(GI),len(GT))
gunV=len(nb); nb+=GV; gunI=len(nb); nb+=GI
gi=Image.open(io.BytesIO(GT)); print('gun tex',gi.size,gi.mode)
b=io.BytesIO(); gi.convert('RGB').save(b,'PNG',optimize=True); write_asset('kn_gun.png',b.getvalue())
nmeta={'parents':PAR,'pv':PV.tolist(),'prims':nprims,'tex':texfiles,'bin':'kn_native.bin','gunV':gunV,'gunI':gunI,'gunNV':2801,'gunNI':6855,'gunTex':'kn_gun.png'}
write_asset('kn_native.bin',bytes(nb)); write_asset('kn_native.json',json.dumps(nmeta).encode())
print('native bin',len(nb))
