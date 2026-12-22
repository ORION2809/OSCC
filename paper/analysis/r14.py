import sys; sys.path.insert(0,'/home/user/an')
import base,json,numpy as np
from base import B,L,P,S,KEYS
from sklearn.metrics import roc_auc_score as auc
views=L.align([L.load_collections(e,2,s) for e,s in KEYS])
vs=[{k:x for k,x in v.items() if L.LAB[k]!="ocdc"} for v in views]
L.LAB["kept_aside"]="ocdc"
ts=[]
for e,s in KEYS:
    rec,f=L.tiles_of("ocdc",e,s); ts.append((rec,f,{r["name"]:i for i,r in enumerate(rec)}))
names=[r["name"] for r in ts[0][0] if all(r["name"] in t[2] for t in ts)]
r0=[ts[0][0][ts[0][2][n]] for n in names]
k=np.array([0 if r["cls"]=="no tumour" else (2 if r["label"]==1 else 1) for r in r0]); g=np.array([str(r["case"]) for r in r0])
q=[{"bags":[t[1][t[2][n]] for n in names],"y":(k>0).astype(int),"group":g,"stratum":np.array(["one"]*len(g)),"id":np.array(names)} for t in ts]
r=B.run_aware(vs,q,[{}]*4,"frozen"); out={"n":np.bincount(k).tolist(),"slides":len(set(g))}
u,c=np.unique(g,return_inverse=True); rng=np.random.default_rng(0)
W=[np.bincount(rng.integers(0,len(u),len(u)),minlength=len(u))[c] for _ in range(1000)]
for nm,z in(("combination",r["_combined"]),("self-training",r["_scores"])):
    for q_,pos in(("quarter or more",[2]),("under a quarter",[1]),("all tumor",[1,2])):
        m=np.isin(k,[0]+pos); y=(k[m]>0).astype(int); b=[]
        for w in W:
            yy=np.repeat(y,w[m])
            if len(np.unique(yy))==2: b.append(auc(yy,np.repeat(z[m],w[m])))
        out[f"{nm}, {q_}"]=[round(float(x),3) for x in (auc(y,z[m]),*np.percentile(b,[2.5,97.5]))]
z=r["_scores"]; rng=np.random.default_rng(1); s=[]
for _ in range(20):
    a=rng.choice(np.flatnonzero(k==0),10,replace=False); thr=z[a].mean()+1.2816*z[a].std(ddof=1); p=z>thr; m=np.ones(len(k),bool); m[a]=0
    s.append([p[m&(k==j)].mean() for j in(0,1,2)])
out["called positive: none, under a quarter, quarter or more"]=np.round(np.mean(s,0),3).tolist()
json.dump(out,open('r14.json','w'),indent=1); print(json.dumps(out,indent=1))
