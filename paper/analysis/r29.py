"""R29 of PLAN_22DEC.md, 10%: ablation.pool on SinaiU-OMP in the version tested first, as in the published comparison (five draws, two sets of ten)."""
import sys,json; sys.path.insert(0,'/home/user/an'); import base as Z,numpy as np,ablation as Q; from prevalence import draw
vs,ts=Z.allsets()['T sinai normal against OSCC']; y=ts[0]['y']; rng=np.random.default_rng(1)
own={k:float(np.mean(v)) for k,v in Q.pool(vs,ts,5,rng).items()}; acc={k:[] for k in Q.ROWS}
for _ in range(5):
    i=draw(ts[0],.10,rng); k=np.zeros(len(y),bool); k[i]=True
    for a,v in Q.pool(vs,[Z.B.pick(t,k) for t in ts],2,rng).items(): acc[a]+=v
ten={k:float(np.mean(v)) for k,v in acc.items()}; print(own); print(ten); json.dump({'own':own,'tenth':ten},open('/home/user/an2/r29.json','w'),indent=1)
