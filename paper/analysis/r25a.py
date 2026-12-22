"""R25, R26, R27 and R29 (own prevalence) of PLAN_22DEC.md, from the stored scores; the ten-label models are fitted here."""
import sys,os,pickle,json; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import numpy as np, warnings, multiprocessing as mp; warnings.filterwarnings('ignore')
import base as Z; from sklearn.metrics import roc_auc_score as auc
from sklearn.ensemble import RandomForestClassifier as RF
from sklearn.model_selection import StratifiedGroupKFold
P,L,B=Z.P,Z.L,Z.B; R=pickle.load(open('base.pkl','rb')); f=lambda x:round(float(x),4); out={}
SI,GD='T sinai normal and benign lesions against OSCC','T gumed all'; NN={SI:['normal'],GD:['inflamed tonsil or throat','cyst','other non-tumour lesion']}
kinds=lambda r:np.where(r['y']==1,'carcinoma',r['kind'])
for k in R:
    r=R[k]; r['pooled_st']=P.adapt([x[None,:] for x in r['own']],P.ranks(r['pooled']),r['g']) if k in(SI,GD) or k.startswith('T ') or k in('cptac','alexandria 100x','alexandria 400x','gumed, non-tumour against carcinoma') else None
    r['indomain']=max((r['ref'][j] for j in(0,1)),key=lambda z:auc(r['y'][~np.isnan(z)],z[~np.isnan(z)]))
def summ(acc,kd): return {q:[f(np.mean(v)),f(np.percentile(v,5)),f(np.percentile(v,95)),int((kd==q).sum())] for q,v in acc.items()}
def shares(z,kd,pool,rng,n=1000):
    acc={}
    for _ in range(n):
        a=rng.choice(pool,10,replace=False); t=z[a].mean()+1.2816*z[a].std(ddof=1); m=np.ones(len(z),bool); m[a]=False
        for q in np.unique(kd): acc.setdefault(q,[]).append((z[m&(kd==q)]>t).mean())
    return summ(acc,kd)
out['R25']={}
for k in(SI,GD):
    r=R[k]; kd=kinds(r); pool=np.flatnonzero(np.isin(kd,NN[k]))
    for s in('full','ens','pooled','pooled_st','indomain'):
        o=shares(r[s],kd,pool,np.random.default_rng(0)); o['AUROC']=f(auc(r['y'],r[s])); o['AUROC non-neoplastic']=f(auc(r['y'][(r['y']==1)|np.isin(kd,NN[k])],r[s][(r['y']==1)|np.isin(kd,NN[k])])); out['R25'][f'{k[:7]}, {s}']=o; print(k[:7],s,o,flush=True)
sets=Z.allsets()
def ten(a):
    k,d=a; ts=sets[k][1]; r=R[k]; y,g,kd=r['y'],r['g'].astype(str),kinds(r); rng=np.random.default_rng(1000+d)
    p,n=np.flatnonzero(y==1),np.flatnonzero(y==0); s=np.r_[rng.choice(p,5,replace=False),rng.choice(n,5,replace=False)]
    pool=[i for i in np.flatnonzero(np.isin(kd,NN[k])) if g[i] not in set(g[s])]; ref=rng.choice(pool,10,replace=False); z=0; idx=np.arange(len(y))
    for t in ts:
        x=np.concatenate([t['bags'][i] for i in s]); mu,sd=x.mean(0),x.std(0)+1e-6; m=L.fit_select([(t['bags'][i]-mu)/sd for i in s],y[s],np.full(10,.2)); z=z+P.ranks(L.score_bags(m,[(t['bags'][i]-mu)/sd for i in idx],'top'))
    th=z[ref].mean()+1.2816*z[ref].std(ddof=1); w=~np.isin(g,g[np.r_[s,ref]]); return {**{q:(z[w&(kd==q)]>th).mean() for q in np.unique(kd) if (w&(kd==q)).any()},'AUROC':auc(y[w],z[w])}
with mp.get_context('fork').Pool(4) as p:
    for k in(SI,GD):
        v=p.map(ten,[(k,d) for d in range(40)]); acc={}
        for o in v:
            for q,x in o.items(): acc.setdefault(q,[]).append(x)
        out['R25'][f'{k[:7]}, ten labels']=summ(acc,kinds(R[k])); print(k[:7],'ten labels',out['R25'][f'{k[:7]}, ten labels'],flush=True)
json.dump(out,open('/home/user/an2/r25a.json','w'),indent=1)
