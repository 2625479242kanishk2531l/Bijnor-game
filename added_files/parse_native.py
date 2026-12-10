import json, struct, io, numpy as np
H=json.load(open('/home/claude/H.json'))
g=open('/home/claude/g.bin','rb').read(); tx=open('/home/claude/tx.bin','rb').read()
hl=struct.unpack('<I',g[:4])[0]
o=4+hl; o+=(4-o%4)%4
def rd(c,unsigned=False):
    global o
    lo=np.frombuffer(g,dtype=np.uint8,count=c,offset=o).astype(np.int32)
    hi=np.frombuffer(g,dtype=np.uint8,count=c,offset=o+c).astype(np.int32)
    v=lo|(hi<<8)
    o+=c*2
    if not unsigned: v=np.where(v>=32768,v-65536,v)
    return v
def rb(c,dt):
    global o
    a=np.frombuffer(g,dtype=dt,count=c,offset=o).copy(); o+=c; return a
meshes=[]
for m in H['m']:
    n=m['n']
    p=rd(n*3).reshape(n,3).astype(np.float64)*0.001
    t=rd(n*2,True).reshape(n,2).astype(np.float64)/65535.0
    nr=rb(n*3,np.int8).reshape(n,3).astype(np.float64)/127.0
    j=rb(n*4,np.uint8).reshape(n,4)
    w=rb(n*4,np.uint8).reshape(n,4).astype(np.float64)/255.0
    idx=rd(m['i'],True).astype(np.int64)
    meshes.append(dict(id=m['id'],n=n,p=p,t=t,nr=nr,j=j,w=w,idx=idx,tex=tx[m['t']:m['t']+m['l']],alpha=m['a']))
print(o,len(g))
PAR=H['p']; PV=np.array(H['v'])/1000.0
if __name__=='__main__':
    allp=np.concatenate([m['p'] for m in meshes])
    print('bounds',allp.min(0),allp.max(0))
    for m in meshes:
        print(m['id'],m['n'],m['p'].min(0).round(3),m['p'].max(0).round(3),'maxidx',m['idx'].max(),'wsum',m['w'].sum(1).min().round(3),m['w'].sum(1).max().round(3),'bones',sorted(set(m['j'][m['w']>0].tolist())))
