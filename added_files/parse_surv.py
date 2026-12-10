import json, numpy as np
def descr(path,b):
    h=0x811C9DC5
    for c in path: h=((h^ord(c))*16777619)&0xFFFFFFFF
    s=(h^0x5D17E3A9)&0xFFFFFFFF
    if s==0: s=1
    a=np.frombuffer(b,dtype=np.uint8).copy()
    # sequential xorshift keystream (vectorize not possible simply) -> python loop with numpy output
    ks=np.empty(len(a),dtype=np.uint8)
    for i in range(len(a)):
        s^=(s<<13)&0xFFFFFFFF; s^=s>>17; s^=(s<<5)&0xFFFFFFFF
        ks[i]=(s>>24)&255
    return (a^ks).tobytes()
if __name__=='__main__':
    import os
    base='/home/claude/proj/app/src/main/assets/'
    p='models/character/bin_05.bin'
    raw=open(base+p,'rb').read()
    import time; t=time.time()
    b=descr(p,raw); print('descr',time.time()-t)
    open('/home/claude/surv_bin.dec','wb').write(b)
