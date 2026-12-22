import sys; sys.path.insert(0,'/home/user/an')
import base, json, numpy as np
from base import B,L,P,S,KEYS
import adapt2 as A
from sklearn.metrics import roc_auc_score as auc
from stream_features import load_store
from collections import Counter
views=L.align([L.load_collections(e,2,s) for e,s in KEYS])
vs=[{k:x for k,x in v.items() if L.LAB[k]!="ndb"} for v in views]
L.LAB["kept_aside"]="ndb"
out={}
def get(split):
    ts=[]
    for e,s in KEYS:
        rec,f=L.tiles_of("ndb",e,s); d={r["name"]:i for i,r in enumerate(rec)}
        ts.append((rec,f[:] if isinstance(f,list) else f,d))
    names=[r["name"] for r in ts[0][0] if r["split"]==split and all(r["name"] in t[2] for t in ts)]
    r0=[ts[0][0][ts[0][2][n]] for n in names]
    cls=np.array([r["cls"] for r in r0]); g=np.array([str(r.get("case") or r["name"]) for r in r0])
    return [{"bags":[t[1][t[2][n]] for n in names],"y":(cls=="OSCC").astype(int),"group":g,"stratum":np.array(["one"]*len(g)),"id":np.array(names),"cls":cls} for t in ts]
def boot(y,g,zs,n=1000):
    rng=np.random.default_rng(0); u,c=np.unique(g,return_inverse=True); res=[]
    for _ in range(n):
        w=np.bincount(rng.integers(0,len(u),len(u)),minlength=len(u))[c]
        yy=np.repeat(y,w)
        if len(np.unique(yy))<2: continue
        res.append([auc(yy,np.repeat(z,w)) for z in zs])
    return np.array(res)
W,O,D="Leukoplakia without dysplasia","OSCC","Leukoplakia with dysplasia"
for sp in("fine","coarse"):
    t=get(sp); cls=t[0]["cls"]; print(sp,Counter(cls),{k:len(set(t[0]["group"][cls==k])) for k in set(cls)})
    for name,neg in(("with dysplasia",[D]),("without dysplasia",[W]),("both",[D,W])):
        k=np.isin(cls,neg+[O]); q=[B.pick(x,k) for x in t]; y,g=q[0]["y"],q[0]["group"]
        r=B.run_aware(vs,q,[{}]*4,"frozen"); refs=[S.inside_scores(x) for x in q[:2]]
        ok=~np.isnan(refs[0]); ref=max(refs,key=lambda z:auc(y[ok],z[ok]))
        full,ens=P.ranks(r["_scores"]),P.ranks(r["_combined"])
        b=boot(y[ok],g[ok],[ens[ok],full[ok],ref[ok]]); pc=lambda v:[round(float(x),3) for x in np.percentile(v,[2.5,97.5])]
        o={"n":[int((y==0).sum()),int(y.sum())],"cases":[len(set(g[y==0])),len(set(g[y==1]))],"combination":[round(auc(y,ens),3)]+pc(b[:,0]),"self-training":[round(auc(y,full),3)]+pc(b[:,1]),"in-domain":[round(auc(y[ok],ref[ok]),3)]+pc(b[:,2]),"self-training minus in-domain":[round(auc(y[ok],full[ok])-auc(y[ok],ref[ok]),3)]+pc(b[:,1]-b[:,2])}
        own=B.own_features(q); c=q[0]["cls"]; rng=np.random.default_rng(1)
        for kn in neg:
            zz=[]
            for _ in range(20):
                a=rng.choice(np.flatnonzero(c==kn),10,replace=False); z=A.safe_adapt(own,r["_combined"],g,a,soft=25.); m=np.ones(len(y),bool); m[a]=0
                row=[auc(y[m],z[m])]
                thr=z[a].mean()+1.2816*z[a].std(ddof=1); p=z>thr
                row+= [p[m&(y==1)].mean()]+[p[m&(c==x)].mean() if (m&(c==x)).any() else np.nan for x in(D,W)]
                zz.append(row)
            o["anchored on "+kn]=dict(zip(["auroc","sensitivity","dysplasia called positive","no dysplasia called positive"],np.round(np.nanmean(zz,0),3).tolist()))
        out[f"{sp}, {name}"]=o; print(sp,name,json.dumps(o,indent=0),flush=True)
json.dump(out,open('/home/user/an/r12.json','w'),indent=1)
