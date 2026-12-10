"""skin-coverage test: every scalp skin point that should be under hair (above the hairline + 4 mm) must lie INSIDE the hair shell (a ray going up crosses the shell an odd number of times)"""
import sys, os, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,os.path.join(HERE,'..','glasses_v72')); sys.path.insert(0,os.path.join(HERE,'..','tops_v15'))
import head_lib as H, hair_mesh as HM, hair_styles_v81 as HS
from fitlib_v81 import crossings
def run(name,build,hl):
    pos,idx=build()[:2]; pos=pos.astype(float); T=pos[idx]
    pr=H.load(); p0,i0=pr(0); P=H.dense(p0,i0,1.95,2.2); P=P[(np.abs(P[:,0])<0.12)]
    sel=[q for q in P if q[1]>hl(math.atan2(q[0]-HM.CX,-(q[2]-HM.CZ)))+0.004]
    Q=np.array(sel); cnt=crossings(T,Q); bad=Q[cnt%2==0]
    print('%-14s scalp points tested %6d, NOT covered %d'%(name,len(Q),len(bad)), ('e.g. '+str(np.round(bad[:3],3).tolist())) if len(bad) else '')
    return len(bad)==0
if __name__=='__main__':
    ok=run('quiff (old)',lambda:HM.build(),lambda a:float(HM.hairline(a)))
    ok&=run('crew',lambda:HS.build('crew'),HS._hl_crew)
    ok&=run('part',lambda:HS.build('part'),HS._hl_part)
    print('COVERAGE OK' if ok else 'COVERAGE PROBLEM')
