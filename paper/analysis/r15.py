import sys; sys.path.insert(0,'/home/user/an')
import pickle,json,numpy as np
import base; from subgroups import sites,SITES_TCGA
from sklearn.metrics import roc_auc_score as auc
R=pickle.load(open('base.pkl','rb')); d={r['id']:r for r in json.load(open('/home/user/work/oral/portability/lists/gumed_slides.json'))}
def go(y,g,z,ref):
    ok=~np.isnan(ref); y,g,z,ref=y[ok],g[ok],z[ok],ref[ok]
    o={"slides":[int((y==0).sum()),int(y.sum())],"cases":[len(set(g[y==0])),len(set(g[y==1]))]}
    if min(o["cases"])<5: return o
    rng=np.random.default_rng(0); u,c=np.unique(g,return_inverse=True); b=[]
    for _ in range(2000):
        w=np.bincount(rng.integers(0,len(u),len(u)),minlength=len(u))[c]; yy=np.repeat(y,w)
        if len(np.unique(yy))==2: b.append((auc(yy,np.repeat(z,w)),auc(yy,np.repeat(ref,w))))
    b=np.array(b); p=lambda v:[round(float(x),3) for x in np.percentile(v,[2.5,97.5])]
    o.update({"method":[round(auc(y,z),3)]+p(b[:,0]),"in-domain":[round(auc(y,ref),3)]+p(b[:,1]),"difference":[round(auc(y,z)-auc(y,ref),3)]+p(b[:,0]-b[:,1])}); return o
out={}
for k in("tcga","cptac","gumed, non-tumour against carcinoma","T gumed benign"):
    r=R[k]; y,g,z=r['y'],r['g'],r['full']; ref=max(r['ref'][:2],key=lambda v:auc(y[~np.isnan(v)],v[~np.isnan(v)]))
    if k in("tcga","cptac"):
        s=sites(k,{"group":g})
        for n in("all","mouth","larynx","throat"):
            m=(s==n)|(n=="all"); out[f"{k}, {n}"]=go(y[m],g[m],z[m],ref[m])
    else:
        o=np.array([d[i]['organ'].lower() for i in r['id']]); mo=np.isin(o,SITES_TCGA["mouth"])
        out[k+", all"]=go(y,g,z,ref); m=(y==0)|mo; out[k+", mouth carcinomas, all negatives"]=go(y[m],g[m],z[m],ref[m]); out[k+", mouth only"]=go(y[mo],g[mo],z[mo],ref[mo])
        m=(y==0)|~mo; out[k+", other carcinomas, all negatives"]=go(y[m],g[m],z[m],ref[m])
json.dump(out,open('r15.json','w'),indent=1)
for k,v in out.items(): print(k,v)
