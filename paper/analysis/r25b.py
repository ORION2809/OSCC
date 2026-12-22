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
# R26
rec={x['name']:x for x in json.load(open('/home/user/work/oral/portability/out/store_sinai_dense/index.json'))} if isinstance(json.load(open('/home/user/work/oral/portability/out/store_sinai_dense/index.json')),list) else None
if rec is None:
    J=json.load(open('/home/user/work/oral/portability/out/store_sinai_dense/index.json')); rec={x['name']:x for v in J.values() if isinstance(v,list) for x in v if isinstance(x,dict) and 'name' in x}
r=R[SI]; kd=kinds(r); X=np.array([[rec[i]['width'],rec[i]['height']] for i in r['id']]); shared=(X==[2048,1536]).all(1); b=r['y']==0; yb=(kd[b]!='normal').astype(int)
def cv(X,y):
    o=[]
    for s in range(5):
        z=np.zeros(len(y))
        for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=s).split(X,y,np.arange(len(y))): z[te]=RF(500,min_samples_leaf=3,random_state=s,n_jobs=4).fit(X[tr],y[tr]).predict_proba(X[te])[:,1]
        o.append(auc(y,z))
    return f(np.mean(o))
o={'size alone, benign against normal':cv(X[b],yb),'method score, benign above normal':f(auc(yb,r['full'][b])),'method score, benign above normal, shared size (n normal 6)':f(auc(yb[shared[b]],r['full'][b][shared[b]]))}
pool=np.flatnonzero(kd=='normal'); kk=np.array([f"{q} | {'2048x1536' if s else 'other size'}" for q,s in zip(kd,shared)]); o['shares by size']=shares(r['full'],kk,pool,np.random.default_rng(0)); out['R26']=o; print(json.dumps(o,indent=0))
# R27
def boot(k,n=2000):
    r=R[k]; kd=kinds(r); z=r['full']; g=r['g'].astype(str); rng=np.random.default_rng(0); pool=np.flatnonzero(np.isin(kd,NN[k])); allneg=np.flatnonzero(r['y']==0); res={}
    for tag,pl in(('normal or non-neoplastic',pool),('all non-malignant',allneg)):
        for q in np.unique(kd):
            w=np.flatnonzero(kd==q); cs=np.unique(g[w]); by=[w[g[w]==c] for c in cs]; v=[]
            for _ in range(n):
                a=rng.choice(pl,10,replace=False); t=z[a].mean()+1.2816*z[a].std(ddof=1); s=np.concatenate([by[i] for i in rng.integers(0,len(by),len(by))]); s=s[~np.isin(s,a)]
                if len(s): v.append((z[s]>t).mean())
            res.setdefault(q,{'images':len(w),'cases':len(cs)})[tag]=[f(np.mean(v)),f(np.percentile(v,2.5)),f(np.percentile(v,97.5))]
    return res
out['R27']={k[:7]:boot(k) for k in(SI,GD)}; print(json.dumps(out['R27'],indent=0))
# R29 own prevalence
T5=['cptac','T sinai normal against OSCC','alexandria 100x','alexandria 400x','gumed, non-tumour against carcinoma']; LB=['c','s','a','a','g']
M={s:[auc(R[k]['y'],R[k][s]) for k in T5] for s in('pooled','pooled_st','avg','ens','full')}
def cmp(a,b):
    d=np.array(M[a])-np.array(M[b]); l=np.unique(LB); m=np.array([d[[x==q for x in LB]].mean() for q in l]); c=np.array([sum(x==q for x in LB) for q in l]); s=np.random.default_rng(0).integers(0,4,(10000,4)); bs=(m*c)[s].sum(1)/c[s].sum(1)
    return [f(d.mean()),*[f(v) for v in np.quantile(bs,[.025,.975])],int((d>0).sum())]
out['R29 own']={'means':{s:f(np.mean(v)) for s,v in M.items()},'each':{s:[f(x) for x in v] for s,v in M.items()},**{f'{a} - {b}':cmp(a,b) for a,b in(('ens','pooled'),('full','pooled'),('full','pooled_st'),('full','ens'),('ens','avg'))}}; print(json.dumps(out['R29 own'],indent=0))
json.dump(out,open('/home/user/an2/r25b.json','w'),indent=1)
