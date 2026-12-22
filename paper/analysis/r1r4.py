import pickle,json,re,numpy as np
from quickauc import auc
d=pickle.load(open('base.pkl','rb')); out={}
v=d['alexandria 100x']; y,z,g,ids=v['y'],v['full'],v['g'],v['id']
num=np.array([int(re.search(r'Case (\d+)',i).group(1)) for i in ids])
seenN,seenC=set(range(1,29)),set(range(1,5))
keep=np.array([not((c==0 and n in seenN) or (c==1 and n in seenC)) for c,n in zip(y,num)])
rng=np.random.default_rng(0)
def ci(y,z,g,n=2000):
    ug,inv=np.unique(g,return_inverse=True); I=[np.flatnonzero(inv==i) for i in range(len(ug))]; o=[]
    while len(o)<n:
        s=np.concatenate([I[i] for i in rng.integers(0,len(ug),len(ug))])
        if y[s].min()<y[s].max(): o.append(auc(y[s],z[s]))
    return [round(float(x),3) for x in np.quantile(o,[.025,.975])]
for nm,k in (('all',np.ones(len(y),bool)),('cases not seen in development',keep),('cases seen in development',~keep)):
    refz=max((v['ref'][j] for j in (0,1)),key=lambda r:auc(y,r))
    out['R1 '+nm]={'images':[int((y[k]==0).sum()),int((y[k]==1).sum())],'cases':[len(set(num[k&(y==0)])),len(set(num[k&(y==1)]))],'method':[round(float(auc(y[k],z[k])),3),ci(y[k],z[k],g[k])],'reference':round(float(auc(y[k],refz[k])),3)}
    print(nm,out['R1 '+nm])
print('R4')
for k in ['cptac','alexandria 100x','alexandria 400x','T sinai normal against OSCC','T sinai normal and benign lesions against OSCC','gumed, non-tumour against carcinoma','T gumed benign','T gumed all','tcga','ocdc','orchid','orchid_osmf','rahman100','rahman400','ndbfine','ndbcoarse']:
    y,z=d[k]['y'],d[k]['full']; neg=np.flatnonzero(y==0); r={}
    for m in (10,20,50):
        if len(neg)<m+15: continue
        S=[]
        for _ in range(1000):
            a=rng.choice(neg,m,replace=False); t=z[a].mean()+1.2816*z[a].std(ddof=1); mk=np.ones(len(y),bool); mk[a]=False
            S.append(((z[mk&(y==1)]>t).mean(),(z[mk&(y==0)]<=t).mean()))
        S=np.array(S); r[m]={'sens':[round(float(x),2) for x in (S[:,0].mean(),*np.quantile(S[:,0],[.05,.95]))],'spec':[round(float(x),2) for x in (S[:,1].mean(),*np.quantile(S[:,1],[.05,.95]))]}
    # specificity at 95% sensitivity (needs labels)
    th=np.quantile(z[y==1],.05); r['spec_at_95_sens']=round(float((z[y==0]<th).mean()),3)
    out['R4 '+k]=r; print(k,r)
json.dump(out,open('r1r4.json','w'),indent=1)
