"""R19, R20, R21 (oral and head and neck sets) and R23 of PLAN_22DEC.md."""
import sys,os,pickle,json,itertools; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import base as Z; from sklearn.metrics import roc_auc_score as auc; import adapt2 as A; from prevalence import draw
R=pickle.load(open('base.pkl','rb')); out={}; f=lambda x:round(float(x),4)
E='/home/claude/orion2809/oscc/docs/portability/evidence/'; ab=json.load(open(E+'ablation.json'))
LAB=lambda k:k.split()[0].rstrip(',').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
P='one pooled model, pooled standardisation'; PS='one pooled model, then frozen self-teaching'
DEV=['rahman100','rahman400','orchid','orchid_osmf','tcga','ndbfine','ndbcoarse','alexandria400','ocdc']
def cmp(x,a,b,keys):
    keys=[k for k in keys if k in x]; labs=sorted({LAB(k) for k in keys}); d={k:x[k][a]-x[k][b] for k in keys}
    m=np.array([np.mean([d[k] for k in keys if LAB(k)==l]) for l in labs]); c=np.array([sum(LAB(k)==l for k in keys) for l in labs]); s=np.random.default_rng(0).integers(0,len(labs),(10000,len(labs)))
    bs=(m*c)[s].sum(1)/c[s].sum(1); sg=np.array(list(itertools.product([1,-1],repeat=len(labs)))); p=(np.abs((sg*m).mean(1))>=abs(m.mean())-1e-12).mean()
    return {'mean':f(np.mean(list(d.values()))),'ci':[f(v) for v in np.quantile(bs,[.025,.975])],'p':f(p),'sets':len(keys),'laboratories':len(labs),'positive':sum(v>0 for v in d.values()),'each':{k:f(v) for k,v in d.items()}}
out['R19']={}
for tag,x in(('own share',ab['as_it_is']),('a tenth',ab['cancer_a_tenth'])):
    T=[k for k in x if k not in DEV]
    for part,ks in(('development',DEV),('pre-specified tests',T)):
        o={'means':{n:f(np.mean([x[k][n] for k in ks if k in x])) for n in('single experts, mean','single experts, highest',P,PS,'plain average','combination','frozen method','version 2')}}
        for n,a,b in(('combination - pooled','combination',P),('full - pooled','frozen method',P),('full - pooled with self-training','frozen method',PS),('full - combination','frozen method','combination'),('combination - plain average','combination','plain average'),('anchored - combination','version 2','combination')): o[n]=cmp(x,a,b,ks)
        out['R19'][f'{tag}, {part}']=o; print(tag,part,{k:(v if k=='means' else (v['mean'],v['ci'],v['positive'],v['sets'])) for k,v in o.items()})
# R20
def fp(k,refkinds,score,n=1000):
    r=R[k]; y,z,kd=r['y'],r[score],np.where(r['y']==1,'carcinoma',r['kind']); pool=np.flatnonzero((y==0)&np.isin(kd,refkinds)) if refkinds else np.flatnonzero(y==0); rng=np.random.default_rng(0); acc={}
    for _ in range(n):
        a=rng.choice(pool,10,replace=False); t=z[a].mean()+1.2816*z[a].std(ddof=1); m=np.ones(len(y),bool); m[a]=False
        for q in np.unique(kd): 
            w=m&(kd==q); 
            if w.any(): acc.setdefault(q,[]).append((z[w]>t).mean())
        acc.setdefault('all non-malignant',[]).append((z[m&(y==0)]>t).mean())
    return {q:[f(np.mean(v)),f(np.percentile(v,5)),f(np.percentile(v,95)),int((kd==q).sum()) if q!='all non-malignant' else int((y==0).sum())] for q,v in acc.items()}
out['R20']={}
for s in('full','ens'):
    out['R20'][f'SinaiU-OMP, {s}, ten normal']=fp('T sinai normal and benign lesions against OSCC',['normal'],s); out['R20'][f'SinaiU-OMP, {s}, ten of all non-malignant']=fp('T sinai normal and benign lesions against OSCC',None,s)
    nn=['inflamed tonsil or throat','cyst','other non-tumour lesion']; out['R20'][f'Gdansk, {s}, ten non-neoplastic']=fp('T gumed all',nn,s); out['R20'][f'Gdansk, {s}, ten of all non-malignant']=fp('T gumed all',None,s)
for k,v in out['R20'].items(): print(k,v)
# R21
def anch(own,ens,g,y,share,draws=20,seed=1):
    rng=np.random.default_rng(seed); res=[]
    for _ in range(draws):
        idx=np.arange(len(y)) if share is None else draw({'y':y,'group':g},share,rng)
        if idx is None: return None
        idx=np.sort(idx); k=rng.choice(np.flatnonzero(y[idx]==0),10,replace=False); note={}
        z=A.safe_adapt([own[i][None,:] for i in idx],ens[idx],g[idx].astype(str),k,soft=25.0,notes=note); rest=np.setdiff1d(np.arange(len(idx)),k); yy=y[idx][rest]
        res.append((len(note.get('weight',[])),note.get('weight',[0])[0] if note.get('weight') else 0,note['surely_cancer'][0],auc(yy,z[rest])-auc(yy,ens[idx][rest]) if len(set(yy))==2 else np.nan))
    a=np.array(res,float); return {'no self-training at all':f((a[:,0]==0).mean()),'mean weight of the new classifier':f(a[:,1].mean()),'surely carcinoma, median':f(np.median(a[:,2])),'gain over the combination':f(np.nanmean(a[:,3]))}
out['R21']={}
for k,r in R.items():
    if k in('sinai, normal against OSCC',): continue
    o={}
    for s in(None,.1,.05,.02):
        try: v=anch(r['own'],r['ens'],r['g'],r['y'],s)
        except Exception as e: v=str(e)
        if v: o['own' if s is None else str(s)]=v
    out['R21'][k]=o; print(k,o,flush=True)
# R23
x=ab['as_it_is']; k='sinai, normal against OSCC'; r=R['T sinai normal against OSCC']
sw={'combination':auc(r['y'],r['ens']),'frozen method':auc(r['y'],r['full']),'plain average':auc(r['y'],r['avg']),P:auc(r['y'],r['pooled'])}
out['R23']={n:{'as in the draft':f(np.mean([x[q][n] for q in x])),'SinaiU-OMP as pre-specified':f(np.mean([sw[n] if q==k else x[q][n] for q in x])),'SinaiU-OMP itself':[f(x[k][n]),f(sw[n])]} for n in sw}; print(out['R23'])
json.dump(out,open('/home/user/an2/r19.json','w'),indent=1)
