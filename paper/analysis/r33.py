"""R33: was a missed carcinoma read at the wrong resolution? SinaiU-OMP, scores of the method as tested (resolution per image size) against the resolution estimated image by image after the test."""
import json,pickle,os,numpy as np
from scipy.stats import spearmanr
o='/home/user/work/oral/portability/out/'; J=lambda n:{x['name']:x for x in json.load(open(o+n+'/index.json'))}; a,b=J('store_sinai_dense'),J('store_sinai_each_dense')
r=pickle.load(open('/home/user/an/base.pkl','rb'))['T sinai normal and benign lesions against OSCC']; ids,y,z,kind=r['id'],r['y'],r['full'],np.asarray(r['kind'])
q=np.array([b[i]['um']/a[i]['um'] for i in ids]); kd=np.where(y==1,'carcinoma',kind); pool=np.flatnonzero(kd=='normal'); rng=np.random.default_rng(0); C=np.zeros(len(y)); N=np.zeros(len(y))
for _ in range(1000):
    k=rng.choice(pool,10,replace=False); m=np.ones(len(y),bool); m[k]=False; C[m]+=z[m]>z[k].mean()+1.2816*z[k].std(ddof=1); N[m]+=1
c=C/N; out={}
for k in np.unique(kd):
    w=kd==k; g=w&(q>1.5); f=w&(q<1/1.5); s=w&~g&~f; sp=spearmanr(q[w],z[w])
    out[k]={'images':int(w.sum()),'coarser by more than 1.5':[int(g.sum()),round(float(c[g].mean()),3) if g.any() else None],'within 1.5':[int(s.sum()),round(float(c[s].mean()),3)if s.any() else None],'finer':[int(f.sum()),round(float(c[f].mean()),3) if f.any() else None],'rank correlation of ratio and score':round(float(sp[0]),3),'p':float(sp[1])}
ch=json.load(open('results/f1_choice.json')); out['panels']=[{'class':x['cls'],'rule':x['rule'],'used':round(a[x['name']]['um'],3),'image by image':round(b[x['name']]['um'],3)} for x in ch]
json.dump(out,open('results/r33.json','w'),indent=1); print(json.dumps(out))
